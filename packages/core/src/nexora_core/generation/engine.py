"""Motor de generación: sustitución quirúrgica y escritura atómica.

Nunca escribe sobre el original. Aplica solo las sustituciones explícitas cuyas
anclas resuelven de forma inequívoca; las ambiguas o perdidas se devuelven como
omitidas para que el usuario confirme.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lxml import etree

from nexora_core.docx.anchor import Anchor, AnchorResolution, resolve_anchor
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure_from_trees
from nexora_core.docx.text_map import normalize_text, read_paragraph, replace_range
from nexora_core.generation.metadata import (
    docprops_snapshot,
    verify_docprops_preserved,
)
from nexora_core.limits import DEFAULT_LIMITS, Limits

_DOCUMENT_PART = "word/document.xml"
_HEADER_FOOTER_PARTS = ("word/header", "word/footer")


@dataclass(frozen=True, slots=True)
class Substitution:
    """Cambio explícito que el usuario ha confirmado."""

    field_id: str
    anchor: Anchor
    value: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "anchor": self.anchor.to_dict(),
            "value": self.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Substitution:
        anchor_data = data.get("anchor")
        if not isinstance(anchor_data, dict):
            raise ValueError("La sustitución no contiene un ancla.")
        return cls(
            field_id=str(data.get("field_id", "")),
            anchor=Anchor.from_dict(anchor_data),
            value=str(data.get("value", "")),
        )


@dataclass(frozen=True, slots=True)
class AppliedChange:
    field_id: str
    before: str
    after: str
    part: str
    paragraph_index: int
    start: int
    end: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "before": self.before,
            "after": self.after,
            "part": self.part,
            "paragraph_index": self.paragraph_index,
            "start": self.start,
            "end": self.end,
        }


@dataclass(frozen=True, slots=True)
class SkippedChange:
    field_id: str
    status: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "status": self.status,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class GenerationResult:
    output: Path
    sha256: str
    applied: tuple[AppliedChange, ...] = field(default_factory=tuple)
    skipped: tuple[SkippedChange, ...] = field(default_factory=tuple)
    limitations: tuple[str, ...] = field(default_factory=tuple)
    docprops_preserved: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "output": {"path": str(self.output), "sha256": self.sha256},
            "applied": [change.to_dict() for change in self.applied],
            "skipped": [change.to_dict() for change in self.skipped],
            "limitations": list(self.limitations),
            "docprops_preserved": self.docprops_preserved,
        }


def generate(
    package: DocxPackage,
    substitutions: list[Substitution],
    destination: Path | str,
    *,
    expected_source_sha256: str | None = None,
    limits: Limits = DEFAULT_LIMITS,
) -> GenerationResult:
    """Genera un DOCX nuevo aplicando las sustituciones confirmadas."""
    package.ensure_editable()
    working = package.copy()
    names = [
        name
        for name in working.names
        if name == _DOCUMENT_PART
        or (name.lower().startswith(_HEADER_FOOTER_PARTS) and name.lower().endswith(".xml"))
    ]
    trees = {name: working.tree(name) for name in names}
    structure = read_structure_from_trees(trees, names=names)
    docprops_before = docprops_snapshot(working)

    accepted: list[tuple[Substitution, AnchorResolution]] = []
    skipped: list[SkippedChange] = []
    for substitution in substitutions:
        if len(substitution.value) > limits.max_field_value_chars:
            skipped.append(
                SkippedChange(
                    field_id=substitution.field_id,
                    status="value_too_long",
                    reason=(f"El valor supera {limits.max_field_value_chars} caracteres."),
                )
            )
            continue
        resolution = resolve_anchor(substitution.anchor, structure)
        if not resolution.usable:
            skipped.append(
                SkippedChange(
                    field_id=substitution.field_id,
                    status=resolution.status,
                    reason=resolution.detail or "El ancla no se pudo resolver.",
                )
            )
            continue
        accepted.append((substitution, resolution))

    filtered: list[tuple[Substitution, AnchorResolution]] = []
    last_end: dict[tuple[str, int], int] = {}
    for substitution, resolution in sorted(accepted, key=_resolution_start):
        paragraph = resolution.paragraph
        span = resolution.span
        if paragraph is None or span is None:  # pragma: no cover - usable implica ambos
            continue
        # La identidad real es el párrafo resuelto, no el XPath del ancla: dos
        # anclas distintas pueden apuntar al mismo párrafo.
        key = (paragraph.part, paragraph.index)
        if key in last_end and span[0] < last_end[key]:
            skipped.append(
                SkippedChange(
                    field_id=substitution.field_id,
                    status="overlapping",
                    reason="El rango se solapa con otro cambio confirmado.",
                )
            )
            continue
        filtered.append((substitution, resolution))
        last_end[key] = span[1]

    grouped: dict[tuple[str, int], list[tuple[Substitution, AnchorResolution]]] = defaultdict(list)
    for substitution, resolution in filtered:
        paragraph = resolution.paragraph
        if paragraph is None:  # pragma: no cover - usable implica párrafo
            continue
        grouped[(paragraph.part, paragraph.index)].append((substitution, resolution))

    applied: list[AppliedChange] = []
    changed_parts: set[str] = set()
    for items in grouped.values():
        paragraph = items[0][1].paragraph
        if paragraph is None:  # pragma: no cover - usable implica párrafo
            continue
        for substitution, resolution in sorted(items, key=_span_start, reverse=True):
            span = resolution.span
            if span is None:  # pragma: no cover - usable implica rango
                continue
            current = read_paragraph(paragraph.element)
            start, end = span
            if not 0 <= start < end <= len(current.text):
                skipped.append(
                    SkippedChange(
                        field_id=substitution.field_id,
                        status="text_changed",
                        reason="El rango del ancla ya no existe en el párrafo actual.",
                    )
                )
                continue
            before = current.text[start:end]
            if not _quote_matches(before, resolution.anchor.quote):
                skipped.append(
                    SkippedChange(
                        field_id=substitution.field_id,
                        status="text_changed",
                        reason="El texto del ancla ya no coincide con el párrafo actual.",
                    )
                )
                continue
            replace_range(
                current,
                start,
                end,
                substitution.value,
                max_length=limits.max_field_value_chars,
            )
            applied.append(
                AppliedChange(
                    field_id=substitution.field_id,
                    before=before,
                    after=substitution.value,
                    part=paragraph.part,
                    paragraph_index=paragraph.index,
                    start=start,
                    end=end,
                )
            )
            changed_parts.add(paragraph.part)

    for part in changed_parts:
        working.replace(part, _serialize(trees[part]))

    docprops_after = docprops_snapshot(working)
    verify_docprops_preserved(docprops_before, docprops_after)

    output = Path(destination)
    digest = working.save_atomic(output, expected_source_sha256=expected_source_sha256)

    applied.sort(key=lambda change: (change.part, change.paragraph_index, change.start))
    return GenerationResult(
        output=output,
        sha256=digest,
        applied=tuple(applied),
        skipped=tuple(skipped),
        limitations=structure.limitations,
        docprops_preserved=True,
    )


def _span_start(item: tuple[Substitution, AnchorResolution]) -> int:
    span = item[1].span
    return span[0] if span is not None else -1


def _resolution_start(item: tuple[Substitution, AnchorResolution]) -> tuple[str, int, int]:
    resolution = item[1]
    paragraph = resolution.paragraph
    if paragraph is None:  # pragma: no cover - usable implica párrafo
        return (resolution.anchor.part, -1, _span_start(item))
    return (paragraph.part, paragraph.index, _span_start(item))


def _quote_matches(before: str, quote: str) -> bool:
    return before == quote or normalize_text(before) == normalize_text(quote)


def _serialize(root: etree._Element) -> bytes:
    return bytes(
        etree.tostring(
            root,
            xml_declaration=True,
            encoding="UTF-8",
            standalone=True,
        )
    )


__all__ = [
    "AppliedChange",
    "GenerationResult",
    "SkippedChange",
    "Substitution",
    "generate",
]
