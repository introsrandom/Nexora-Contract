"""Núcleo de documentos DOCX.

Los módulos de este paquete no conocen la web ni la base de datos: reciben bytes
o rutas y devuelven estructuras de datos. Ninguno escribe sobre el original.
"""

from __future__ import annotations

from nexora_core.docx.package import DocxPackage, PackageInspection
from nexora_core.docx.structure import (
    DocumentStructure,
    ParagraphInfo,
    SectionInfo,
    TableInfo,
    element_xpath,
    find_by_xpath,
    read_structure,
)
from nexora_core.docx.text_map import (
    CharSlot,
    ParagraphText,
    apply_changes,
    normalize_text,
    paragraph_style,
    read_paragraph,
    replace_range,
)

__all__ = [
    "CharSlot",
    "DocumentStructure",
    "DocxPackage",
    "PackageInspection",
    "ParagraphInfo",
    "ParagraphText",
    "SectionInfo",
    "TableInfo",
    "apply_changes",
    "element_xpath",
    "find_by_xpath",
    "normalize_text",
    "paragraph_style",
    "read_paragraph",
    "read_structure",
    "replace_range",
]
