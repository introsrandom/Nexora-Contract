"""Preservación de metadatos (D-19).

`docProps` no se limpia ni se reescribe: se copia byte a byte. Tampoco se
introducen fechas nuevas, de modo que dos ejecuciones producen el mismo hash.
"""

from __future__ import annotations

import hashlib

from nexora_core.docx.package import DocxPackage
from nexora_core.errors import ErrorCode, NexoraError

_DOCPROPS_PREFIX = "docprops/"


def docprops_snapshot(package: DocxPackage) -> dict[str, bytes]:
    """Copia inmutable de todas las partes de `docProps`."""
    return {
        name: package.require(name)
        for name in package.names
        if name.lower().startswith(_DOCPROPS_PREFIX)
    }


def docprops_digest(package: DocxPackage) -> str:
    """Hash agregado de `docProps`, útil para golden files y auditoría."""
    digest = hashlib.sha256()
    for name, payload in sorted(docprops_snapshot(package).items()):
        digest.update(name.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(payload)
        digest.update(b"\x00")
    return digest.hexdigest()


def verify_docprops_preserved(before: dict[str, bytes], after: dict[str, bytes]) -> None:
    """Falla si una parte de `docProps` cambió, desapareció o se añadió."""
    if before == after:
        return
    raise NexoraError(
        code=ErrorCode.PROCESSING_FAILED,
        title="Los metadatos no se conservaron",
        detail="La generación alteró docProps; se cancela para no perder información.",
    )


__all__ = ["docprops_digest", "docprops_snapshot", "verify_docprops_preserved"]
