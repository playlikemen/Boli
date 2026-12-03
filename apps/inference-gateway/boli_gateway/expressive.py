"""Inline expression tags for speech: delivery styles, reactions, pauses and voice switches.

    नमस्ते! [excited] आज result आया है! [laughs] [pause 1s] [whispers] किसी को बताना मत।

The engine under boli-flash-1 has no emotion control, so tags are rendered by the gateway: the text is
split at each tag, every piece is synthesised with its own speaking rate, and a per-style ffmpeg chain
adjusts pitch, loudness and timbre. Reactions are short spoken interjections ("हा हा हा!") with their
own style. They are approximations of the real thing, and the docs say so.

Rules:
- A delivery tag applies to the text after it until the next delivery tag, `[normal]` or a closing tag.
- Reactions and pauses are inserted where they appear and do not change the current delivery style.
- `[voice:arjun]` switches speaker until the next switch. Only preset voices the caller can use resolve.
- Unknown bracketed text (`[1]`, `[citation needed]`) is left alone and spoken as written.
"""

import asyncio
import re
import wave
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from io import BytesIO

SAMPLE_RATE = 24000
MAX_SEGMENTS = 80
MAX_PAUSE_SECONDS = 5.0
SEAM_SECONDS = 0.06  # tiny gap between pieces so joins do not click
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
TAG = re.compile(r"\[([^\[\]\n]{1,40})\]")
PAUSE_N = re.compile(r"^pause\s*(\d+(?:\.\d+)?)\s*(ms|s|sec|secs|seconds?)?$")
VOICE_SWITCH = re.compile(r"^(?:voice|speaker)\s*:\s*([\w-]+)$")


@dataclass(frozen=True)
class Style:
    speed: float = 1.0
    pitch: float = 0.0  # semitones
    gain_db: float = 0.0
    filters: tuple[str, ...] = ()
    exaggeration: float = 0.5  # emotional intensity for engines with native control (0.5 = neutral)

    @property
    def neutral(self) -> bool:
        return self == Style()


_SOFT = ("highpass=f=420", "lowpass=f=6200", "acompressor=threshold=-28dB:ratio=3")
_PUNCH = ("acompressor=threshold=-20dB:ratio=4:makeup=2",)

STYLES: dict[str, Style] = {
    "normal": Style(),
    "whispers": Style(speed=0.92, gain_db=-11, filters=_SOFT, exaggeration=0.3),
    "excited": Style(speed=1.12, pitch=1.5, gain_db=2, exaggeration=0.9),
    "happy": Style(speed=1.05, pitch=1.0, gain_db=1, exaggeration=0.7),
    "sad": Style(speed=0.86, pitch=-1.5, gain_db=-4, filters=("lowpass=f=7000",), exaggeration=0.3),
    "angry": Style(speed=1.08, pitch=-0.5, gain_db=4, filters=_PUNCH, exaggeration=1.0),
    "shouts": Style(
        speed=1.04, pitch=2.0, gain_db=6, filters=("acompressor=threshold=-18dB:ratio=6:makeup=3",), exaggeration=1.1
    ),
    "calm": Style(speed=0.92, pitch=-0.5, gain_db=-2, exaggeration=0.3),
    "serious": Style(speed=0.94, pitch=-1.0, exaggeration=0.35),
    "nervous": Style(speed=1.1, pitch=0.8, filters=("vibrato=f=6:d=0.12",), exaggeration=0.75),
    "slow": Style(speed=0.8),
    "fast": Style(speed=1.25),
}
STYLE_ALIASES = {
    "neutral": "normal",
    "whisper": "whispers",
    "whispering": "whispers",
    "softly": "whispers",
    "excitedly": "excited",
    "enthusiastic": "excited",
    "cheerful": "happy",
    "cheerfully": "happy",
    "sadly": "sad",
    "angrily": "angry",
    "annoyed": "angry",
    "shout": "shouts",
    "shouting": "shouts",
    "yells": "shouts",
    "calmly": "calm",
    "gently": "calm",
    "seriously": "serious",
    "firmly": "serious",
    "nervously": "nervous",
    "anxious": "nervous",
    "slowly": "slow",
    "quickly": "fast",
    "rushed": "fast",
}


@dataclass(frozen=True)
class Reaction:
    en: str
    hi: str
    style: Style


REACTIONS: dict[str, Reaction] = {
    "laughs": Reaction("Ha ha ha!", "हा हा हा!", Style(speed=1.2, pitch=2.0, gain_db=1, exaggeration=1.0)),
    "chuckles": Reaction("Heh heh.", "हे हे।", Style(speed=1.15, pitch=1.0, gain_db=-3, exaggeration=0.8)),
    "giggles": Reaction("Hee hee!", "ही ही!", Style(speed=1.25, pitch=3.0, gain_db=-2, exaggeration=0.9)),
    "sighs": Reaction(
        "Haahh...", "हाह्ह...", Style(speed=0.7, pitch=-2.0, gain_db=-8, filters=_SOFT, exaggeration=0.35)
    ),
    "gasps": Reaction("Ah!", "आह!", Style(speed=1.2, pitch=3.0, gain_db=-2, exaggeration=0.9)),
    "hmm": Reaction("Hmm...", "हम्म...", Style(speed=0.8, pitch=-1.0, gain_db=-3)),
    "clears throat": Reaction("Ahem.", "अहम्।", Style(pitch=-2.0, gain_db=-2)),
    "um": Reaction("Umm,", "अं...", Style(speed=0.85, gain_db=-4)),
    "wow": Reaction("Wow!", "वाह!", Style(speed=1.05, pitch=2.0, gain_db=2, exaggeration=0.95)),
    "oh": Reaction("Oh!", "अरे!", Style(speed=1.1, pitch=2.0, exaggeration=0.8)),
    "aww": Reaction("Aww.", "ओह्ह।", Style(speed=0.85, pitch=1.0, gain_db=-2, exaggeration=0.6)),
}
REACTION_ALIASES = {
    "laugh": "laughs",
    "laughing": "laughs",
    "chuckle": "chuckles",
    "giggle": "giggles",
    "sigh": "sighs",
    "gasp": "gasps",
    "thinking": "hmm",
    "thinks": "hmm",
    "ahem": "clears throat",
    "uh": "um",
    "hesitates": "um",
    "surprised": "oh",
    "aw": "aww",
}
PAUSES = {"pause": 0.6, "short pause": 0.3, "beat": 0.4, "long pause": 1.4}


@dataclass(frozen=True)
class Speak:
    text: str
    voice: str
    style: Style = field(default_factory=Style)
    reaction: bool = False  # a spoken interjection from a reaction tag


@dataclass(frozen=True)
class Pause:
    seconds: float


Segment = Speak | Pause


def catalogue() -> dict[str, object]:
    """Public list of supported tags, for docs, the playground and the MCP server."""
    return {
        "delivery": sorted(STYLES),
        "reactions": sorted(REACTIONS),
        "pauses": [*PAUSES, "pause 2s", "pause 500ms"],
        "voice_switch": "[voice:<preset id or name>], e.g. [voice:arjun]",
        "aliases": dict(sorted({**STYLE_ALIASES, **REACTION_ALIASES}.items())),
        "note": "Delivery tags last until the next delivery tag or [normal]. Tags count as billed characters.",
    }


def _pause_seconds(tag: str) -> float | None:
    if tag in PAUSES:
        return PAUSES[tag]
    m = PAUSE_N.match(tag)
    if not m:
        return None
    value = float(m.group(1)) / (1000 if m.group(2) == "ms" else 1)
    return min(max(value, 0.05), MAX_PAUSE_SECONDS)


def parse(text: str, voice: str, voices: dict[str, str], voice_langs: dict[str, list[str]]) -> list[Segment]:
    """Split text into speech and pause segments. `voices` maps lower-case names and ids to preset ids."""
    hindi_input = bool(DEVANAGARI.search(text))
    segments: list[Segment] = []
    style, current = Style(), voice
    pos = 0

    def speak(piece: str, st: Style, v: str) -> None:
        if piece.strip(" \t\n,.;:!?।-–—\"'"):
            segments.append(Speak(piece.strip(), v, st))

    for m in TAG.finditer(text):
        raw = m.group(1).strip()
        tag = " ".join(raw.lower().split())
        closing = tag.startswith("/")
        name = tag.lstrip("/")
        name = STYLE_ALIASES.get(name, name)
        reaction = REACTIONS.get(REACTION_ALIASES.get(name, name))
        pause = _pause_seconds(name)
        switch = VOICE_SWITCH.match(name)
        target = voices.get(switch.group(1)) or voices.get(f"preset_{switch.group(1)}") if switch else None
        if not (closing or name in STYLES or reaction or pause is not None or target):
            continue  # not ours: leave it in the text
        speak(text[pos : m.start()], style, current)
        pos = m.end()
        if closing or name == "normal":
            style = Style()
        elif name in STYLES:
            style = STYLES[name]
        elif reaction:
            use_hi = hindi_input and "hi" in voice_langs.get(current, [])
            segments.append(Speak(reaction.hi if use_hi else reaction.en, current, reaction.style, reaction=True))
        elif pause is not None:
            segments.append(Pause(pause))
        elif target:
            current = target
    speak(text[pos:], style, current)
    return segments


def is_plain(segments: list[Segment], voice: str) -> bool:
    """True when no tag changed anything, so the request can take the single-call fast path."""
    return len(segments) <= 1 and all(isinstance(s, Speak) and s.style.neutral and s.voice == voice for s in segments)


def for_native_emotion(style: Style) -> Style:
    """Style for an engine that renders emotion itself: keep loudness and timbre shaping, drop pitch tricks.

    Pitch shifting is what made tagged speech sound processed; a native engine gets the intensity instead.
    """
    keep = tuple(f for f in style.filters if not f.startswith("vibrato"))
    # Time-stretching a natural voice sounds phasey; only the explicit [slow] and [fast] tags change tempo.
    speed = style.speed if style in (STYLES["slow"], STYLES["fast"]) else 1.0
    return Style(speed=speed, gain_db=style.gain_db * 0.5, filters=keep, exaggeration=style.exaggeration)


def _filter_chain(style: Style) -> str:
    parts: list[str] = []
    if style.pitch:
        factor = 2 ** (style.pitch / 12)
        parts += [f"asetrate={SAMPLE_RATE * factor:.0f}", f"aresample={SAMPLE_RATE}", f"atempo={1 / factor:.5f}"]
    parts += style.filters
    if style.gain_db:
        parts.append(f"volume={style.gain_db}dB")
    if style.gain_db > 0 or style.filters:
        parts.append("alimiter=limit=0.95")
    parts.append("afade=t=in:d=0.01")
    return ",".join(parts)


async def _to_pcm(wav: bytes, style: Style) -> bytes:
    """Worker WAV -> styled 24 kHz mono s16le PCM."""
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-af",
        _filter_chain(style),
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "1",
        "-f",
        "s16le",
        "pipe:1",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate(wav)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {err[:200]!r}")
    return out


@dataclass
class Rendered:
    wav: bytes
    audio_seconds: float
    compute_ms: int
    model_version: str
    watermarked: bool


def merge_reactions(segments: list[Segment]) -> list[Segment]:
    """Fold each reaction into the next phrase by the same voice (or the previous one).

    Natural autoregressive engines babble when given a two-word prompt such as "हा हा हा!", so the
    interjection is spoken as part of a real sentence, with that sentence at the reaction's intensity
    if it is higher.
    """
    out: list[Segment] = list(segments)
    i = 0
    while i < len(out):
        seg = out[i]
        if not (isinstance(seg, Speak) and seg.reaction):
            i += 1
            continue
        target = next(
            (j for j in range(i + 1, len(out)) if isinstance(out[j], Speak) and out[j].voice == seg.voice),
            None,
        )
        before = target is None
        if before:
            target = next(
                (j for j in range(i - 1, -1, -1) if isinstance(out[j], Speak) and out[j].voice == seg.voice), None
            )
        if target is None:
            i += 1  # a reaction on its own: nothing to attach it to
            continue
        host = out[target]
        assert isinstance(host, Speak)
        text = f"{host.text} {seg.text}" if before else f"{seg.text} {host.text}"
        style = replace(host.style, exaggeration=max(host.style.exaggeration, seg.style.exaggeration))
        out[target] = Speak(text, host.voice, style)
        del out[i]
    return out


# (text, voice, speed, exaggeration) -> (wav, compute_ms, model_version, watermarked)
Synth = Callable[[str, str, float, float | None], Awaitable[tuple[bytes, int, str, bool]]]


async def render(
    segments: list[Segment], synth: Synth, base_speed: float, parallel: int = 3, native_emotion: bool = False
) -> Rendered:
    """Synthesise every speech segment (bounded parallelism), style it, and join with pauses."""
    gate = asyncio.Semaphore(parallel)
    if native_emotion:
        segments = merge_reactions(segments)

    async def one(seg: Speak) -> tuple[bytes, int, str, bool]:
        style = for_native_emotion(seg.style) if native_emotion else seg.style
        async with gate:
            speed = min(max(base_speed * style.speed, 0.5), 2.0)
            wav, compute_ms, version, marked = await synth(
                seg.text, seg.voice, speed, style.exaggeration if native_emotion else None
            )
        return await _to_pcm(wav, style), compute_ms, version, marked

    speech = [s for s in segments if isinstance(s, Speak)]
    results = iter(await asyncio.gather(*(one(s) for s in speech)))
    pcm = bytearray()
    compute, versions, marked = 0, set(), True
    seam = b"\x00\x00" * int(SAMPLE_RATE * SEAM_SECONDS)
    for seg in segments:
        if isinstance(seg, Pause):
            pcm += b"\x00\x00" * int(SAMPLE_RATE * seg.seconds)
            continue
        chunk, ms, version, wm = next(results)
        if pcm:
            pcm += seam
        pcm += chunk
        compute += ms
        versions.add(version)
        marked = marked and wm
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(bytes(pcm))
    return Rendered(
        wav=buf.getvalue(),
        audio_seconds=round(len(pcm) / 2 / SAMPLE_RATE, 3),
        compute_ms=compute,
        model_version=",".join(sorted(versions)) or "none",
        watermarked=marked and bool(speech),
    )
