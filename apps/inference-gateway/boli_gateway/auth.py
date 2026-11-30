"""API key auth: sha256 lookup, 60s Valkey cache so revocation lands within 60s (F-003, R21)."""

import hashlib
import json
from dataclasses import dataclass

import asyncpg
from fastapi import Request
from redis.asyncio import Redis

from .errors import ApiError

CACHE_TTL = 60


@dataclass(frozen=True)
class Principal:
    key_id: str
    org_id: str
    plan: str
    scopes: tuple[str, ...]


def hash_key(secret: str) -> bytes:
    return hashlib.sha256(secret.encode()).digest()


async def authenticate(request: Request, pool: asyncpg.Pool, cache: Redis) -> Principal:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise ApiError(401, "authentication_error", "Missing bearer API key.", "missing_api_key")
    secret = header[7:].strip()
    if not secret.startswith(("boli_live_", "boli_test_")):
        raise ApiError(401, "authentication_error", "Malformed API key.", "invalid_api_key")
    digest = hash_key(secret)
    cache_key = f"key:{digest.hex()}"
    cached = await cache.get(cache_key)
    if cached is not None:
        data = json.loads(cached)
        if data is None:
            raise ApiError(401, "authentication_error", "Invalid or revoked API key.", "invalid_api_key")
        return Principal(data["key_id"], data["org_id"], data["plan"], tuple(data["scopes"]))
    row = await pool.fetchrow(
        """SELECT k.id, k.org_id, k.scopes, o.plan, o.status FROM api_keys k
           JOIN organizations o ON o.id = k.org_id
           WHERE k.key_hash = $1 AND k.revoked_at IS NULL""",
        digest,
    )
    if row is None or row["status"] != "active":
        await cache.set(cache_key, json.dumps(None), ex=CACHE_TTL)
        raise ApiError(401, "authentication_error", "Invalid or revoked API key.", "invalid_api_key")
    principal = Principal(row["id"], row["org_id"], row["plan"], tuple(row["scopes"]))
    await cache.set(cache_key, json.dumps(principal.__dict__ | {"scopes": list(principal.scopes)}), ex=CACHE_TTL)
    return principal


def require_scope(p: Principal, scope: str) -> None:
    if scope not in p.scopes:
        raise ApiError(403, "permission_error", f"API key lacks scope {scope}.", "missing_scope")
