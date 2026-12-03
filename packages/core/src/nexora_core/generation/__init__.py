"""Generación de documentos DOCX."""

from __future__ import annotations

from nexora_core.generation.diff import diff_payload, render_diff
from nexora_core.generation.engine import (
    AppliedChange,
    GenerationResult,
    SkippedChange,
    Substitution,
    generate,
)
from nexora_core.generation.metadata import (
    docprops_digest,
    docprops_snapshot,
    verify_docprops_preserved,
)

__all__ = [
    "AppliedChange",
    "GenerationResult",
    "SkippedChange",
    "Substitution",
    "diff_payload",
    "docprops_digest",
    "docprops_snapshot",
    "generate",
    "render_diff",
    "verify_docprops_preserved",
]
