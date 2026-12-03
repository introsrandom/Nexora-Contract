"""Validación de entrada: guardas de archivo y de paquete OOXML."""

from __future__ import annotations

from nexora_core.validation.file_guard import FileReport, validate_docx
from nexora_core.validation.ooxml_guard import (
    ExternalRelationship,
    PackageReport,
    PartInfo,
    inspect_package,
)

__all__ = [
    "ExternalRelationship",
    "FileReport",
    "PackageReport",
    "PartInfo",
    "inspect_package",
    "validate_docx",
]
