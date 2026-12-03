"""The /infer worker contract (docs/PRD.md section 9). The only coupling between platform and models.

Workers import only from this package (R1). Nothing here carries tenant identity.
"""

from typing import Literal

from pydantic import BaseModel, Field


class VoiceRef(BaseModel):
    kind: Literal["preset", "embedding"]
    id: str | None = None
    embedding_url: str | None = None
    reference_text: str | None = None


class InferParams(BaseModel):
    sample_rate: int = Field(24000, ge=8000, le=48000)
    format: Literal["mp3", "wav", "pcm", "opus"] = "wav"
    speed: float = Field(1.0, ge=0.5, le=2.0)
    seed: int | None = None
    # Emotional intensity, 0 = flat, 0.5 = neutral, 1+ = very expressive. Engines without native
    # emotion control ignore it (the gateway shapes their audio instead).
    exaggeration: float | None = Field(None, ge=0.0, le=1.5)


class InferRequest(BaseModel):
    job_id: str
    capability: Literal["tts", "asr", "embed_voice"]
    text: str | None = None
    audio_b64: str | None = None  # asr input; TODO(open-question): switch to signed R2 audio_url once F-009 lands
    language: str | None = None
    voice_ref: VoiceRef | None = None
    params: InferParams = InferParams()
    stream: bool = False
    watermark: bool = True


class WordTiming(BaseModel):
    word: str
    start: float
    end: float


class InferResponse(BaseModel):
    job_id: str
    audio_b64: str
    audio_seconds: float
    compute_ms: int
    model_version: str
    watermarked: bool = False
    word_timings: list[WordTiming] = []


class Segment(BaseModel):
    start: float
    end: float
    text: str


class AsrResponse(BaseModel):
    job_id: str
    text: str
    language: str
    audio_seconds: float
    compute_ms: int
    model_version: str
    segments: list[Segment] = []
    words: list[WordTiming] = []


ErrorCode = Literal["unsupported_language", "text_too_long", "invalid_voice_ref", "oom", "timeout", "internal"]
RETRYABLE: frozenset[str] = frozenset({"oom", "timeout", "internal"})


class InferErrorBody(BaseModel):
    code: ErrorCode
    message: str
    retryable: bool


class InferError(BaseModel):
    error: InferErrorBody
