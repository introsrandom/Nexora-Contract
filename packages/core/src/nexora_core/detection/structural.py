"""Detección estructural: placeholders, content controls, campos y huecos.

Solo lee el documento. No rellena ni modifica nada: devuelve candidatos con su
ancla para que la capa superior decida.
"""

from __future__ import annotations

import re

from lxml import etree

from nexora_core.deadline import Deadline
from nexora_core.detection.fusion import Candidate, make_candidate
from nexora_core.docx.structure import DocumentStructure, ParagraphInfo
from nexora_core.docx.text_map import W, read_paragraph

_PLACEHOLDER_PATTERNS: tuple[tuple[str, re.Pattern[str], float], ...] = (
    ("placeholder", re.compile(r"\{\{\s*([^{}\n]{1,80}?)\s*\}\}"), 0.9),
    ("placeholder", re.compile(r"\[\[\s*([^\[\]\n]{1,80}?)\s*\]\]"), 0.85),
)
_BLANK_PATTERN = re.compile(r"(?:_{3,}|\.{4,}|…{2,})")
_MERGEFIELD_PATTERN = re.compile(r'MERGEFIELD\s+"?([^"\\\n]{1,80}?)"?\s*(?:\\|$)', re.IGNORECASE)
_SDT_ALIAS = f"{{{W}}}sdtPr/{{{W}}}alias"
_SDT_TAG = f"{{{W}}}sdtPr/{{{W}}}tag"


def detect_structural(
    structure: DocumentStructure,
    *,
    deadline: Deadline | None = None,
) -> tuple[Candidate, ...]:
    """Detecta campos por su forma, no por su contenido semántico."""
    found: list[Candidate] = []
    for paragraph in structure.all_paragraphs:
        if deadline is not None:
            deadline.check()
        found.extend(_placeholders(paragraph))
        found.extend(_blanks(paragraph))
        found.extend(_content_control(paragraph))
        found.extend(_mergefields(paragraph))
    return tuple(found)


def _placeholders(paragraph: ParagraphInfo) -> list[Candidate]:
    candidates: list[Candidate] = []
    for kind, pattern, confidence in _PLACEHOLDER_PATTERNS:
        for match in pattern.finditer(paragraph.text):
            label = match.group(1).strip() or "Campo"
            candidates.append(
                make_candidate(
                    paragraph,
                    match.start(),
                    match.end(),
                    kind=kind,
                    label=label,
                    layer="structural",
                    confidence=confidence,
                )
            )
    return candidates


def _blanks(paragraph: ParagraphInfo) -> list[Candidate]:
    return [
        make_candidate(
            paragraph,
            match.start(),
            match.end(),
            kind="blank",
            label="Hueco",
            layer="structural",
            confidence=0.55,
        )
        for match in _BLANK_PATTERN.finditer(paragraph.text)
    ]


def _content_control(paragraph: ParagraphInfo) -> list[Candidate]:
    label = _enclosing_sdt_label(paragraph.element)
    text = paragraph.text.strip()
    if label is None or not text:
        return []
    start = paragraph.text.index(text)
    return [
        make_candidate(
            paragraph,
            start,
            start + len(text),
            kind="content_control",
            label=label,
            layer="structural",
            confidence=0.8,
        )
    ]


def _mergefields(paragraph: ParagraphInfo) -> list[Candidate]:
    codes = read_paragraph(paragraph.element).field_codes
    text = paragraph.text.strip()
    if not text:
        return []
    start = paragraph.text.index(text)
    candidates: list[Candidate] = []
    for code in codes:
        match = _MERGEFIELD_PATTERN.search(code)
        if match is None:
            continue
        candidates.append(
            make_candidate(
                paragraph,
                start,
                start + len(text),
                kind="mergefield",
                label=match.group(1).strip() or "MERGEFIELD",
                layer="structural",
                confidence=0.7,
            )
        )
    return candidates


def _enclosing_sdt_label(element: etree._Element) -> str | None:
    node = element.getparent()
    while node is not None:
        if isinstance(node.tag, str) and etree.QName(node).localname == "sdt":
            alias = node.find(_SDT_ALIAS)
            if alias is not None and alias.get(f"{{{W}}}val"):
                return alias.get(f"{{{W}}}val", "").strip() or None
            tag = node.find(_SDT_TAG)
            if tag is not None and tag.get(f"{{{W}}}val"):
                return tag.get(f"{{{W}}}val", "").strip() or None
            return "Control de contenido"
        node = node.getparent()
    return None


__all__ = ["detect_structural"]
