"""Mock worker: implements /infer with a short sine clip so the platform runs without a GPU (PRD section 16)."""

import base64
import io
import math
import struct
import time
import wave

from boli_contract import InferError, InferErrorBody, InferRequest, InferResponse, WordTiming
from fastapi import FastAPI
from fastapi.responses import JSONResponse

MODEL_VERSION = "mock@2026-11-30"
CHARS_PER_SECOND = 15.0  # 900 chars/min, PRD section 14 assumption (Q6)
MAX_CHARS = 5000

app = FastAPI(title="boli-mock-worker")


@app.get("/healthz")
def healthz() -> dict[str, object]:
    return {"model": "mock", "version": MODEL_VERSION, "device": "cpu", "warm": True}


def _tone(seconds: float, sample_rate: int, seed: int | None) -> bytes:
    freq = 220.0 + ((seed or 0) % 12) * 20.0
    n = int(seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        fade = int(0.02 * sample_rate)
        frames = bytearray()
        for i in range(n):
            env = min(1.0, i / fade if fade else 1.0, (n - i) / fade if fade else 1.0)
            frames += struct.pack("<h", int(0.2 * env * 32767 * math.sin(2 * math.pi * freq * i / sample_rate)))
        w.writeframes(bytes(frames))
    return buf.getvalue()


@app.post("/infer", response_model=None)
def infer(req: InferRequest) -> InferResponse | JSONResponse:
    started = time.perf_counter()
    if req.capability != "tts" or not req.text:
        return JSONResponse(
            InferError(
                error=InferErrorBody(code="internal", message="mock supports tts only", retryable=False)
            ).model_dump(),
            status_code=400,
        )
    if len(req.text) > MAX_CHARS:
        return JSONResponse(
            InferError(
                error=InferErrorBody(code="text_too_long", message="text too long", retryable=False)
            ).model_dump(),
            status_code=400,
        )
    seconds = max(0.4, len(req.text) / CHARS_PER_SECOND / req.params.speed)
    audio = _tone(seconds, req.params.sample_rate, req.params.seed)
    words = req.text.split()
    step = seconds / max(1, len(words))
    timings = [WordTiming(word=w, start=round(i * step, 3), end=round((i + 1) * step, 3)) for i, w in enumerate(words)]
    return InferResponse(
        job_id=req.job_id,
        audio_b64=base64.b64encode(audio).decode(),
        audio_seconds=round(seconds, 3),
        compute_ms=int((time.perf_counter() - started) * 1000),
        model_version=MODEL_VERSION,
        watermarked=False,
        word_timings=timings,
    )
