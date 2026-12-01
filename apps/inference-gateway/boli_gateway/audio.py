"""Transcode worker WAV to the requested response_format with ffmpeg."""

import asyncio
import tempfile

CONTENT_TYPES = {"mp3": "audio/mpeg", "wav": "audio/wav", "opus": "audio/ogg", "pcm": "audio/pcm"}
_ARGS = {
    "wav": ["-f", "wav", "-acodec", "pcm_s16le"],
    "mp3": ["-f", "mp3", "-b:a", "64k"],
    "opus": ["-f", "ogg", "-c:a", "libopus", "-b:a", "48k"],
    "pcm": ["-f", "s16le", "-ac", "1"],
}


async def transcode(wav: bytes, fmt: str, sample_rate: int) -> bytes:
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


async def probe_seconds(data: bytes) -> float | None:
    """Duration of an uploaded file via ffprobe; None if it is not decodable audio.

    Uses a temp file because containers like m4a need seeking. The file is removed immediately.
    """
    with tempfile.NamedTemporaryFile() as f:
        f.write(data)
        f.flush()
        proc = await asyncio.create_subprocess_exec(
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            f.name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, _ = await proc.communicate()
    try:
        return float(out.strip())
    except ValueError:
        return None
