"""Errores HTTP en formato RFC 9457 (Problem Details).

Un único formato para todo: la UI puede mostrar `detail` y usar `code` para
decidir el mensaje o la acción. Nunca se exponen rutas internas, trazas ni
contenido del documento.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from nexora_core.errors import ErrorCode, NexoraError

PROBLEM_MEDIA_TYPE = "application/problem+json"
PROBLEM_TYPE_BASE = "https://nexora.app/errors"

logger = structlog.get_logger("nexora.errors")

_STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.FILE_TOO_LARGE: 413,
    ErrorCode.UNSUPPORTED_FORMAT: 415,
    ErrorCode.FILE_ENCRYPTED: 422,
    ErrorCode.MACROS_NOT_ALLOWED: 422,
    ErrorCode.ZIP_BOMB_SUSPECTED: 422,
    ErrorCode.INVALID_FILE: 422,
    ErrorCode.VALIDATION_ERROR: 422,
    ErrorCode.STORAGE_UNAVAILABLE: 503,
    ErrorCode.ORIGINAL_NOT_FOUND: 404,
    ErrorCode.ORIGINAL_HASH_MISMATCH: 409,
    ErrorCode.INVALID_STORAGE_KEY: 400,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.METHOD_NOT_ALLOWED: 405,
    ErrorCode.CONFLICT: 409,
    ErrorCode.PROCESSING_FAILED: 500,
    ErrorCode.TIMEOUT: 504,
    ErrorCode.INTERNAL_ERROR: 500,
}


class ProblemDetail(BaseModel):
    """Cuerpo de error RFC 9457 con extensiones de NEXORA."""

    type: str = Field(description="URI que identifica el tipo de problema")
    title: str
    status: int
    code: str
    detail: str
    request_id: str | None = None


def problem_response(
    request: Request,
    *,
    status: int,
    code: ErrorCode,
    title: str,
    detail: str,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{PROBLEM_TYPE_BASE}/{code.value.lower().replace('_', '-')}",
        "title": title,
        "status": status,
        "code": code.value,
        "detail": detail,
        "request_id": getattr(request.state, "request_id", None),
    }
    if extra:
        for key, value in extra.items():
            if key not in body:
                body[key] = value
    return JSONResponse(status_code=status, content=body, media_type=PROBLEM_MEDIA_TYPE)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NexoraError)
    async def _nexora_error(request: Request, exc: NexoraError) -> JSONResponse:
        status = _STATUS_BY_CODE.get(exc.code, 500)
        if status >= 500:
            logger.error(
                "domain.error",
                code=exc.code.value,
                title=exc.title,
                detail=exc.detail,
            )
        return problem_response(
            request,
            status=status,
            code=exc.code,
            title=exc.title,
            detail=exc.detail,
            extra=exc.extra,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {
                "loc": [str(part) for part in error.get("loc", ())],
                "msg": error.get("msg", "Valor no válido"),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        return problem_response(
            request,
            status=422,
            code=ErrorCode.VALIDATION_ERROR,
            title="Datos no válidos",
            detail="La solicitud contiene datos que no cumplen el formato esperado.",
            extra={"errors": errors},
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            code, title = ErrorCode.NOT_FOUND, "No encontrado"
        elif exc.status_code == 405:
            code, title = ErrorCode.METHOD_NOT_ALLOWED, "Método no permitido"
        elif 400 <= exc.status_code < 500:
            code, title = ErrorCode.VALIDATION_ERROR, "Solicitud no válida"
        else:
            code, title = ErrorCode.INTERNAL_ERROR, "Error interno"
        return problem_response(
            request,
            status=exc.status_code,
            code=code,
            title=title,
            detail="La operación solicitada no se puede completar.",
        )

    @app.exception_handler(Exception)
    async def _unhandled_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled.error", error_type=type(exc).__name__)
        return problem_response(
            request,
            status=500,
            code=ErrorCode.INTERNAL_ERROR,
            title="Error interno",
            detail="No se pudo completar la operación. Inténtalo de nuevo.",
        )


__all__ = [
    "PROBLEM_MEDIA_TYPE",
    "ProblemDetail",
    "install_error_handlers",
    "problem_response",
]
