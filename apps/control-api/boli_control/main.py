"""Control API: orgs, keys, credits, usage for the dashboard (PRD section 7.1).

Called only by apps/web with a 60-second internal JWT (PRD section 7.4). Never exposed publicly.
Request handlers connect as boli_app (NOBYPASSRLS) and scope every transaction with app.current_org.
"""

import hashlib
import os
import re
import secrets
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

import asyncpg
import boli_billing as billing
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from redis.asyncio import Redis

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
KEY_SCOPES = ["speech:write", "transcribe:write", "voices:read", "usage:read"]
FREE_GRANT = 20_000  # PRD section 10.6, Free plan
# TODO(open-question): free allowance should be a monthly expiring grant (PRD section 12.8); needs a scheduler.


class Settings(BaseSettings):
    database_url: str
    valkey_url: str
    internal_jwt_secret: str


settings = Settings()  # type: ignore[call-arg]


def new_id(prefix: str) -> str:
    value = (int(time.time() * 1000) << 80) | int.from_bytes(os.urandom(10), "big")
    return f"{prefix}_" + "".join(ALPHABET[(value >> (5 * i)) & 31] for i in reversed(range(26)))


class State:
    pool: asyncpg.Pool
    cache: Redis


state = State()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    state.pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=10)
    state.cache = Redis.from_url(settings.valkey_url, decode_responses=True)
    yield
    await state.cache.aclose()
    await state.pool.close()


app = FastAPI(title="Boli control API", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


class Caller(BaseModel):
    user_id: str
    email: str
    name: str | None
    email_verified: bool


def caller(request: Request) -> Caller:
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    try:
        claims = jwt.decode(token, settings.internal_jwt_secret, algorithms=["HS256"], audience="boli-control")
    except jwt.PyJWTError as e:
        raise HTTPException(401, "invalid internal token") from e
    return Caller(
        user_id=claims["sub"],
        email=claims["email"],
        name=claims.get("name"),
        email_verified=bool(claims.get("email_verified")),
    )


CallerDep = Annotated[Caller, Depends(caller)]


async def _org_for(conn: asyncpg.Connection, user_id: str) -> tuple[str, str] | None:
    row = await conn.fetchrow("SELECT org_id, role FROM user_org($1)", user_id)
    return (row["org_id"], row["role"]) if row else None


async def _scope(conn: asyncpg.Connection, org_id: str) -> None:
    await conn.execute("SELECT set_config('app.current_org', $1, true)", org_id)


async def _audit(conn: asyncpg.Connection, org_id: str, actor: str, action: str, target: str) -> None:
    await conn.execute(
        "INSERT INTO audit_log (org_id, actor_type, actor_id, action, target) VALUES ($1,'user',$2,$3,$4)",
        org_id,
        actor,
        action,
        target,
    )


async def _ensure_org(c: Caller) -> tuple[str, str]:
    """Idempotent bootstrap: mirror the user, create the personal org on first visit (F-002).

    Every endpoint calls this, because the dashboard renders layout and page in parallel and a new
    user's first page request can arrive before /internal/me. The advisory lock stops two
    concurrent first requests from each creating an org.
    """
    async with state.pool.acquire() as conn, conn.transaction():
        await conn.execute("SELECT pg_advisory_xact_lock(hashtext('user_org:' || $1))", c.user_id)
        await conn.execute(
            """INSERT INTO users (id, email, email_verified, name) VALUES ($1,$2,$3,$4)
               ON CONFLICT (id) DO UPDATE SET email_verified = EXCLUDED.email_verified, name = EXCLUDED.name""",
            c.user_id,
            c.email,
            c.email_verified,
            c.name,
        )
        found = await _org_for(conn, c.user_id)
        if found is None:
            org_id = new_id("org")
            base = re.sub(r"[^a-z0-9]+", "-", c.email.split("@")[0].lower()).strip("-") or "org"
            await conn.execute(
                "INSERT INTO organizations (id, name, slug, plan) VALUES ($1,$2,$3,'free')",
                org_id,
                c.name or c.email.split("@")[0],
                f"{base}-{secrets.token_hex(3)}",
            )
            await _scope(conn, org_id)
            await conn.execute(
                "INSERT INTO memberships (org_id, user_id, role) VALUES ($1,$2,'owner')", org_id, c.user_id
            )
            await conn.execute(
                "INSERT INTO credit_entries (org_id, kind, amount, note) VALUES ($1,'grant',$2,'free plan allowance')",
                org_id,
                FREE_GRANT,
            )
            await _audit(conn, org_id, c.user_id, "org.created", org_id)
            found = (org_id, "owner")
    return found


async def require_org(c: Caller) -> str:
    return (await _ensure_org(c))[0]


@app.post("/internal/me")
async def me(c: CallerDep) -> dict[str, Any]:
    org_id, role = await _ensure_org(c)
    async with state.pool.acquire() as conn:
        org = await conn.fetchrow("SELECT id, name, plan, status FROM organizations WHERE id = $1", org_id)
    return {"user_id": c.user_id, "role": role, "org": dict(org)}


@app.get("/internal/overview")
async def overview(c: CallerDep, days: int = 30) -> dict[str, Any]:
    org_id = await require_org(c)
    days = max(1, min(days, 90))
    async with state.pool.acquire() as conn:
        balance = await billing.available(conn, org_id)
        held = await billing.reserved(conn, org_id)
        async with conn.transaction():
            await _scope(conn, org_id)
            daily = await conn.fetch(
                """SELECT to_char(d, 'YYYY-MM-DD') AS day,
                          COALESCE(SUM(u.credits_charged), 0)::bigint AS credits,
                          COUNT(u.id)::int AS requests,
                          COALESCE(SUM(u.audio_seconds), 0)::float AS audio_seconds
                   FROM generate_series(current_date - ($1::int - 1), current_date, '1 day') d
                   LEFT JOIN usage_events u ON u.created_at::date = d::date
                   GROUP BY d ORDER BY d""",
                days,
            )
            recent = await conn.fetch(
                """SELECT id, capability, model_id, voice_id, characters, audio_seconds::float AS audio_seconds,
                          credits_charged, provenance_id, created_at
                   FROM usage_events ORDER BY created_at DESC LIMIT 12"""
            )
            ledger = await conn.fetch(
                "SELECT kind, amount, note, created_at FROM credit_entries ORDER BY id DESC LIMIT 12"
            )
    return {
        "balance": balance,
        "reserved": held,
        "daily": [dict(r) for r in daily],
        "recent": [dict(r) | {"created_at": r["created_at"].isoformat()} for r in recent],
        "ledger": [dict(r) | {"created_at": r["created_at"].isoformat()} for r in ledger],
    }


@app.get("/internal/keys")
async def list_keys(c: CallerDep) -> dict[str, Any]:
    org_id = await require_org(c)
    rows = await state.pool.fetch(
        """SELECT id, name, key_prefix, scopes, last_used_at, revoked_at, created_at FROM api_keys
           WHERE org_id = $1 ORDER BY revoked_at IS NOT NULL, created_at DESC""",
        org_id,
    )
    return {"data": [{k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in r.items()} for r in rows]}


class NewKey(BaseModel):
    name: str = Field(min_length=1, max_length=64)


@app.post("/internal/keys")
async def create_key(c: CallerDep, body: NewKey) -> dict[str, Any]:
    # TODO(open-question): F-001 requires verified email before key creation; no email provider is wired yet.
    org_id = await require_org(c)
    secret = "boli_live_" + secrets.token_urlsafe(32)
    key_id = new_id("key")
    async with state.pool.acquire() as conn, conn.transaction():
        active = await conn.fetchval("SELECT count(*) FROM api_keys WHERE org_id = $1 AND revoked_at IS NULL", org_id)
        if active >= 10:
            raise HTTPException(400, "revoke a key first; 10 active keys max")
        await conn.execute(
            "INSERT INTO api_keys (id, org_id, name, key_hash, key_prefix, scopes, created_by)"
            " VALUES ($1,$2,$3,$4,$5,$6,$7)",
            key_id,
            org_id,
            body.name,
            hashlib.sha256(secret.encode()).digest(),
            secret[:14],
            KEY_SCOPES,
            c.user_id,
        )
        await _audit(conn, org_id, c.user_id, "key.created", key_id)
    return {"id": key_id, "name": body.name, "secret": secret}  # shown once (R21)


@app.delete("/internal/keys/{key_id}")
async def revoke_key(c: CallerDep, key_id: str) -> dict[str, Any]:
    org_id = await require_org(c)
    async with state.pool.acquire() as conn, conn.transaction():
        key_hash = await conn.fetchval(
            "UPDATE api_keys SET revoked_at = now()"
            " WHERE id = $1 AND org_id = $2 AND revoked_at IS NULL RETURNING key_hash",
            key_id,
            org_id,
        )
        if key_hash is None:
            raise HTTPException(404, "key not found")
        await _audit(conn, org_id, c.user_id, "key.revoked", key_id)
    await state.cache.delete(f"key:{bytes(key_hash).hex()}")  # immediate, not just within the 60s TTL
    return {"id": key_id, "revoked": True}


@app.get("/internal/healthz")
async def healthz() -> dict[str, str]:
    await state.pool.fetchval("SELECT 1")
    return {"status": "ok"}
