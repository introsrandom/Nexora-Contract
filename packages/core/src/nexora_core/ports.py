"""Puertos del núcleo: interfaces que la infraestructura debe implementar.

Definirlas ahora permite que la app de escritorio sustituya almacenamiento y
motor PDF sin tocar el dominio. En la Fase 0 solo existe la implementación
local del almacén; los motores PDF son contratos, no código.
"""

from __future__ import annotations

from datetime import datetime
from typing import BinaryIO, Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Reloj inyectable para que los tests sean deterministas."""

    def now(self) -> datetime:
        """Instante actual en UTC."""


@runtime_checkable
class FileStore(Protocol):
    """Almacén de blobs. Nunca usa el nombre del archivo del usuario como ruta."""

    def put_original(self, data: bytes, suffix: str) -> StoredBlob:
        """Guarda un original inmutable y devuelve su referencia."""

    def read(self, key: str) -> bytes:
        """Lee un blob por su clave interna."""

    def exists(self, key: str) -> bool:
        """Indica si la clave existe."""

    def verify(self, key: str, expected_sha256: str) -> bool:
        """Comprueba la integridad de un blob."""

    def delete(self, key: str) -> None:
        """Elimina un blob (los originales requieren autorización explícita)."""


@runtime_checkable
class StoredBlob(Protocol):
    """Referencia opaca a un blob almacenado."""

    key: str
    sha256: str
    size: int


@runtime_checkable
class PdfEngine(Protocol):
    """Contrato de lectura PDF. Implementación BSD prevista: pdfplumber + pypdf.

    No se implementa en la Fase 0: pertenece a la Fase 4.
    """

    def page_count(self, source: BinaryIO) -> int: ...

    def has_text_layer(self, source: BinaryIO) -> bool: ...


@runtime_checkable
class OcrProvider(Protocol):
    """Contrato de OCR. Fuera del MVP; la implementación se añadirá después."""

    @property
    def available(self) -> bool: ...

    def extract_text(self, image: BinaryIO, *, language: str = "es") -> str: ...


__all__ = ["Clock", "FileStore", "OcrProvider", "PdfEngine", "StoredBlob"]
