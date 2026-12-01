"""boli-flash-1 worker: Kokoro-82M (Apache-2.0 code and weights). Implements the /infer contract (PRD section 9)."""

import base64
import io
import os
import re
import threading
import time
import wave

import numpy as np
import torch
from boli_contract import InferError, InferErrorBody, InferRequest, InferResponse
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from kokoro import KModel, KPipeline

MODEL_VERSION = "kokoro-82m@v1.0"
SAMPLE_RATE = 24000
MAX_CHARS = 5000
DEVANAGARI = re.compile(r"[ऀ-ॿ]")

# Public preset ids -> Kokoro voicepacks. The gateway never sees these names (R4).
VOICES = {
    "preset_meera": "hf_alpha",
    "preset_kavya": "hf_beta",
    "preset_arjun": "hm_omega",
    "preset_rohan": "hm_psi",
    "preset_aria": "af_heart",
    "preset_james": "bm_george",
}
LANG_CODES = {"hi": "h", "en": "a", "en-us": "a", "en-gb": "b", "en-in": "a"}

# Few threads per process: on a shared CPU host, more intra-op threads made synthesis 15x slower.
torch.set_num_threads(int(os.environ.get("TORCH_THREADS", "1")))
torch.set_num_interop_threads(1)
model = KModel(repo_id="hexgrad/Kokoro-82M").eval()
pipelines = {code: KPipeline(lang_code=code, repo_id="hexgrad/Kokoro-82M", model=model) for code in ("h", "a", "b")}
for code, voice in (
    ("h", "hf_alpha"),
    ("h", "hf_beta"),
    ("h", "hm_omega"),
    ("h", "hm_psi"),
    ("a", "af_heart"),
    ("b", "bm_george"),
):
    pipelines[code].load_voice(voice)
lock = threading.Lock()  # one synthesis at a time per process; scale with replicas
warm = False

app = FastAPI(title="boli-worker-flash")


def _err(code: str, message: str, retryable: bool = False, status: int = 400) -> JSONResponse:
    body = InferError(error=InferErrorBody(code=code, message=message, retryable=retryable))  # type: ignore[arg-type]
    return JSONResponse(body.model_dump(), status_code=status)


def _lang_code(language: str | None, text: str) -> str | None:
    if language:
        lang = language.lower()
        return LANG_CODES.get(lang) or LANG_CODES.get(lang.split("-")[0])
    return "h" if DEVANAGARI.search(text) else "a"


@app.get("/healthz")
def healthz() -> dict[str, object]:
    return {"model": "flash", "version": MODEL_VERSION, "device": "cpu", "warm": warm}


@app.post("/infer", response_model=None)
def infer(req: InferRequest) -> InferResponse | JSONResponse:
    global warm
    started = time.perf_counter()
    if req.capability != "tts" or not req.text:
        return _err("internal", "this worker serves tts only")
    if len(req.text) > MAX_CHARS:
        return _err("text_too_long", f"max {MAX_CHARS} characters per pass")
    voice = VOICES.get(req.voice_ref.id if req.voice_ref and req.voice_ref.kind == "preset" else "")
    if voice is None:
        return _err("invalid_voice_ref", "unknown preset voice")
    code = _lang_code(req.language, req.text)
    if code is None:
        return _err("unsupported_language", "supported: hi, en")
    try:
        with lock:
            parts = [
                r.audio.numpy()
                for r in pipelines[code](req.text, voice=voice, speed=req.params.speed)
                if r.audio is not None
            ]
    except Exception:
        return _err("internal", "synthesis failed", retryable=True, status=500)
    warm = True
    audio = np.concatenate(parts) if parts else np.zeros(SAMPLE_RATE // 4, dtype=np.float32)
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)
    return InferResponse(
        job_id=req.job_id,
        audio_b64=base64.b64encode(buf.getvalue()).decode(),
        audio_seconds=round(len(audio) / SAMPLE_RATE, 3),
        compute_ms=int((time.perf_counter() - started) * 1000),
        model_version=MODEL_VERSION,
        watermarked=False,  # Kokoro has no watermarker; provenance record still written (R13)
    )
