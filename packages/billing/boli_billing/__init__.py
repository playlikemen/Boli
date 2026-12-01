"""Credit ledger: reserve / settle / release (docs/PRD.md section 12). All billing logic lives here (R5-R9).

Every function takes an asyncpg connection owned by the caller and opens its own transaction.
Balance is always derived via credit_available() in Postgres; it is never cached in a column (R5).
Idempotency is enforced by unique indexes, not application checks (R7).
"""

import math
from dataclasses import dataclass
from decimal import Decimal

import asyncpg

RESERVE_BUFFER = 1.10


class InsufficientCredits(Exception):
    def __init__(self, available: int, required: int) -> None:
        super().__init__(f"Balance {available} is below the {required} required for this request.")
        self.available = available
        self.required = required


def estimate_credits(characters: int, multiplier: Decimal | float) -> int:
    return math.ceil(characters * float(multiplier))


def reserve_amount(estimate: int) -> int:
    return math.ceil(estimate * RESERVE_BUFFER)


async def _scope(conn: asyncpg.Connection, org_id: str) -> None:
    await conn.execute("SELECT set_config('app.current_org', $1, true)", org_id)


async def available(conn: asyncpg.Connection, org_id: str) -> int:
    async with conn.transaction():
        await _scope(conn, org_id)
        return int(await conn.fetchval("SELECT credit_available($1)", org_id))


async def reserved(conn: asyncpg.Connection, org_id: str) -> int:
    async with conn.transaction():
        await _scope(conn, org_id)
        return int(
            await conn.fetchval(
                """SELECT COALESCE(SUM(r.amount), 0) FROM credit_entries r
                   WHERE r.org_id = $1 AND r.kind = 'reserve' AND NOT EXISTS (
                     SELECT 1 FROM credit_entries x WHERE x.reservation_id = r.reservation_id
                       AND x.kind IN ('commit','release'))""",
                org_id,
            )
        )


async def reserve(conn: asyncpg.Connection, org_id: str, amount: int, reservation_id: str) -> None:
    """Step 2: advisory lock on org, re-check balance in Postgres, insert reserve. Raises InsufficientCredits (402)."""
    async with conn.transaction():
        await _scope(conn, org_id)
        await conn.execute("SELECT pg_advisory_xact_lock(hashtext($1))", org_id)
        avail = int(await conn.fetchval("SELECT credit_available($1)", org_id))
        if avail < amount:
            raise InsufficientCredits(avail, amount)
        await conn.execute(
            "INSERT INTO credit_entries (org_id, kind, amount, reservation_id) VALUES ($1, 'reserve', $2, $3)",
            org_id,
            amount,
            reservation_id,
        )


@dataclass(frozen=True)
class Usage:
    usage_event_id: str
    api_key_id: str | None
    idempotency_key: str | None
    capability: str
    model_id: str
    model_version: str
    voice_id: str | None
    characters: int
    audio_seconds: float
    compute_ms: int | None
    request_id: str
    provenance_id: str | None  # None for non-generative capabilities (asr)
    disclosure: str = "metadata"
    watermarked: bool = False
    gpu_class: str | None = None


async def settle(
    conn: asyncpg.Connection, org_id: str, reservation_id: str, reserved_amount: int, actual: int, usage: Usage
) -> None:
    """Step 4: one transaction writes usage_event, commit(actual), release(remainder) and the provenance row (R13)."""
    actual = min(actual, reserved_amount)
    async with conn.transaction():
        await _scope(conn, org_id)
        await conn.execute(
            """INSERT INTO usage_events (id, org_id, api_key_id, idempotency_key, capability, model_id, model_version,
                 voice_id, characters, audio_seconds, compute_ms, credits_charged, gpu_class, request_id, provenance_id)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)""",
            usage.usage_event_id,
            org_id,
            usage.api_key_id,
            usage.idempotency_key,
            usage.capability,
            usage.model_id,
            usage.model_version,
            usage.voice_id,
            usage.characters,
            usage.audio_seconds,
            usage.compute_ms,
            actual,
            usage.gpu_class,
            usage.request_id,
            usage.provenance_id,
        )
        await conn.execute(
            """INSERT INTO credit_entries (org_id, kind, amount, reservation_id, usage_event_id)
               VALUES ($1, 'commit', $2, $3, $4)""",
            org_id,
            actual,
            reservation_id,
            usage.usage_event_id,
        )
        if reserved_amount - actual > 0:
            await conn.execute(
                "INSERT INTO credit_entries (org_id, kind, amount, reservation_id) VALUES ($1, 'release', $2, $3)",
                org_id,
                reserved_amount - actual,
                reservation_id,
            )
        if usage.provenance_id is None:
            return
        await conn.execute(
            """INSERT INTO provenance_records (id, org_id, model_id, model_version, voice_id, disclosure, watermarked)
               VALUES ($1,$2,$3,$4,$5,$6,$7)""",
            usage.provenance_id,
            org_id,
            usage.model_id,
            usage.model_version,
            usage.voice_id,
            usage.disclosure,
            usage.watermarked,
        )


async def release(conn: asyncpg.Connection, org_id: str, reservation_id: str, amount: int) -> None:
    """Step 5: terminal failure releases the full reserve. Idempotent via the (reservation_id, kind) unique index."""
    async with conn.transaction():
        await _scope(conn, org_id)
        await conn.execute(
            """INSERT INTO credit_entries (org_id, kind, amount, reservation_id) VALUES ($1, 'release', $2, $3)
               ON CONFLICT DO NOTHING""",
            org_id,
            amount,
            reservation_id,
        )
