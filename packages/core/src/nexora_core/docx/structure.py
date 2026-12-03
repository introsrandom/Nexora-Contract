"""Estructura del documento: párrafos, tablas, secciones y cabeceras.

El recorrido es explícito: se entra en celdas y content controls, y se excluyen
los cuadros de texto, que no se editan y se declaran como limitación.

`read_structure` construye sus propios árboles XML. El motor de generación usa
`read_structure_from_trees` para analizar y modificar **los mismos** árboles que
después serializa; así los cambios no se pierden en una copia.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from lxml import etree

from nexora_core.deadline import Deadline
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.text_map import W, paragraph_style, read_paragraph

_SKIP_SUBTREES = frozenset({"txbxContent", "drawing", "pict", "object"})
_HEADER_FOOTER_PARTS = ("word/header", "word/footer")
_DOCUMENT_PART = "word/document.xml"


@dataclass(frozen=True, slots=True)
class ParagraphInfo:
    """Párrafo localizado dentro de una parte del paquete."""

    index: int
    part: str
    xpath: str
    text: str
    style: str | None
    location: str
    element: etree._Element


@dataclass(frozen=True, slots=True)
class TableInfo:
    xpath: str
    rows: int
    columns: int


@dataclass(frozen=True, slots=True)
class SectionInfo:
    index: int
    margins: Mapping[str, int]


@dataclass(frozen=True, slots=True)
class DocumentStructure:
    paragraphs: tuple[ParagraphInfo, ...]
    tables: tuple[TableInfo, ...]
    sections: tuple[SectionInfo, ...]
    headers: tuple[ParagraphInfo, ...]
    footers: tuple[ParagraphInfo, ...]
    has_numbering: bool
    limitations: tuple[str, ...]

    def by_xpath(self, part: str, xpath: str) -> ParagraphInfo | None:
        for paragraph in self.all_paragraphs:
            if paragraph.part == part and paragraph.xpath == xpath:
                return paragraph
        return None

    @property
    def all_paragraphs(self) -> tuple[ParagraphInfo, ...]:
        return self.paragraphs + self.headers + self.footers


def read_structure(
    package: DocxPackage,
    *,
    deadline: Deadline | None = None,
) -> DocumentStructure:
    """Recorre el paquete y devuelve su estructura editable."""
    names = [
        name
        for name in package.names
        if name == _DOCUMENT_PART
        or (name.lower().startswith(_HEADER_FOOTER_PARTS) and name.lower().endswith(".xml"))
    ]
    trees = {name: package.tree(name) for name in names}
    return read_structure_from_trees(trees, names=names, deadline=deadline)


def read_structure_from_trees(
    trees: Mapping[str, etree._Element],
    *,
    names: Sequence[str] | None = None,
    deadline: Deadline | None = None,
) -> DocumentStructure:
    """Construye la estructura a partir de árboles ya parseados.

    El motor pasa los mismos árboles que luego serializa. Las claves deben ser
    nombres de parte del paquete (`word/document.xml`, `word/header1.xml`, …).
    """
    ordered = list(names) if names is not None else list(trees)
    if _DOCUMENT_PART not in trees:
        raise ValueError("Faltan los árboles de word/document.xml")

    paragraphs: list[ParagraphInfo] = []
    tables: list[TableInfo] = []
    limitations: set[str] = set()

    body = trees[_DOCUMENT_PART].find(f"{{{W}}}body")
    if body is None:
        raise ValueError("El documento no contiene w:body")

    _collect(
        body,
        part=_DOCUMENT_PART,
        location="body",
        paragraphs=paragraphs,
        tables=tables,
        limitations=limitations,
        deadline=deadline,
    )

    headers: list[ParagraphInfo] = []
    footers: list[ParagraphInfo] = []
    for name in ordered:
        lowered = name.lower()
        if name == _DOCUMENT_PART or not lowered.startswith(_HEADER_FOOTER_PARTS):
            continue
        if not lowered.endswith(".xml"):
            continue
        root = trees[name]
        target = headers if "/header" in lowered else footers
        _collect(
            root,
            part=name,
            location="header" if target is headers else "footer",
            paragraphs=target,
            tables=tables,
            limitations=limitations,
            deadline=deadline,
        )

    sections = _sections(body)
    has_numbering = any(
        paragraph.element.find(f".//{{{W}}}numPr") is not None for paragraph in paragraphs
    )

    return DocumentStructure(
        paragraphs=tuple(paragraphs),
        tables=tuple(tables),
        sections=tuple(sections),
        headers=tuple(headers),
        footers=tuple(footers),
        has_numbering=has_numbering,
        limitations=tuple(sorted(limitations)),
    )


def element_xpath(element: etree._Element) -> str:
    """Ruta estable por nombre local e índice entre hermanos del mismo tipo."""
    parts: list[str] = []
    current: etree._Element | None = element
    while current is not None:
        tag = etree.QName(current).localname
        parent = current.getparent()
        if parent is None:
            parts.append(tag)
            break
        same_tag = [
            child
            for child in parent
            if isinstance(child.tag, str) and etree.QName(child).localname == tag
        ]
        position = same_tag.index(current) + 1
        parts.append(f"{tag}[{position}]")
        current = parent
    return "/" + "/".join(reversed(parts))


def find_by_xpath(root: etree._Element, xpath: str) -> etree._Element | None:
    """Resuelve el XPath propio (nombres locales, sin namespaces).

    El primer segmento puede ser el nombre del elemento raíz; en ese caso se
    omite, porque `element_xpath` incluye la raíz y el llamador ya la tiene.
    """
    segments = [segment for segment in xpath.strip("/").split("/") if segment]
    current = root
    if segments and segments[0] == etree.QName(root).localname:
        segments = segments[1:]
    for segment in segments:
        name, _, index_text = segment.partition("[")
        position = int(index_text.rstrip("]")) if index_text else 1
        matches = [
            child
            for child in current
            if isinstance(child.tag, str) and etree.QName(child).localname == name
        ]
        if len(matches) < position:
            return None
        current = matches[position - 1]
    return current


def _collect(
    container: etree._Element,
    *,
    part: str,
    location: str,
    paragraphs: list[ParagraphInfo],
    tables: list[TableInfo],
    limitations: set[str],
    deadline: Deadline | None = None,
) -> None:
    for child in container:
        if deadline is not None:
            deadline.check()
        if not isinstance(child.tag, str):
            continue
        tag = etree.QName(child).localname
        if tag in _SKIP_SUBTREES:
            limitations.add(
                "El documento contiene objetos no editables (cuadros de texto o dibujos)."
            )
            continue
        if tag == "p":
            paragraphs.append(
                ParagraphInfo(
                    index=len(paragraphs),
                    part=part,
                    xpath=element_xpath(child),
                    text=read_paragraph(child).text,
                    style=paragraph_style(child),
                    location=location,
                    element=child,
                )
            )
            continue
        if tag == "tbl":
            tables.append(_table_info(child))
            for row in child.findall(f"{{{W}}}tr"):
                for cell in row.findall(f"{{{W}}}tc"):
                    _collect(
                        cell,
                        part=part,
                        location="table",
                        paragraphs=paragraphs,
                        tables=tables,
                        limitations=limitations,
                        deadline=deadline,
                    )
            continue
        if tag == "sdt":
            content = child.find(f"{{{W}}}sdtContent")
            if content is not None:
                _collect(
                    content,
                    part=part,
                    location=location,
                    paragraphs=paragraphs,
                    tables=tables,
                    limitations=limitations,
                    deadline=deadline,
                )
            continue
        _collect(
            child,
            part=part,
            location=location,
            paragraphs=paragraphs,
            tables=tables,
            limitations=limitations,
            deadline=deadline,
        )


def _table_info(table: etree._Element) -> TableInfo:
    rows = table.findall(f"{{{W}}}tr")
    columns = max((len(row.findall(f"{{{W}}}tc")) for row in rows), default=0)
    return TableInfo(xpath=element_xpath(table), rows=len(rows), columns=columns)


def _sections(body: etree._Element) -> list[SectionInfo]:
    sections: list[SectionInfo] = []
    for index, sect_pr in enumerate(body.iter(f"{{{W}}}sectPr")):
        margins: dict[str, int] = {}
        pg_mar = sect_pr.find(f"{{{W}}}pgMar")
        if pg_mar is not None:
            for side in ("top", "right", "bottom", "left"):
                raw = pg_mar.get(f"{{{W}}}{side}")
                if raw is not None and raw.strip().lstrip("-").isdigit():
                    margins[side] = int(raw)
        sections.append(SectionInfo(index=index, margins=MappingProxyType(margins)))
    return sections


__all__ = [
    "DocumentStructure",
    "ParagraphInfo",
    "SectionInfo",
    "TableInfo",
    "element_xpath",
    "find_by_xpath",
    "read_structure",
    "read_structure_from_trees",
]
