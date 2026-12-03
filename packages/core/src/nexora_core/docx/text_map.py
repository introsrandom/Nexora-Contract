"""Mapa de caracteres de un pÃ¡rrafo y ediciÃ³n quirÃºrgica.

Cada carÃ¡cter visible apunta a su `w:t` y a su run. Las tabulaciones y los
saltos ocupan una posiciÃ³n no editable para que los Ã­ndices no se desplacen.
Los cuadros de texto, dibujos y objetos quedan fuera: se declaran limitaciÃ³n.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from lxml import etree

from nexora_core.errors import ErrorCode, NexoraError

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_SKIP_SUBTREES = frozenset({"txbxContent", "drawing", "pict", "object", "AlternateContent"})
_NON_TEXT_SLOTS = {
    "tab": "\t",
    "br": "\n",
    "cr": "\n",
    "noBreakHyphen": "\u2011",
    "softHyphen": "\u00ad",
}


@dataclass(frozen=True, slots=True)
class CharSlot:
    """Un carÃ¡cter y su origen dentro del pÃ¡rrafo."""

    char: str
    run: etree._Element | None
    node: etree._Element
    offset: int
    editable: bool


@dataclass(frozen=True, slots=True)
class ParagraphText:
    """Texto de un pÃ¡rrafo con su mapa de caracteres."""

    element: etree._Element
    text: str
    slots: tuple[CharSlot, ...]
    field_codes: tuple[str, ...] = ()

    def slice(self, start: int, end: int) -> str:
        return self.text[start:end]

    def find(self, needle: str, *, start: int = 0) -> tuple[int, int] | None:
        index = self.text.find(needle, start)
        if index < 0:
            return None
        return index, index + len(needle)

    def find_all(self, needle: str) -> list[tuple[int, int]]:
        found: list[tuple[int, int]] = []
        if not needle:
            return found
        cursor = 0
        while (match := self.find(needle, start=cursor)) is not None:
            found.append(match)
            cursor = match[0] + 1
        return found


def read_paragraph(paragraph: etree._Element) -> ParagraphText:
    """Construye el mapa de caracteres de un `w:p`."""
    slots: list[CharSlot] = []
    codes: list[str] = []
    _walk(paragraph, None, slots, codes)
    text = "".join(slot.char for slot in slots)
    return ParagraphText(
        element=paragraph,
        text=text,
        slots=tuple(slots),
        field_codes=tuple(codes),
    )


def paragraph_style(paragraph: etree._Element) -> str | None:
    """Identificador del estilo de pÃ¡rrafo, si lo declara."""
    style = paragraph.find(f"{{{W}}}pPr/{{{W}}}pStyle")
    if style is None:
        return None
    value = style.get(f"{{{W}}}val")
    return str(value) if value is not None else None


def replace_range(
    paragraph: ParagraphText,
    start: int,
    end: int,
    replacement: str,
    *,
    max_length: int | None = None,
) -> None:
    """Sustituye `[start, end)` preservando el formato del primer run afectado."""
    if not 0 <= start < end <= len(paragraph.text):
        raise _edit_error("El rango que se quiere sustituir no es vÃ¡lido.")
    if max_length is not None and len(replacement) > max_length:
        raise _edit_error("El valor sustituido supera la longitud permitida.")

    affected = paragraph.slots[start:end]
    if any(not slot.editable for slot in affected):
        raise _edit_error("El rango incluye tabulaciones o saltos y no se puede editar.")

    nodes: list[etree._Element] = []
    for slot in affected:
        if slot.node not in nodes:
            nodes.append(slot.node)
    first_slot = affected[0]
    last_slot = affected[-1]

    for node in nodes:
        text = node.text or ""
        begin = first_slot.offset if node is first_slot.node else 0
        finish = last_slot.offset + 1 if node is last_slot.node else len(text)
        prefix = text[:begin]
        suffix = text[finish:]
        new_text = prefix + replacement + suffix if node is first_slot.node else prefix + suffix
        _set_node_text(node, new_text)

    for slot in affected:
        _prune_empty_run(slot.run)


def apply_changes(
    paragraph: ParagraphText,
    changes: Iterable[tuple[int, int, str]],
    *,
    max_length: int | None = None,
) -> list[tuple[str, str]]:
    """Aplica cambios en orden descendente y devuelve `(antes, despuÃ©s)`."""
    applied: list[tuple[str, str]] = []
    ordered = sorted(changes, key=lambda change: change[0], reverse=True)
    for start, end, replacement in ordered:
        before = paragraph.text[start:end]
        replace_range(paragraph, start, end, replacement, max_length=max_length)
        applied.append((before, replacement))
    return list(reversed(applied))


def _walk(
    element: etree._Element,
    run: etree._Element | None,
    slots: list[CharSlot],
    codes: list[str],
) -> None:
    for child in element:
        if not isinstance(child.tag, str):
            continue
        tag = etree.QName(child).localname

        if tag in _SKIP_SUBTREES:
            continue
        if tag in {"pPr", "rPr", "sdtPr", "sdtEndPr", "bookmarkStart", "bookmarkEnd"}:
            continue

        if tag == "r":
            _walk(child, child, slots, codes)
            continue

        if tag == "t":
            text = child.text or ""
            for offset, char in enumerate(text):
                slots.append(CharSlot(char, run, child, offset, True))
            continue

        if tag == "instrText":
            codes.append(child.text or "")
            continue

        if tag == "fldSimple":
            instruction = child.get(f"{{{W}}}instr")
            if instruction:
                codes.append(instruction)
            _walk(child, run, slots, codes)
            continue

        if tag in _NON_TEXT_SLOTS:
            slots.append(CharSlot(_NON_TEXT_SLOTS[tag], run, child, 0, False))
            continue

        if tag == "sdt":
            content = child.find(f"{{{W}}}sdtContent")
            if content is not None:
                _walk(content, run, slots, codes)
            continue

        _walk(child, run, slots, codes)


def _set_node_text(node: etree._Element, text: str) -> None:
    node.text = text
    if text != text.strip():
        node.set(XML_SPACE, "preserve")


def _prune_empty_run(run: etree._Element | None) -> None:
    if run is None:
        return
    parent = run.getparent()
    if parent is None:
        return
    for child in run:
        if not isinstance(child.tag, str):
            continue
        tag = etree.QName(child).localname
        if tag in {"rPr", "lastRenderedPageBreak"}:
            continue
        if tag == "t":
            if child.text:
                return
            continue
        # Cualquier otro hijo (tab, br, dibujo, campo…) impide borrar el run.
        return
    parent.remove(run)


def normalize_text(text: str) -> str:
    """Colapsa espacios para comparar citas de forma tolerante."""
    return " ".join(text.split())


def rebuilt_text(paragraphs: Sequence[ParagraphText]) -> str:
    return "\n".join(paragraph.text for paragraph in paragraphs)


def _edit_error(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.VALIDATION_ERROR,
        title="No se puede aplicar el cambio",
        detail=detail,
    )


__all__ = [
    "CharSlot",
    "ParagraphText",
    "apply_changes",
    "normalize_text",
    "paragraph_style",
    "read_paragraph",
    "rebuilt_text",
    "replace_range",
]
