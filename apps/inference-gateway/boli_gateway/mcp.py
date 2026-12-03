"""Boli as an MCP server: POST /v1/mcp (Streamable HTTP, stateless, JSON responses).

Auth is the same API key as the REST API (`Authorization: Bearer boli_live_...` or `x-api-key`).
Tools call the same code paths as REST, so billing, rate limits and provenance are identical.
JSON-RPC is handled here directly; the protocol surface we need (initialize, ping, tools/list,
tools/call) is small enough that an SDK dependency would add more than it saves.
"""

import asyncio
import base64
import ipaddress
import json
import socket
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx
import structlog
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from . import expressive
from .auth import Principal
from .errors import ApiError

log = structlog.get_logger()
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_FETCH_BYTES = 25 * 1024 * 1024
MIME = {"mp3": "audio/mpeg", "wav": "audio/wav", "opus": "audio/ogg"}

INSTRUCTIONS = (
    "Boli turns Hindi, Hinglish and English text into speech and transcribes audio. "
    "In text_to_speech you can direct delivery with inline tags: [excited], [whispers], [sad], [laughs], "
    "[sighs], [pause 1s], [voice:arjun]. Call list_expression_tags for the full list. "
    "Credits are characters for speech and audio seconds for transcription; check get_credits."
)


@dataclass
class Deps:
    authenticate: Callable[[Request], Awaitable[Principal]]
    speak: Callable[[Principal, dict[str, Any], str], Awaitable[tuple[bytes, dict[str, str]]]]
    transcribe: Callable[[Principal, bytes, str | None, str], Awaitable[dict[str, Any]]]
    voices: Callable[[Principal], Awaitable[list[dict[str, Any]]]]
    credits: Callable[[Principal], Awaitable[dict[str, Any]]]
    http: Callable[[], httpx.AsyncClient]


TOOLS: list[dict[str, Any]] = [
    {
        "name": "text_to_speech",
        "title": "Speak text",
        "description": (
            "Synthesise speech from Hindi, Hinglish or English text and return the audio. "
            "Supports inline expression tags such as [excited], [whispers], [laughs], [sighs], [pause 1s] "
            "and [voice:arjun] for a second speaker. Costs one credit per input character."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to speak, optionally with expression tags."},
                "voice": {
                    "type": "string",
                    "description": "Preset voice id from list_voices.",
                    "default": "preset_meera",
                },
                "model": {
                    "type": "string",
                    "enum": ["boli-expressive-1", "boli-flash-1", "boli-global-1", "boli-lite-1"],
                    "default": "boli-expressive-1",
                    "description": (
                        "boli-expressive-1: natural and emotional, slower. boli-flash-1: fast, flatter. "
                        "boli-global-1: 10 world languages, no Hindi. boli-lite-1: tiny, English only."
                    ),
                },
                "speed": {"type": "number", "minimum": 0.5, "maximum": 2.0, "default": 1.0},
                "language": {"type": "string", "enum": ["hi", "en"], "description": "Detected if omitted."},
                "format": {"type": "string", "enum": ["mp3", "wav", "opus"], "default": "mp3"},
            },
            "required": ["text"],
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
    },
    {
        "name": "transcribe_audio",
        "title": "Transcribe audio",
        "description": (
            "Transcribe speech to text from a public https URL or base64 audio (mp3, wav, m4a, webm, ogg; "
            "up to 25 MB). Code-mixed Hindi-English is kept as spoken. Billed per second of audio."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "audio_url": {"type": "string", "description": "Public http(s) URL of the audio file."},
                "audio_base64": {"type": "string", "description": "Audio file bytes, base64 encoded."},
                "language": {"type": "string", "description": "ISO code such as hi or en. Detected if omitted."},
                "format": {"type": "string", "enum": ["text", "srt", "vtt", "json"], "default": "text"},
            },
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    },
    {
        "name": "list_voices",
        "title": "List voices",
        "description": "Preset voices available to this account, with their languages.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "list_expression_tags",
        "title": "List expression tags",
        "description": "Every inline tag text_to_speech understands: delivery styles, reactions, pauses, voice switch.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "get_credits",
        "title": "Credit balance",
        "description": "Available and reserved credits and the current plan.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True},
    },
]


def _text(value: Any, error: bool = False) -> dict[str, Any]:
    body = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2, default=str)
    return {"content": [{"type": "text", "text": body}], "isError": error}


async def _public_url_bytes(client: httpx.AsyncClient, url: str) -> bytes:
    """Fetch audio from a URL the caller supplied without letting it reach private networks (SSRF).

    Every resolved address must be globally routable and redirects are not followed. A DNS answer that
    changes between this check and the connection is not covered; the fetch has no credentials to steal.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("audio_url must be an http(s) URL.")
    infos = await asyncio.get_running_loop().getaddrinfo(parsed.hostname, parsed.port, type=socket.SOCK_STREAM)
    if not infos or not all(ipaddress.ip_address(i[4][0]).is_global for i in infos):
        raise ValueError("audio_url must point to a public address.")
    async with client.stream("GET", url, follow_redirects=False, timeout=60) as r:
        if r.status_code != 200:
            raise ValueError(f"Fetching audio_url returned HTTP {r.status_code}.")
        data = bytearray()
        async for chunk in r.aiter_bytes():
            data += chunk
            if len(data) > MAX_FETCH_BYTES:
                raise ValueError("Audio exceeds 25 MB.")
    return bytes(data)


def register(app: FastAPI, deps: Deps) -> None:
    async def call_tool(p: Principal, name: str, args: dict[str, Any], request_id: str) -> dict[str, Any]:
        if name == "text_to_speech":
            fmt = args.get("format", "mp3")
            body = {
                "model": args.get("model") or "boli-expressive-1",
                "input": args.get("text", ""),
                "voice": args.get("voice") or "preset_meera",
                "speed": args.get("speed", 1.0),
                "language": args.get("language"),
                "response_format": fmt,
            }
            audio, headers = await deps.speak(p, body, request_id)
            summary = {
                "audio_seconds": float(headers["X-Audio-Seconds"]),
                "credits_billed": int(headers["X-Characters-Billed"]),
                "credits_remaining": int(headers["X-Credits-Remaining"]),
                "provenance_id": headers["X-Provenance-Id"],
            }
            return {
                "content": [
                    {
                        "type": "audio",
                        "data": base64.b64encode(audio).decode(),
                        "mimeType": MIME.get(fmt, "audio/mpeg"),
                    },
                    {"type": "text", "text": json.dumps(summary)},
                ],
                "isError": False,
            }
        if name == "transcribe_audio":
            if args.get("audio_base64"):
                try:
                    data = base64.b64decode(args["audio_base64"], validate=True)
                except ValueError:
                    return _text("audio_base64 is not valid base64.", True)
            elif args.get("audio_url"):
                try:
                    data = await _public_url_bytes(deps.http(), args["audio_url"])
                except (ValueError, httpx.HTTPError) as e:
                    return _text(str(e) or "Could not fetch audio_url.", True)
            else:
                return _text("Pass audio_url or audio_base64.", True)
            out = await deps.transcribe(p, data, args.get("language"), request_id)
            fmt = args.get("format", "text")
            return _text(out["text"] if fmt == "text" else out[fmt] if fmt in ("srt", "vtt") else out["json"])
        if name == "list_voices":
            return _text(await deps.voices(p))
        if name == "list_expression_tags":
            return _text(expressive.catalogue())
        if name == "get_credits":
            return _text(await deps.credits(p))
        return _text(f"Unknown tool {name}.", True)

    async def handle(msg: Any, p: Principal, request_id: str) -> dict[str, Any] | None:
        if not isinstance(msg, dict) or "method" not in msg or "id" not in msg:
            return None  # notifications and client responses need no reply
        mid, method, params = msg["id"], msg["method"], msg.get("params") or {}

        def ok(result: dict[str, Any]) -> dict[str, Any]:
            return {"jsonrpc": "2.0", "id": mid, "result": result}

        if method == "initialize":
            asked = params.get("protocolVersion")
            return ok(
                {
                    "protocolVersion": asked if asked in VERSIONS else VERSIONS[1],
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "boli", "title": "Boli voice", "version": "0.2.0"},
                    "instructions": INSTRUCTIONS,
                }
            )
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": TOOLS})
        if method == "tools/call":
            try:
                return ok(await call_tool(p, str(params.get("name")), params.get("arguments") or {}, request_id))
            except ApiError as e:
                return ok(_text(f"{e.type}: {e.message}", True))
            except ValidationError as e:
                first = e.errors()[0] if e.errors() else {}
                return ok(_text(f"invalid_request_error: {first.get('msg', 'invalid arguments')}", True))
            except Exception:
                log.exception("mcp_tool_failed", request_id=request_id, tool=params.get("name"))
                return ok(_text("api_error: internal error", True))
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    @app.post("/v1/mcp", include_in_schema=False)
    async def mcp_post(request: Request) -> Response:
        try:
            p = await deps.authenticate(request)
        except ApiError as e:
            return JSONResponse(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32001, "message": e.message}},
                401,
                headers={"WWW-Authenticate": 'Bearer realm="boli", error="invalid_token"'},
            )
        try:
            payload = await request.json()
        except ValueError:
            return JSONResponse(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}, 400
            )
        batch = isinstance(payload, list)
        replies = [r for m in (payload if batch else [payload]) if (r := await handle(m, p, request.state.request_id))]
        if not replies:
            return Response(status_code=202)
        return JSONResponse(replies if batch else replies[0])

    @app.api_route("/v1/mcp", methods=["GET", "DELETE"], include_in_schema=False)
    async def mcp_other() -> Response:
        # Stateless server: no standalone SSE stream and no sessions to end.
        return JSONResponse(
            {"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": "POST JSON-RPC to this endpoint."}},
            405,
            headers={"Allow": "POST"},
        )
