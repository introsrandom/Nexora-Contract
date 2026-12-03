"""Ancla híbrida y resolución en cascada (D-10).

Un ancla combina cuatro señales: el rango de caracteres, la ruta XPath, la cita
literal y el hash del párrafo. La resolución prueba de la más estricta a la más
laxa y **nunca aplica un cambio ambiguo**: devuelve el estado para que la capa
superior pida confirmación.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Literal

from nexora_core.docx.structure import DocumentStructure, ParagraphInfo
from nexora_core.docx.text_map import normalize_text
from nexora_core.errors import ErrorCode, NexoraError

ResolutionStatus = Literal["exact", "relocated", "ambiguous", "missing", "invalid"]

_CONTEXT_CHARS = 40


@dataclass(frozen=True, slots=True)
class Anchor:
    """Referencia duradera a un fragmento de un párrafo."""

    part: str
    xpath: str
    char_span: tuple[int, int]
    quote: str
    paragraph_hash: str
    prefix: str = ""
    suffix: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "part": self.part,
            "xpath": self.xpath,
            "char_span": list(self.char_span),
            "quote": self.quote,
            "paragraph_hash": self.paragraph_hash,
            "prefix": self.prefix,
            "suffix": self.suffix,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Anchor:
        span = data.get("char_span")
        if not isinstance(span, list | tuple) or len(span) != 2:
            raise _invalid_anchor("El ancla no contiene un rango de caracteres válido.")
        try:
            start, end = int(span[0]), int(span[1])
        except (TypeError, ValueError) as exc:
            raise _invalid_anchor("El ancla contiene un rango no numérico.") from exc
        return cls(
            part=str(data.get("part", "")),
            xpath=str(data.get("xpath", "")),
            char_span=(start, end),
            quote=str(data.get("quote", "")),
            paragraph_hash=str(data.get("paragraph_hash", "")),
            prefix=str(data.get("prefix", "")),
            suffix=str(data.get("suffix", "")),
        )


@dataclass(frozen=True, slots=True)
class AnchorResolution:
    """Resultado de resolver un ancla contra una estructura."""

    status: ResolutionStatus
    anchor: Anchor
    paragraph: ParagraphInfo | None = None
    span: tuple[int, int] | None = None
    candidates: tuple[ParagraphInfo, ...] = ()
    detail: str = ""

    @property
    def usable(self) -> bool:
        """Solo `exact` y `relocated` se pueden aplicar sin preguntar."""
        return self.status in {"exact", "relocated"} and self.paragraph is not None

    def require_usable(self) -> tuple[ParagraphInfo, tuple[int, int]]:
        """Devuelve el párrafo y el rango, o lanza un error de dominio."""
        if self.status == "ambiguous":
            raise NexoraError(
                code=ErrorCode.ANCHOR_AMBIGUOUS,
                title="El ancla es ambigua",
                detail="La cita aparece en varios lugares; confirma cuál quieres cambiar.",
            )
        if not self.usable or self.paragraph is None or self.span is None:
            raise NexoraError(
                code=ErrorCode.ANCHOR_INVALID,
                title="El ancla ya no es válida",
                detail="El texto cambió y no se puede localizar con seguridad.",
            )
        return self.paragraph, self.span


def paragraph_hash(text: str) -> str:
    """Hash del texto normalizado: sobrevive a cambios de espacios."""
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def build_anchor(paragraph: ParagraphInfo, start: int, end: int) -> Anchor:
    """Construye un ancla para `[start, end)` de un párrafo."""
    if not 0 <= start < end <= len(paragraph.text):
        raise _invalid_anchor("El rango no pertenece al párrafo.")
    quote = paragraph.text[start:end]
    return Anchor(
        part=paragraph.part,
        xpath=paragraph.xpath,
        char_span=(start, end),
        quote=quote,
        paragraph_hash=paragraph_hash(paragraph.text),
        prefix=paragraph.text[max(0, start - _CONTEXT_CHARS) : start],
        suffix=paragraph.text[end : end + _CONTEXT_CHARS],
    )


def resolve_anchor(anchor: Anchor, structure: DocumentStructure) -> AnchorResolution:
    """Resuelve el ancla en cascada y declara el resultado."""
    if not anchor.part or not anchor.quote:
        return AnchorResolution(
            status="invalid",
            anchor=anchor,
            detail="El ancla no identifica una parte ni una cita.",
        )
    start, end = anchor.char_span
    if start < 0 or end <= start:
        return AnchorResolution(
            status="invalid",
            anchor=anchor,
            detail="El rango del ancla no es válido.",
        )

    same = structure.by_xpath(anchor.part, anchor.xpath)
    if same is not None:
        if _span_matches(same.text, start, end, anchor.quote):
            return AnchorResolution(
                status="exact",
                anchor=anchor,
                paragraph=same,
                span=(start, end),
                candidates=(same,),
                detail="Rango, cita y párrafo coinciden.",
            )
        matches = _occurrences(same.text, anchor.quote)
        if len(matches) == 1:
            return AnchorResolution(
                status="relocated",
                anchor=anchor,
                paragraph=same,
                span=matches[0],
                candidates=(same,),
                detail="La cita se movió dentro del mismo párrafo.",
            )
        if len(matches) > 1:
            return AnchorResolution(
                status="ambiguous",
                anchor=anchor,
                paragraph=same,
                candidates=(same,),
                detail="La cita aparece varias veces en el mismo párrafo.",
            )

    same_part = [
        paragraph for paragraph in structure.all_paragraphs if paragraph.part == anchor.part
    ]

    # El hash identifica el párrafo aunque la cita aparezca en otros: resuelve
    # ambigüedades que la búsqueda textual por sí sola no podría desempatar.
    hashed = [
        paragraph
        for paragraph in same_part
        if anchor.paragraph_hash and paragraph_hash(paragraph.text) == anchor.paragraph_hash
    ]
    if len(hashed) == 1:
        matches = _occurrences(hashed[0].text, anchor.quote)
        if len(matches) == 1:
            return AnchorResolution(
                status="relocated",
                anchor=anchor,
                paragraph=hashed[0],
                span=matches[0],
                candidates=(hashed[0],),
                detail="Se recuperó el párrafo por su hash.",
            )
        if len(matches) > 1:
            return AnchorResolution(
                status="ambiguous",
                anchor=anchor,
                paragraph=hashed[0],
                candidates=(hashed[0],),
                detail="El párrafo se recuperó por hash, pero la cita es ambigua.",
            )
    if len(hashed) > 1:
        return AnchorResolution(
            status="ambiguous",
            anchor=anchor,
            candidates=tuple(hashed),
            detail="Varios párrafos comparten el mismo hash.",
        )

    located: list[tuple[ParagraphInfo, tuple[int, int]]] = []
    for paragraph in same_part:
        located.extend((paragraph, span) for span in _occurrences(paragraph.text, anchor.quote))
    if len(located) == 1:
        paragraph, span = located[0]
        return AnchorResolution(
            status="relocated",
            anchor=anchor,
            paragraph=paragraph,
            span=span,
            candidates=(paragraph,),
            detail="La cita se localizó en otro párrafo de la misma parte.",
        )
    if len(located) > 1:
        return AnchorResolution(
            status="ambiguous",
            anchor=anchor,
            candidates=tuple(dict.fromkeys(paragraph for paragraph, _ in located)),
            detail="La cita aparece en varios párrafos.",
        )

    return AnchorResolution(
        status="missing",
        anchor=anchor,
        detail="La cita ya no existe en el documento.",
    )


def _span_matches(text: str, start: int, end: int, quote: str) -> bool:
    if end > len(text):
        return False
    fragment = text[start:end]
    return fragment == quote or normalize_text(fragment) == normalize_text(quote)


def _occurrences(text: str, quote: str) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    if not quote:
        return found
    cursor = 0
    while (index := text.find(quote, cursor)) >= 0:
        found.append((index, index + len(quote)))
        cursor = index + 1
    if not found:
        normalized_quote = normalize_text(quote)
        if normalized_quote and normalized_quote != quote:
            cursor = 0
            while (index := text.find(normalized_quote, cursor)) >= 0:
                found.append((index, index + len(normalized_quote)))
                cursor = index + 1
    return found


def _invalid_anchor(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.ANCHOR_INVALID,
        title="Ancla no válida",
        detail=detail,
    )


__all__ = [
    "Anchor",
    "AnchorResolution",
    "ResolutionStatus",
    "build_anchor",
    "paragraph_hash",
    "resolve_anchor",
]
