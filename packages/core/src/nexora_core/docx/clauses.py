"""Segmentación de cláusulas (D-20).

La segmentación es heurística y **redefinible**: estilos de título, numeración y
texto en mayúsculas marcan el inicio de una cláusula. La numeración solo se lee;
nunca se reescribe. Cada cláusula declara su base y su confianza, y los límites
pueden sustituirse sin tocar el código.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

from nexora_core.deadline import Deadline
from nexora_core.docx.structure import DocumentStructure, ParagraphInfo
from nexora_core.limits import DEFAULT_LIMITS

_DEFAULT_HEADING_STYLES = (
    "heading",
    "title",
    "subtitle",
    "titulo",
    "título",
    "subtitulo",
    "subtítulo",
    "encabezado",
    "clausula",
    "cláusula",
)
_ALPHA = "abcdefghijklmnopqrstuvwxyz"


@dataclass(frozen=True, slots=True)
class ClauseLimits:
    """Límites redefinibles de la segmentación."""

    heading_styles: tuple[str, ...] = _DEFAULT_HEADING_STYLES
    uppercase_ratio: float = 0.8
    max_heading_chars: int = 200
    max_clause_chars: int = 4_000
    min_clause_chars: int = 20
    max_clauses: int = DEFAULT_LIMITS.max_clauses

    def is_heading_style(self, style: str | None) -> bool:
        if not style:
            return False
        normalized = _fold(style)
        return any(normalized.startswith(_fold(candidate)) for candidate in self.heading_styles)


@dataclass(frozen=True, slots=True)
class Clause:
    """Cláusula detectada, con su rango de párrafos y su confianza."""

    index: int
    title: str
    text: str
    start_paragraph: int
    end_paragraph: int
    basis: str
    confidence: float


@dataclass(frozen=True, slots=True)
class ClauseSet:
    clauses: tuple[Clause, ...]
    limits: ClauseLimits = field(default_factory=ClauseLimits)
    limitations: tuple[str, ...] = ()


def segment_clauses(
    structure: DocumentStructure,
    *,
    limits: ClauseLimits | None = None,
    include_headers: bool = False,
    deadline: Deadline | None = None,
) -> ClauseSet:
    """Divide el cuerpo en cláusulas sin aplicar ningún cambio."""
    active = limits or ClauseLimits()
    paragraphs = list(structure.paragraphs)
    if include_headers:
        paragraphs.extend(structure.headers)
        paragraphs.extend(structure.footers)

    if not paragraphs:
        return ClauseSet(
            clauses=(), limits=active, limitations=("El documento no contiene texto.",)
        )

    headings = []
    for paragraph in paragraphs:
        if deadline is not None:
            deadline.check()
        headings.append(_heading_basis(paragraph, active))
    if not any(basis is not None for basis in headings):
        text = "\n".join(paragraph.text for paragraph in paragraphs)
        clause = Clause(
            index=0,
            title=_title_from(text),
            text=text,
            start_paragraph=0,
            end_paragraph=len(paragraphs),
            basis="fallback",
            confidence=0.3,
        )
        return ClauseSet(
            clauses=(clause,),
            limits=active,
            limitations=(
                "No se encontraron títulos; el documento se trata como una sola cláusula.",
            ),
        )

    clauses: list[Clause] = []
    current: list[ParagraphInfo] = []
    current_basis = "body"
    current_confidence = 0.4

    def flush() -> None:
        nonlocal current, current_basis, current_confidence
        if not current:
            return
        body = "\n".join(paragraph.text for paragraph in current)
        if len(body.strip()) < active.min_clause_chars and clauses:
            # Un fragmento mínimo se une a la cláusula anterior en vez de perderse.
            previous = clauses[-1]
            clauses[-1] = Clause(
                index=previous.index,
                title=previous.title,
                text=f"{previous.text}\n{body}".strip(),
                start_paragraph=previous.start_paragraph,
                end_paragraph=current[-1].index + 1,
                basis=previous.basis,
                confidence=previous.confidence,
            )
            current = []
            return
        clauses.append(
            Clause(
                index=len(clauses),
                title=_title_from(body),
                text=body,
                start_paragraph=current[0].index,
                end_paragraph=current[-1].index + 1,
                basis=current_basis,
                confidence=current_confidence,
            )
        )
        current = []

    for paragraph, basis in zip(paragraphs, headings, strict=True):
        if basis is not None and current:
            flush()
        if basis is not None:
            current_basis = basis
            current_confidence = _basis_confidence(basis)
        current.append(paragraph)

    flush()
    if deadline is not None:
        deadline.check()
    clauses = _split_oversized(clauses, active)

    limitations: list[str] = []
    if len(clauses) > active.max_clauses:
        limitations.append(
            f"Se detectaron más de {active.max_clauses} cláusulas; se conservan las primeras."
        )
        clauses = clauses[: active.max_clauses]

    return ClauseSet(clauses=tuple(clauses), limits=active, limitations=tuple(limitations))


def _split_oversized(clauses: list[Clause], limits: ClauseLimits) -> list[Clause]:
    result: list[Clause] = []
    for clause in clauses:
        if len(clause.text) <= limits.max_clause_chars:
            result.append(
                Clause(
                    index=len(result),
                    title=clause.title,
                    text=clause.text,
                    start_paragraph=clause.start_paragraph,
                    end_paragraph=clause.end_paragraph,
                    basis=clause.basis,
                    confidence=clause.confidence,
                )
            )
            continue
        chunks = _chunk(clause.text, limits.max_clause_chars)
        for position, chunk in enumerate(chunks):
            result.append(
                Clause(
                    index=len(result),
                    title=f"{clause.title} ({position + 1})" if position else clause.title,
                    text=chunk,
                    start_paragraph=clause.start_paragraph,
                    end_paragraph=clause.end_paragraph,
                    basis=f"{clause.basis}+split",
                    confidence=max(0.2, clause.confidence - 0.1 * position),
                )
            )
    return result


def _chunk(text: str, size: int) -> list[str]:
    chunks: list[str] = []
    remaining = text
    while len(remaining) > size:
        cut = remaining.rfind("\n", 0, size)
        if cut <= 0:
            cut = remaining.rfind(" ", 0, size)
        if cut <= 0:
            cut = size
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        chunks.append(remaining)
    return [chunk for chunk in chunks if chunk]


def _heading_basis(paragraph: ParagraphInfo, limits: ClauseLimits) -> str | None:
    text = paragraph.text.strip()
    if not text:
        return None
    if limits.is_heading_style(paragraph.style):
        return "style"
    if (
        paragraph.element.find(f".//{{{_W}}}numPr") is not None
        and len(text) <= limits.max_heading_chars
    ):
        return "numbering"
    if len(text) <= limits.max_heading_chars and _uppercase_ratio(text) >= limits.uppercase_ratio:
        return "uppercase"
    return None


def _uppercase_ratio(text: str) -> float:
    letters = [char for char in text if char.lower() in _ALPHA]
    if not letters:
        return 0.0
    return sum(1 for char in letters if char.isupper()) / len(letters)


def _basis_confidence(basis: str) -> float:
    return {"style": 0.9, "numbering": 0.8, "uppercase": 0.6}.get(basis, 0.4)


def _title_from(text: str) -> str:
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return first[:120]


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def iter_clause_paragraphs(structure: DocumentStructure, clause: Clause) -> Iterable[ParagraphInfo]:
    """Párrafos que pertenecen a una cláusula (por índice global)."""
    for paragraph in structure.paragraphs:
        if clause.start_paragraph <= paragraph.index < clause.end_paragraph:
            yield paragraph


_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

__all__ = [
    "Clause",
    "ClauseLimits",
    "ClauseSet",
    "iter_clause_paragraphs",
    "segment_clauses",
]
