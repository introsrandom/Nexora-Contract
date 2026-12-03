"""Fusión de candidatos y niveles de confianza.

Regla de oro: la fusión **no aplica nada**. Devuelve una lista ordenada y sin
solapamientos para que la interfaz o el CLI la muestren al usuario.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Literal

from nexora_core.deadline import Deadline
from nexora_core.docx.anchor import Anchor, build_anchor
from nexora_core.docx.structure import ParagraphInfo
from nexora_core.limits import DEFAULT_LIMITS, Limits

Layer = Literal["structural", "rules"]
ConfidenceLevel = Literal["high", "medium", "low"]


@dataclass(frozen=True, slots=True)
class Candidate:
    """Posible campo detectado, con su ancla y su confianza."""

    field_id: str
    label: str
    kind: str
    text: str
    part: str
    paragraph_index: int
    start: int
    end: int
    layer: Layer
    confidence: float
    anchor: Anchor

    @property
    def level(self) -> ConfidenceLevel:
        return confidence_level(self.confidence)

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "label": self.label,
            "kind": self.kind,
            "text": self.text,
            "part": self.part,
            "paragraph_index": self.paragraph_index,
            "start": self.start,
            "end": self.end,
            "layer": self.layer,
            "confidence": round(self.confidence, 4),
            "level": self.level,
            "anchor": self.anchor.to_dict(),
        }


def make_candidate(
    paragraph: ParagraphInfo,
    start: int,
    end: int,
    *,
    kind: str,
    label: str,
    layer: Layer,
    confidence: float,
    field_id: str | None = None,
) -> Candidate:
    """Construye un candidato y su ancla a partir de un rango de párrafo."""
    identifier = field_id or f"{kind}:{paragraph.part}:{paragraph.index}:{start}-{end}"
    return Candidate(
        field_id=identifier,
        label=label.strip() or kind,
        kind=kind,
        text=paragraph.text[start:end],
        part=paragraph.part,
        paragraph_index=paragraph.index,
        start=start,
        end=end,
        layer=layer,
        confidence=max(0.0, min(1.0, confidence)),
        anchor=build_anchor(paragraph, start, end),
    )


def fuse(
    *groups: Iterable[Candidate],
    limits: Limits = DEFAULT_LIMITS,
    limitations: list[str] | None = None,
    deadline: Deadline | None = None,
) -> tuple[Candidate, ...]:
    """Une capas, elimina duplicados y resuelve solapamientos por confianza."""
    flattened: list[Candidate] = []
    seen: set[tuple[str, int, int, int, str]] = set()
    for group in groups:
        for candidate in group:
            if deadline is not None:
                deadline.check()
            key = (
                candidate.part,
                candidate.paragraph_index,
                candidate.start,
                candidate.end,
                candidate.kind,
            )
            if key in seen:
                continue
            seen.add(key)
            flattened.append(candidate)

    ranked = sorted(
        flattened,
        key=lambda item: (
            -item.confidence,
            0 if item.layer == "structural" else 1,
            item.part,
            item.paragraph_index,
            item.start,
            item.end,
        ),
    )

    accepted: list[Candidate] = []
    for candidate in ranked:
        if deadline is not None:
            deadline.check()
        if any(_overlaps(candidate, other) for other in accepted):
            continue
        accepted.append(candidate)

    if len(accepted) > limits.max_fields:
        total = len(accepted)
        accepted.sort(
            key=lambda item: (
                -item.confidence,
                0 if item.layer == "structural" else 1,
                item.part,
                item.paragraph_index,
                item.start,
                item.end,
            )
        )
        del accepted[limits.max_fields :]
        if limitations is not None:
            limitations.append(
                "Se truncaron "
                f"{total - limits.max_fields} campos detectados; se conservan los "
                f"{limits.max_fields} de mayor confianza."
            )

    accepted.sort(key=lambda item: (item.part, item.paragraph_index, item.start, item.end))
    return tuple(accepted)


def confidence_level(confidence: float) -> ConfidenceLevel:
    if confidence >= 0.85:
        return "high"
    if confidence >= 0.6:
        return "medium"
    return "low"


def _overlaps(left: Candidate, right: Candidate) -> bool:
    if left.part != right.part or left.paragraph_index != right.paragraph_index:
        return False
    return left.start < right.end and right.start < left.end


__all__ = [
    "Candidate",
    "ConfidenceLevel",
    "Layer",
    "confidence_level",
    "fuse",
    "make_candidate",
]
