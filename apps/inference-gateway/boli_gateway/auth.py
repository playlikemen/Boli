"""API key auth: sha256 lookup, 60s Valkey cache so revocation lands within 60s (F-003, R21)."""

import hashlib
import hmac
import json
from dataclasses import dataclass

import asyncpg
from fastapi import Request
from redis.asyncio import Redis

from .config import settings
from .errors import ApiError

CACHE_TTL = 60


@dataclass(frozen=True)
class Principal:
    key_id: str  # rate-limit identity
    org_id: str
    plan: str
    scopes: tuple[str, ...]
    api_key_id: str | None = None  # FK for usage_events; None for the dashboard playground


STUDIO_SCOPES = ("speech:write", "transcribe:write", "voices:read", "usage:read")


async def _studio(request: Request, pool: asyncpg.Pool, secret: str) -> Principal:
    """Signed-in dashboard playground: apps/web calls with a server-held service token plus the caller's org.

    The browser never holds an API key (PRD section 7.4). The token is only known to apps/web.
    """
    org_id = request.headers.get("x-boli-org", "")
    row = await pool.fetchrow("SELECT plan, status FROM organizations WHERE id = $1", org_id)
    if row is None or row["status"] != "active":
        raise ApiError(401, "authentication_error", "Unknown organisation.", "invalid_org")
    return Principal(f"studio:{org_id}", org_id, row["plan"], STUDIO_SCOPES)


def hash_key(secret: str) -> bytes:
    return hashlib.sha256(secret.encode()).digest()


async def authenticate(request: Request, pool: asyncpg.Pool, cache: Redis) -> Principal:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        secret = header[7:].strip()
    elif request.headers.get("x-api-key"):  # for clients that can only set a custom header (some MCP hosts)
        secret = request.headers["x-api-key"].strip()
    else:
        raise ApiError(401, "authentication_error", "Missing bearer API key.", "missing_api_key")
    if settings.studio_service_token and hmac.compare_digest(secret, settings.studio_service_token):
        return await _studio(request, pool, secret)
    if not secret.startswith(("boli_live_", "boli_test_")):
        raise ApiError(401, "authentication_error", "Malformed API key.", "invalid_api_key")
    digest = hash_key(secret)
    cache_key = f"key:{digest.hex()}"
    cached = await cache.get(cache_key)
    if cached is not None:
        data = json.loads(cached)
        if data is None:
            raise ApiError(401, "authentication_error", "Invalid or revoked API key.", "invalid_api_key")
        return Principal(data["key_id"], data["org_id"], data["plan"], tuple(data["scopes"]), data["key_id"])
    row = await pool.fetchrow(
        """SELECT k.id, k.org_id, k.scopes, o.plan, o.status FROM api_keys k
           JOIN organizations o ON o.id = k.org_id
           WHERE k.key_hash = $1 AND k.revoked_at IS NULL""",
        digest,
    )
    if row is None or row["status"] != "active":
        await cache.set(cache_key, json.dumps(None), ex=CACHE_TTL)
        raise ApiError(401, "authentication_error", "Invalid or revoked API key.", "invalid_api_key")
    # Updated on cache miss only, so at most about once a minute per key.
    await pool.execute("UPDATE api_keys SET last_used_at = now() WHERE id = $1", row["id"])
    principal = Principal(row["id"], row["org_id"], row["plan"], tuple(row["scopes"]), row["id"])
    data = {"key_id": row["id"], "org_id": row["org_id"], "plan": row["plan"], "scopes": list(row["scopes"])}
    await cache.set(cache_key, json.dumps(data), ex=CACHE_TTL)
    return principal


def require_scope(p: Principal, scope: str) -> None:
    if scope not in p.scopes:
        raise ApiError(403, "permission_error", f"API key lacks scope {scope}.", "missing_scope")
