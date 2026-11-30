"""Public /v1 inference gateway (PRD sections 7.3 and 10)."""

import asyncio
import base64
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

import asyncpg
import boli_billing as billing
import httpx
import structlog
from boli_contract import RETRYABLE, InferParams, InferRequest, InferResponse, VoiceRef
from fastapi import FastAPI, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from redis.asyncio import Redis

from . import ratelimit
from .audio import CONTENT_TYPES, transcode
from .auth import authenticate, require_scope
from .config import settings
from .errors import ApiError, api_error_handler, unhandled_handler, validation_handler
from .ids import new_id
from .plans import PLAN_ORDER, plan_for

log = structlog.get_logger()
MAX_WORKER_ATTEMPTS = 3  # first try + 2 retries (PRD section 12, step 3)


class State:
    pool: asyncpg.Pool
    cache: Redis
    http: httpx.AsyncClient


state = State()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    state.pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=10)
    state.cache = Redis.from_url(settings.valkey_url, decode_responses=True)
    state.http = httpx.AsyncClient(timeout=settings.worker_timeout_seconds)
    yield
    await state.http.aclose()
    await state.cache.aclose()
    await state.pool.close()


app = FastAPI(title="Boli API", version="0.1.0", lifespan=lifespan, docs_url="/v1/docs", openapi_url="/v1/openapi.json")
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, validation_handler)
app.add_exception_handler(Exception, unhandled_handler)


@app.middleware("http")
async def request_id(request: Request, call_next: Any) -> Response:
    rid = new_id("req")
    request.state.request_id = rid
    started = time.perf_counter()
    response: Response = await call_next(request)
    response.headers["X-Request-Id"] = rid
    # Never log input text, audio or secrets (PRD section 18).
    log.info(
        "request",
        request_id=rid,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        ms=int((time.perf_counter() - started) * 1000),
    )
    return response


def _plan_allows(plan: str, min_plan: str) -> bool:
    return PLAN_ORDER.index(plan if plan in PLAN_ORDER else "enterprise") >= PLAN_ORDER.index(min_plan)


# ---------- public reads ----------


@app.get("/v1/health")
async def health() -> dict[str, Any]:
    rows = await state.pool.fetch("SELECT id, endpoint_url FROM models WHERE status IN ('ga','preview') ORDER BY id")

    async def probe(url: str) -> tuple[bool, int | None]:
        started = time.perf_counter()
        try:
            r = await state.http.get(f"{url}/healthz", timeout=5)
            return r.status_code == 200, int((time.perf_counter() - started) * 1000)
        except httpx.HTTPError:
            return False, None

    results = await asyncio.gather(*(probe(r["endpoint_url"]) for r in rows))
    models = [{"id": r["id"], "available": ok, "probe_ms": ms} for r, (ok, ms) in zip(rows, results, strict=True)]
    return {"status": "ok" if all(m["available"] for m in models) else "degraded", "models": models}


@app.get("/v1/models")
async def list_models(request: Request) -> dict[str, Any]:
    p = await authenticate(request, state.pool, state.cache)
    rows = await state.pool.fetch(
        """SELECT id, capability, languages, supports_cloning, supports_streaming, credit_multiplier, min_plan, status
           FROM models WHERE status IN ('ga','preview') ORDER BY id"""
    )
    return {
        "data": [
            {
                "id": r["id"],
                "object": "model",
                "capability": r["capability"],
                "languages": r["languages"],
                "supports_cloning": r["supports_cloning"],
                "supports_streaming": r["supports_streaming"],
                "credit_multiplier": float(r["credit_multiplier"]),
                "status": r["status"],
            }
            for r in rows
            if _plan_allows(p.plan, r["min_plan"])
        ]
    }


async def _org_conn_fetch(org_id: str, sql: str, *args: Any) -> list[asyncpg.Record]:
    async with state.pool.acquire() as conn, conn.transaction():
        await conn.execute("SELECT set_config('app.current_org', $1, true)", org_id)
        return await conn.fetch(sql, *args)


@app.get("/v1/voices")
async def list_voices(request: Request) -> dict[str, Any]:
    p = await authenticate(request, state.pool, state.cache)
    require_scope(p, "voices:read")
    rows = await _org_conn_fetch(
        p.org_id,
        "SELECT id, name, kind, languages, status FROM voices"
        " WHERE revoked_at IS NULL AND status = 'ready' ORDER BY id",
    )
    return {"data": [dict(r) | {"object": "voice"} for r in rows]}


@app.get("/v1/voices/{voice_id}")
async def get_voice(voice_id: str, request: Request) -> dict[str, Any]:
    p = await authenticate(request, state.pool, state.cache)
    require_scope(p, "voices:read")
    rows = await _org_conn_fetch(
        p.org_id, "SELECT id, name, kind, languages, status FROM voices WHERE id = $1", voice_id
    )
    if not rows:
        raise ApiError(404, "not_found", f"Voice {voice_id} not found.", "voice_not_found", "voice_id")
    return dict(rows[0]) | {"object": "voice"}


@app.get("/v1/credits")
async def credits(request: Request) -> dict[str, Any]:
    p = await authenticate(request, state.pool, state.cache)
    require_scope(p, "usage:read")
    async with state.pool.acquire() as conn:
        balance = await billing.available(conn, p.org_id)
        held = await billing.reserved(conn, p.org_id)
    return {"balance": balance, "reserved": held, "plan": p.plan}


# ---------- speech ----------


class SpeechRequest(BaseModel):
    model: str
    input: str = Field(min_length=1)
    voice: str
    language: str | None = None
    response_format: Literal["mp3", "wav", "pcm", "opus"] = "mp3"
    sample_rate: int = Field(24000, ge=8000, le=48000)
    speed: float = Field(1.0, ge=0.5, le=2.0)
    seed: int | None = None
    disclosure: Literal["metadata", "audible", "both"] = "metadata"
    metadata: dict[str, Any] | None = None


async def _call_worker(endpoint: str, req: InferRequest) -> InferResponse:
    last: ApiError | None = None
    for attempt in range(MAX_WORKER_ATTEMPTS):
        try:
            r = await state.http.post(f"{endpoint}/infer", json=req.model_dump())
        except httpx.HTTPError:
            last = ApiError(503, "model_unavailable", "Model is temporarily unavailable.", "worker_unreachable")
        else:
            if r.status_code == 200:
                return InferResponse.model_validate(r.json())
            err = (r.json() if r.headers.get("content-type", "").startswith("application/json") else {}).get(
                "error", {}
            )
            code = err.get("code", "internal")
            if code not in RETRYABLE:
                if code == "unsupported_language":
                    raise ApiError(422, "unsupported_language", "Model cannot serve that language.", code, "language")
                if code == "text_too_long":
                    raise ApiError(413, "payload_too_large", "Input too long for this model.", code, "input")
                raise ApiError(400, "invalid_request_error", "Worker rejected the request.", code)
            last = ApiError(503, "model_unavailable", "Model failed after retries.", code)
        await asyncio.sleep(0.2 * (attempt + 1))
    assert last is not None
    raise last


@app.post("/v1/audio/speech")
async def speech(
    body: SpeechRequest,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Response:
    p = await authenticate(request, state.pool, state.cache)
    require_scope(p, "speech:write")
    chars = len(body.input)
    if chars > plan_for(p.plan).max_chars_per_request:
        raise ApiError(
            413, "payload_too_large", "Input exceeds your plan's max characters per request.", "input_too_long", "input"
        )
    model = await state.pool.fetchrow(
        "SELECT * FROM models WHERE id = $1 AND status IN ('ga','preview') AND capability = 'tts'", body.model
    )
    if model is None or not _plan_allows(p.plan, model["min_plan"]):
        raise ApiError(400, "invalid_request_error", f"Unknown model {body.model}.", "model_not_found", "model")
    voices = await _org_conn_fetch(
        p.org_id, "SELECT id, kind, is_real_person, status, revoked_at FROM voices WHERE id = $1", body.voice
    )
    if not voices or voices[0]["status"] != "ready" or voices[0]["revoked_at"] is not None:
        raise ApiError(400, "invalid_request_error", f"Unknown voice {body.voice}.", "voice_not_found", "voice")
    voice = voices[0]
    if voice["kind"] == "cloned":  # clones are P1 (F-101); R10 trigger already blocks unconsented ready clones
        raise ApiError(403, "permission_error", "Cloned voices are not yet available.", "cloning_disabled", "voice")
    disclosure = body.disclosure
    if voice["is_real_person"] and disclosure == "metadata":  # R14
        disclosure = "both"
    if idempotency_key:
        dup = await _org_conn_fetch(p.org_id, "SELECT 1 FROM usage_events WHERE idempotency_key = $1", idempotency_key)
        if dup:
            # TODO(open-question): replay the stored asset once R2 storage (F-009) lands; until then refuse safely.
            raise ApiError(
                409, "idempotency_conflict", "This Idempotency-Key was already used.", "idempotency_key_used"
            )

    rl_headers = await ratelimit.check(state.cache, p, chars)
    estimate = billing.estimate_credits(chars, model["credit_multiplier"])
    hold = billing.reserve_amount(estimate)
    reservation_id = new_id("resv")
    async with ratelimit.Concurrency(state.cache, p):
        async with state.pool.acquire() as conn:
            try:
                await billing.reserve(conn, p.org_id, hold, reservation_id)
            except billing.InsufficientCredits as e:
                raise ApiError(
                    402, "insufficient_credits", str(e), "credits_below_reservation", headers=rl_headers
                ) from e
        try:
            result = await _call_worker(
                model["endpoint_url"],
                InferRequest(
                    job_id=new_id("job"),
                    capability="tts",
                    text=body.input,
                    language=body.language,
                    voice_ref=VoiceRef(kind="preset", id=body.voice),
                    params=InferParams(sample_rate=body.sample_rate, format="wav", speed=body.speed, seed=body.seed),
                    watermark=True,
                ),
            )
            audio = await transcode(base64.b64decode(result.audio_b64), body.response_format, body.sample_rate)
        except BaseException:
            async with state.pool.acquire() as conn:
                await billing.release(conn, p.org_id, reservation_id, hold)
            raise
        provenance_id = new_id("prv")
        async with state.pool.acquire() as conn:
            await billing.settle(
                conn,
                p.org_id,
                reservation_id,
                hold,
                estimate,
                billing.Usage(
                    usage_event_id=new_id("ue"),
                    api_key_id=p.key_id,
                    idempotency_key=idempotency_key,
                    capability="tts",
                    model_id=model["id"],
                    model_version=result.model_version,
                    voice_id=body.voice,
                    characters=chars,
                    audio_seconds=result.audio_seconds,
                    compute_ms=result.compute_ms,
                    request_id=request.state.request_id,
                    provenance_id=provenance_id,
                    disclosure=disclosure,
                    watermarked=result.watermarked,
                    gpu_class=model["gpu_class"],
                ),
            )
            remaining = await billing.available(conn, p.org_id)
    return Response(
        audio,
        media_type=CONTENT_TYPES[body.response_format],
        headers=rl_headers
        | {
            "X-Model-Version": result.model_version,
            "X-Audio-Seconds": f"{result.audio_seconds:.2f}",
            "X-Characters-Billed": str(estimate),
            "X-Credits-Remaining": str(remaining),
            "X-Provenance-Id": provenance_id,
        },
    )
