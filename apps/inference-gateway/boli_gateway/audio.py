"""Transcode worker WAV to the requested response_format with ffmpeg."""

import asyncio

CONTENT_TYPES = {"mp3": "audio/mpeg", "wav": "audio/wav", "opus": "audio/ogg", "pcm": "audio/pcm"}
_ARGS = {
    "mp3": ["-f", "mp3", "-b:a", "64k"],
    "opus": ["-f", "ogg", "-c:a", "libopus", "-b:a", "48k"],
    "pcm": ["-f", "s16le", "-ac", "1"],
}


async def transcode(wav: bytes, fmt: str, sample_rate: int) -> bytes:
    if fmt == "wav":
        return wav
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-ar",
        str(sample_rate),
        *_ARGS[fmt],
        "pipe:1",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate(wav)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {err[:200]!r}")
    return out
