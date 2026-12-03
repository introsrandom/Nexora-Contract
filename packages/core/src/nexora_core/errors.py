"""Catálogo de errores de dominio y límites compartidos.

Los códigos son estables: la API los traduce a HTTP y la interfaz los traduce a
mensajes humanos. Un código nunca cambia de significado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    """Códigos estables de error de NEXORA.

    Se usan en la API, en los logs y en la UI. No incluyen texto para el usuario:
    el mensaje humano se construye en la capa que conoce el idioma.
    """

    # Entrada y validación
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
    FILE_ENCRYPTED = "FILE_ENCRYPTED"
    MACROS_NOT_ALLOWED = "MACROS_NOT_ALLOWED"
    ZIP_BOMB_SUSPECTED = "ZIP_BOMB_SUSPECTED"
    INVALID_FILE = "INVALID_FILE"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    TRACKED_CHANGES_PRESENT = "TRACKED_CHANGES_PRESENT"
    DOCUMENT_PROTECTED = "DOCUMENT_PROTECTED"
    EXTERNAL_CONTENT_BLOCKED = "EXTERNAL_CONTENT_BLOCKED"

    # Almacenamiento e integridad
    STORAGE_UNAVAILABLE = "STORAGE_UNAVAILABLE"
    ORIGINAL_NOT_FOUND = "ORIGINAL_NOT_FOUND"
    ORIGINAL_HASH_MISMATCH = "ORIGINAL_HASH_MISMATCH"
    INVALID_STORAGE_KEY = "INVALID_STORAGE_KEY"

    # Recursos
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    CONFLICT = "CONFLICT"

    # Procesamiento
    PROCESSING_FAILED = "PROCESSING_FAILED"
    TIMEOUT = "TIMEOUT"

    # Anclas y edición
    ANCHOR_INVALID = "ANCHOR_INVALID"
    ANCHOR_AMBIGUOUS = "ANCHOR_AMBIGUOUS"

    # Servidor
    INTERNAL_ERROR = "INTERNAL_ERROR"


@dataclass(slots=True)
class NexoraError(Exception):
    """Error de dominio con información estructurada y sin detalles internos.

    Nunca incluye rutas del sistema, contenido de documentos ni trazas: eso
    queda en los logs, redactado.
    """

    code: ErrorCode
    title: str
    detail: str
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # `super()` sin argumentos falla en Python 3.11 cuando el dataclass usa
        # `slots=True`: la clase se recrea y la celda `__class__` deja de ser la
        # del objeto. La llamada explícita es equivalente y funciona en 3.11+.
        Exception.__init__(self, f"{self.code}: {self.detail}")

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}"
