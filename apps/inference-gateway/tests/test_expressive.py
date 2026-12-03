import asyncio
import shutil

import pytest
from boli_gateway import expressive as ex

VOICES = {
    "preset_meera": "preset_meera",
    "meera": "preset_meera",
    "preset_arjun": "preset_arjun",
    "arjun": "preset_arjun",
}
LANGS = {"preset_meera": ["hi", "en"], "preset_arjun": ["hi", "en"]}


def parse(text: str) -> list[ex.Segment]:
    return ex.parse(text, "preset_meera", VOICES, LANGS)


def test_plain_text_is_one_neutral_segment() -> None:
    segs = parse("नमस्ते, आज का lesson शुरू करें।")
    assert ex.is_plain(segs, "preset_meera")


def test_delivery_tag_lasts_until_normal() -> None:
    segs = parse("एक [whispers] दो तीन [normal] चार")
    assert [(s.text, s.style) for s in segs if isinstance(s, ex.Speak)] == [
        ("एक", ex.Style()),
        ("दो तीन", ex.STYLES["whispers"]),
        ("चार", ex.Style()),
    ]


def test_reaction_keeps_style_and_follows_script() -> None:
    segs = parse("[excited] वाह [laughs] बढ़िया")
    assert [s.text for s in segs if isinstance(s, ex.Speak)] == ["वाह", "हा हा हा!", "बढ़िया"]
    assert segs[-1].style == ex.STYLES["excited"]  # type: ignore[union-attr]
    assert parse("Great [laughs]")[-1].text == "Ha ha ha!"  # type: ignore[union-attr]


def test_pauses_and_clamping() -> None:
    assert [
        s.seconds for s in parse("a [pause] b [pause 2s] c [pause 500ms] d [pause 99s]") if isinstance(s, ex.Pause)
    ] == [
        0.6,
        2.0,
        0.5,
        ex.MAX_PAUSE_SECONDS,
    ]


def test_voice_switch_and_unknown_tags() -> None:
    segs = parse("hi [voice:arjun] hello [voice:nobody] see [1]")
    speak = [s for s in segs if isinstance(s, ex.Speak)]
    assert speak[0].voice == "preset_meera"
    assert speak[1].voice == "preset_arjun"
    assert "[voice:nobody] see [1]" in speak[1].text  # unknown tags are spoken as written


def test_aliases_and_closing_tags() -> None:
    segs = parse("[Whispering] psst [/whispering] ok")
    assert segs[0].style == ex.STYLES["whispers"]  # type: ignore[union-attr]
    assert segs[1].style == ex.Style()  # type: ignore[union-attr]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_render_joins_segments_with_pauses() -> None:
    import io
    import wave

    def tone(seconds: float) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(ex.SAMPLE_RATE)
            w.writeframes(b"\x10\x00" * int(ex.SAMPLE_RATE * seconds))
        return buf.getvalue()

    calls: list[tuple[float, float | None]] = []

    async def synth(text: str, voice: str, speed: float, exaggeration: float | None) -> tuple[bytes, int, str, bool]:
        calls.append((speed, exaggeration))
        return tone(0.5), 10, "mock@1", False

    out = asyncio.run(ex.render(parse("a [pause 1s] [excited] b"), synth, 1.0))
    assert 1.9 < out.audio_seconds < 2.2  # 0.5 + 1.0 + seam + 0.5 (pitch shift keeps duration)
    assert out.compute_ms == 20
    assert calls[1] == (ex.STYLES["excited"].speed, None)  # DSP engine: tempo from the style, no intensity

    calls.clear()
    asyncio.run(ex.render(parse("a [excited] b [slow] c"), synth, 1.0, native_emotion=True))
    # Native engine: intensity instead of pitch/tempo tricks; only [slow]/[fast] change tempo.
    assert calls == [(1.0, 0.5), (1.0, ex.STYLES["excited"].exaggeration), (ex.STYLES["slow"].speed, 0.5)]


def test_native_style_drops_pitch() -> None:
    native = ex.for_native_emotion(ex.STYLES["excited"])
    assert native.pitch == 0 and native.exaggeration == ex.STYLES["excited"].exaggeration


def test_reactions_fold_into_the_next_phrase_for_native_engines() -> None:
    merged = ex.merge_reactions(parse("वाह [laughs] [whispers] किसी को मत बताना"))
    speak = [s for s in merged if isinstance(s, ex.Speak)]
    assert [s.text for s in speak] == ["वाह", "हा हा हा! किसी को मत बताना"]
    assert speak[1].style.exaggeration == ex.REACTIONS["laughs"].style.exaggeration
    assert speak[1].style.filters == ex.STYLES["whispers"].filters
    trailing = ex.merge_reactions(parse("बधाई हो [laughs]"))
    assert [s.text for s in trailing if isinstance(s, ex.Speak)] == ["बधाई हो हा हा हा!"]
