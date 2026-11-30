"""Error envelope (PRD section 10.5). One handler maps typed errors; never leak stack traces or upstream names."""

from fastapi import Request
from fastapi.responses import JSONResponse

from .config import settings


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        type_: str,
        message: str,
        code: str | None = None,
        param: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status, self.type, self.message = status, type_, message
        self.code, self.param, self.headers = code or type_, param, headers or {}


def envelope(
    request: Request, status: int, type_: str, message: str, code: str, param: str | None
) -> dict[str, object]:
    return {
        "error": {
            "type": type_,
            "code": code,
            "message": message,
            "param": param,
            "request_id": getattr(request.state, "request_id", None),
            "docs_url": f"{settings.public_docs_url}#errors-{type_}",
        }
    }


async def api_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    return JSONResponse(
        envelope(request, exc.status, exc.type, exc.message, exc.code, exc.param), exc.status, headers=exc.headers
    )


async def validation_handler(request: Request, exc: Exception) -> JSONResponse:
    errors = getattr(exc, "errors", lambda: [])()
    first = errors[0] if errors else {}
    loc = ".".join(str(p) for p in first.get("loc", []) if p != "body") or None
    return JSONResponse(
        envelope(request, 400, "invalid_request_error", first.get("msg", "Invalid request"), "invalid_request", loc),
        400,
    )


async def unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(envelope(request, 500, "api_error", "Internal error", "internal", None), 500)
