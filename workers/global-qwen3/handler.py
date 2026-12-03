"""boli-global-1 worker: Qwen3-TTS 0.6B CustomVoice (Apache-2.0 code and weights, Alibaba Qwen). /infer, tts only.

Ten non-Indian languages (zh, en, ja, ko, de, fr, ru, pt, es, it). No Hindi: Hindi or any other
language returns unsupported_language. Preset voices map to the model's built-in speakers, which are
synthetic timbres shipped with the checkpoint (no real person is cloned, so R10 does not apply).
"""

import base64
import io
import os
import re
import threading
import time
import wave

import librosa
import numpy as np
import torch
from boli_contract import InferError, InferErrorBody, InferRequest, InferResponse
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from qwen_tts import Qwen3TTSModel

MODEL_DIR = os.environ.get("QWEN_MODEL_DIR", "/models/qwen3-tts-0.6b-customvoice")
MODEL_VERSION = "qwen3-tts-0.6b-customvoice@85e237c"
MAX_CHARS = 2000
CHUNK_CHARS = 220
CODEC_HZ = 12.5  # Qwen3-TTS-Tokenizer-12Hz emits 12.5 codec frames per second of audio
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
CJK = re.compile(r"[　-鿿가-힯]")
SENTENCE = re.compile(r"(?<=[.!?。！？])\s*")

# ISO 639-1 -> the model's language names (from the checkpoint's codec_language_id table).
LANGUAGES = {
    "zh": "chinese",
    "en": "english",
    "ja": "japanese",
    "ko": "korean",
    "de": "german",
    "fr": "french",
    "ru": "russian",
    "pt": "portuguese",
    "es": "spanish",
    "it": "italian",
}

# Public preset ids -> built-in speakers. The gateway never sees these names (R4). The checkpoint has
# no English-native female speaker, so the female presets use the clearest cross-lingual timbres.
VOICES = {
    "preset_aria": "serena",  # warm, gentle young female
    "preset_meera": "vivian",  # bright young female
    "preset_kavya": "sohee",  # warm female
    "preset_james": "ryan",  # English-native, dynamic male
    "preset_arjun": "aiden",  # English-native, sunny American male
    "preset_rohan": "uncle_fu",  # seasoned, mellow male
}

torch.set_num_threads(int(os.environ.get("TORCH_THREADS", "12")))
model = Qwen3TTSModel.from_pretrained(MODEL_DIR, device_map="cpu", dtype=torch.float32)
_speakers = set(model.get_supported_speakers() or [])
assert all(s in _speakers for s in VOICES.values()), f"speaker table changed: {sorted(_speakers)}"
SAMPLE_RATE = 24000
lock = threading.Lock()
warm = False

app = FastAPI(title="boli-worker-global")


def _err(code: str, message: str, retryable: bool = False, status: int = 400) -> JSONResponse:
    body = InferError(error=InferErrorBody(code=code, message=message, retryable=retryable))  # type: ignore[arg-type]
    return JSONResponse(body.model_dump(), status_code=status)


def _language(language: str | None, text: str) -> str | None:
    if language:
        lang = language.lower().split("-")[0]
    elif DEVANAGARI.search(text):
        lang = "hi"
    else:
        lang = "en"
    return LANGUAGES.get(lang)


def _instruct(exaggeration: float | None) -> str | None:
    """Map the contract's emotional-intensity knob to a natural-language style instruction.

    Note: qwen-tts 0.1.1 drops `instruct` for the 0.6B checkpoints (only 1.7B CustomVoice follows
    instructions), so on this model the mapping is accepted but has no audible effect.
    """
    if exaggeration is None or 0.4 <= exaggeration <= 0.6:
        return None
    if exaggeration < 0.4:
        return "Speak calmly and softly."
    if exaggeration <= 0.85:
        return "Speak in a warm, cheerful tone."
    return "Speak with great excitement and energy."


def _chunks(text: str) -> list[str]:
    out: list[str] = []
    for sentence in SENTENCE.split(text.strip()):
        while len(sentence) > CHUNK_CHARS:  # very long sentence: break at the last comma or space
            cut = max(sentence.rfind(",", 0, CHUNK_CHARS), sentence.rfind(" ", 0, CHUNK_CHARS))
            cut = cut if cut > 40 else CHUNK_CHARS
            out.append(sentence[: cut + 1].strip())
            sentence = sentence[cut + 1 :]
        if out and len(out[-1]) + len(sentence) < CHUNK_CHARS // 2:
            out[-1] = f"{out[-1]} {sentence}"  # keep very short sentences with their neighbour
        elif sentence.strip():
            out.append(sentence.strip())
    return out


def _seconds_limit(text: str) -> float:
    """Upper bound on plausible speech length. CJK runs ~4-6 characters a second, alphabetic
    scripts ~12-15; anything far past that is the model babbling after the text ended."""
    cjk = len(CJK.findall(text))
    return cjk / 2.5 + (len(text) - cjk) / 7 + 1.5


def _cap(audio: np.ndarray, text: str) -> np.ndarray:
    limit = int(SAMPLE_RATE * _seconds_limit(text))
    if len(audio) <= limit:
        return audio
    fade = int(SAMPLE_RATE * 0.05)
    out = audio[:limit].copy()
    out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return out


@app.get("/healthz")
def healthz() -> dict[str, object]:
    return {"model": "global", "version": MODEL_VERSION, "device": "cpu", "warm": warm}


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
    lang = _language(req.language, req.text)
    if lang is None:
        return _err("unsupported_language", "language not supported by this model")
    instruct = _instruct(req.params.exaggeration)
    pieces: list[np.ndarray] = []
    gap = np.zeros(int(SAMPLE_RATE * 0.12), dtype=np.float32)
    try:
        with lock:
            if req.params.seed is not None:
                torch.manual_seed(req.params.seed)
            for chunk in _chunks(req.text):
                wavs, sr = model.generate_custom_voice(
                    text=chunk,
                    language=lang,
                    speaker=VOICES[voice],
                    instruct=instruct,
                    max_new_tokens=int(CODEC_HZ * _seconds_limit(chunk)) + 12,
                )
                wav = np.asarray(wavs[0], dtype=np.float32).reshape(-1)
                if sr != SAMPLE_RATE:
                    wav = librosa.resample(wav, orig_sr=sr, target_sr=SAMPLE_RATE)
                pieces += [_cap(wav, chunk), gap]
    except Exception:
        return _err("internal", "synthesis failed", retryable=True, status=500)
    warm = True
    audio = np.concatenate(pieces[:-1]) if pieces else np.zeros(SAMPLE_RATE // 4, dtype=np.float32)
    if abs(req.params.speed - 1.0) > 0.01:
        audio = librosa.effects.time_stretch(audio, rate=req.params.speed)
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
        watermarked=False,  # Qwen3-TTS has no watermark
    )
