"""Límites operativos y política de retención.

Fuente única de verdad. `docs/limits.md` y la configuración de la API deben
coincidir con estos valores; un test lo verifica.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class Limits:
    """Límites de entrada y de procesamiento (Fase 0: definidos, aún no aplicados)."""

    max_upload_bytes: int = 25 * 1024 * 1024
    max_pdf_pages: int = 150
    max_zip_entries: int = 10_000
    max_uncompressed_bytes: int = 250 * 1024 * 1024
    max_compression_ratio: int = 100
    max_fields: int = 500
    max_clauses: int = 300
    max_field_value_chars: int = 2_000
    analysis_timeout_seconds: int = 60
    render_timeout_seconds: int = 120
    max_concurrent_conversions: int = 2
    allowed_extensions: frozenset[str] = field(default_factory=lambda: frozenset({".docx", ".pdf"}))
    rejected_extensions: Mapping[str, str] = field(
        default_factory=lambda: MappingProxyType(
            {
                ".doc": "Formato antiguo de Word. Guarda el documento como .docx.",
                ".docm": "Los documentos con macros no están permitidos.",
                ".dotm": "Las plantillas con macros no están permitidas.",
                ".dotx": "Abre la plantilla y guárdala como documento .docx.",
                ".rtf": "Convierte el archivo a .docx antes de importarlo.",
                ".odt": "Convierte el archivo a .docx antes de importarlo.",
            }
        )
    )

    def is_allowed_extension(self, suffix: str) -> bool:
        return suffix.lower() in self.allowed_extensions

    def rejection_reason(self, suffix: str) -> str | None:
        return self.rejected_extensions.get(suffix.lower())


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    """Plazos de conservación. Se aplican en la Fase 2 (borrado) y Fase 5 (purga)."""

    original_grace_days: int = 30
    preview_days: int = 7
    tmp_hours: int = 24
    log_days: int = 30
    audit_days: int = 365
    backup_days: int = 30

    def __post_init__(self) -> None:
        for name, value in (
            ("original_grace_days", self.original_grace_days),
            ("preview_days", self.preview_days),
            ("tmp_hours", self.tmp_hours),
            ("log_days", self.log_days),
            ("audit_days", self.audit_days),
            ("backup_days", self.backup_days),
        ):
            if value <= 0:
                raise ValueError(f"{name} debe ser positivo")


DEFAULT_LIMITS = Limits()
DEFAULT_RETENTION = RetentionPolicy()

__all__ = ["DEFAULT_LIMITS", "DEFAULT_RETENTION", "Limits", "RetentionPolicy"]
