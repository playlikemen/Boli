"""boli-lite-1 worker: KittenTTS nano 0.8 (Apache-2.0 code and weights, KittenML). /infer, tts only.

A 15M-parameter ONNX model: English only, very cheap on CPU. Hindi or any other language returns
unsupported_language. Presets map to the model's eight built-in synthetic voices (no real person is
cloned, so R10 does not apply). No emotion control: `exaggeration` is ignored.

Licence note: KittenTTS phonemizes with espeak-ng through `phonemizer` (GPL-3.0). See the worker report;
this is the same open item as boli-flash-1 in LICENSES.md.
"""

import base64
import io
import json
import os
import re
import threading
import time
import wave

import numpy as np
import onnxruntime as ort
from boli_contract import InferError, InferErrorBody, InferRequest, InferResponse
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from kittentts.onnx_model import KittenTTS_1_Onnx

MODEL_DIR = os.environ.get("KITTEN_MODEL_DIR", "/models/kitten-tts-nano-0.8")
MODEL_VERSION = "kitten-tts-nano@0.8-e73cfb0"
SAMPLE_RATE = 24000
MAX_CHARS = 5000
NON_LATIN = re.compile(r"[^\x00-ɏ -⁯₠-⃏]")  # anything beyond Latin, punctuation, currency

# Public preset ids -> KittenTTS voices. The gateway never sees these names (R4).
VOICES = {
    "preset_aria": "expr-voice-2-f",  # Bella
    "preset_meera": "expr-voice-3-f",  # Luna
    "preset_kavya": "expr-voice-4-f",  # Rosie
    "preset_james": "expr-voice-2-m",  # Jasper
    "preset_arjun": "expr-voice-3-m",  # Bruno
    "preset_rohan": "expr-voice-4-m",  # Hugo
}

with open(f"{MODEL_DIR}/config.json") as f:
    _cfg = json.load(f)
model = KittenTTS_1_Onnx(
    model_path=f"{MODEL_DIR}/{_cfg['model_file']}",
    voices_path=f"{MODEL_DIR}/{_cfg['voices']}",
    speed_priors=_cfg.get("speed_priors", {}),
    voice_aliases=_cfg.get("voice_aliases", {}),
)
# One intra-op thread per process: the default session grabs every core, which thrashes a shared host.
# Scale with WEB_CONCURRENCY processes instead.
_opts = ort.SessionOptions()
_opts.intra_op_num_threads = int(os.environ.get("ORT_THREADS", "1"))
_opts.inter_op_num_threads = 1
model.session = ort.InferenceSession(model.model_path, sess_options=_opts, providers=["CPUExecutionProvider"])
lock = threading.Lock()
warm = False

app = FastAPI(title="boli-worker-lite")


def _err(code: str, message: str, retryable: bool = False, status: int = 400) -> JSONResponse:
    body = InferError(error=InferErrorBody(code=code, message=message, retryable=retryable))  # type: ignore[arg-type]
    return JSONResponse(body.model_dump(), status_code=status)


def _english(language: str | None, text: str) -> bool:
    if language:
        return language.lower().split("-")[0] == "en"
    return not NON_LATIN.search(text)


@app.get("/healthz")
def healthz() -> dict[str, object]:
    return {"model": "lite", "version": MODEL_VERSION, "device": "cpu", "warm": warm}


@app.post("/infer", response_model=None)
def infer(req: InferRequest) -> InferResponse | JSONResponse:
    global warm
    started = time.perf_counter()
    if req.capability != "tts" or not req.text:
        return _err("internal", "this worker serves tts only")
    if len(req.text) > MAX_CHARS:
        return _err("text_too_long", f"max {MAX_CHARS} characters per pass")
    voice = req.voice_ref.id if req.voice_ref and req.voice_ref.kind == "preset" else ""
    if voice not in VOICES:
        return _err("invalid_voice_ref", "unknown preset voice")
    if not _english(req.language, req.text):
        return _err("unsupported_language", "language not supported by this model")
    try:
        with lock:
            # Speed is native to the model (duration scaling), so no time-stretch pass is needed.
            audio = model.generate(req.text, voice=VOICES[voice], speed=req.params.speed, clean_text=True)
    except Exception:
        return _err("internal", "synthesis failed", retryable=True, status=500)
    warm = True
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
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
        watermarked=False,  # KittenTTS has no watermark
    )
