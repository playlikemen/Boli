"""boli-transcribe-1 worker: faster-whisper (MIT) with Whisper large-v3-turbo weights (MIT). /infer capability=asr."""

import base64
import os
import subprocess
import threading
import time

import numpy as np
from boli_contract import AsrResponse, InferError, InferErrorBody, InferRequest, Segment, WordTiming
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from faster_whisper import WhisperModel

MODEL_NAME = os.environ.get("WHISPER_MODEL", "large-v3-turbo")
MODEL_VERSION = f"whisper-{MODEL_NAME}@ct2-int8"
model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("CPU_THREADS", "2")))
lock = threading.Lock()


def decode(data: bytes) -> np.ndarray:
    """Any container ffmpeg reads -> 16 kHz mono float32, in memory only (never persisted)."""
    out = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "pipe:1",
        ],
        input=data,
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768.0


warm = False

app = FastAPI(title="boli-worker-transcribe")


def _err(code: str, message: str, retryable: bool = False, status: int = 400) -> JSONResponse:
    body = InferError(error=InferErrorBody(code=code, message=message, retryable=retryable))  # type: ignore[arg-type]
    return JSONResponse(body.model_dump(), status_code=status)


@app.get("/healthz")
def healthz() -> dict[str, object]:
    return {"model": "transcribe", "version": MODEL_VERSION, "device": "cpu", "warm": warm}


@app.post("/infer", response_model=None)
def infer(req: InferRequest) -> AsrResponse | JSONResponse:
    global warm
    started = time.perf_counter()
    if req.capability != "asr" or not req.audio_b64:
        return _err("internal", "this worker serves asr only")
    language = req.language.split("-")[0].lower() if req.language else None
    try:
        audio = decode(base64.b64decode(req.audio_b64))
    except subprocess.CalledProcessError:
        return _err("internal", "audio could not be decoded")
    try:
        with lock:
            segments, info = model.transcribe(audio, language=language, vad_filter=True, word_timestamps=True)
            segs = list(segments)  # source audio stays in memory only; never persisted
    except Exception:
        return _err("internal", "transcription failed", retryable=True, status=500)
    warm = True
    return AsrResponse(
        job_id=req.job_id,
        text=" ".join(s.text.strip() for s in segs).strip(),
        language=info.language,
        audio_seconds=round(info.duration, 3),
        compute_ms=int((time.perf_counter() - started) * 1000),
        model_version=MODEL_VERSION,
        segments=[Segment(start=round(s.start, 3), end=round(s.end, 3), text=s.text.strip()) for s in segs],
        words=[
            WordTiming(word=w.word.strip(), start=round(w.start, 3), end=round(w.end, 3))
            for s in segs
            for w in s.words or []
        ],
    )
