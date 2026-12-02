"""Middleware de contexto de petición: request_id y log de acceso."""

from __future__ import annotations

import time
from uuid import uuid4

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = structlog.get_logger("nexora.http")
REQUEST_ID_HEADER = b"x-request-id"
_MAX_REQUEST_ID_LENGTH = 64


class RequestContextMiddleware:
    """Añade `request_id` al estado, a la respuesta y al contexto de logs.

    Se implementa como ASGI puro (no `BaseHTTPMiddleware`) para no interferir
    con respuestas en streaming, que serán necesarias para descargas.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _incoming_request_id(scope) or uuid4().hex
        state = scope.setdefault("state", {})
        state["request_id"] = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((REQUEST_ID_HEADER, request_id.encode("ascii", "replace")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            logger.info(
                "request.completed",
                method=scope.get("method"),
                path=scope.get("path"),
                status=status_code,
                duration_ms=round((time.perf_counter() - start) * 1000, 2),
            )
            structlog.contextvars.clear_contextvars()


def _incoming_request_id(scope: Scope) -> str | None:
    headers: list[tuple[bytes, bytes]] = scope.get("headers", [])
    for key, value in headers:
        if key.lower() == REQUEST_ID_HEADER:
            candidate = value.decode("ascii", "ignore").strip()
            if candidate:
                return candidate[:_MAX_REQUEST_ID_LENGTH]
    return None


__all__ = ["RequestContextMiddleware"]
