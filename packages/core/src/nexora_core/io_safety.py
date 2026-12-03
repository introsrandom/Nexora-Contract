"""Lectura de archivos con comprobación previa de tamaño.

El límite de subida debe aplicarse antes de cargar el archivo en memoria. La
lectura acotada cubre además la carrera entre `stat` y `open`: si el archivo
crece, no se lee más de `max_upload_bytes + 1` bytes.
"""

from __future__ import annotations

from pathlib import Path

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import DEFAULT_LIMITS, Limits

_CHUNK_SIZE = 1024 * 1024


def format_size_limit(max_bytes: int) -> str:
    """Formatea el límite para los mensajes de error de usuario."""
    if max_bytes > 0 and max_bytes % (1024 * 1024) == 0:
        return f"{max_bytes // (1024 * 1024)} MB"
    if max_bytes > 0 and max_bytes % 1024 == 0:
        return f"{max_bytes // 1024} KB"
    return f"{max_bytes} bytes"


def read_file_bounded(path: Path | str, *, limits: Limits = DEFAULT_LIMITS) -> bytes:
    """Lee un archivo rechazándolo por tamaño antes y durante la lectura."""
    resolved = Path(path)
    max_bytes = limits.max_upload_bytes

    size = resolved.stat().st_size
    if size > max_bytes:
        raise _too_large(max_bytes)

    with resolved.open("rb") as handle:
        data = handle.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise _too_large(max_bytes)
    return data


def _too_large(max_bytes: int) -> NexoraError:
    return NexoraError(
        code=ErrorCode.FILE_TOO_LARGE,
        title="Archivo demasiado grande",
        detail=f"El archivo supera el límite de {format_size_limit(max_bytes)}.",
    )


__all__ = ["format_size_limit", "read_file_bounded"]
