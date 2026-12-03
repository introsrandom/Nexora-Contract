"""Constructores de DOCX para las pruebas.

Generan documentos válidos con python-docx y permiten inyectar XML adversarial
o casos límite (cambios registrados, protección, content controls) sin depender
de archivos binarios opacos.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


def build_docx(
    paragraphs: Sequence[str | Sequence[str] | Mapping[str, Any]] | None = None,
    *,
    header: str | None = None,
    footer: str | None = None,
    table: tuple[int, int] | None = None,
    nested_table: bool = False,
    tracked: bool = False,
    protected: bool = False,
) -> bytes:
    document = Document()
    for item in paragraphs or []:
        _add_paragraph(document, item)

    if table is not None:
        rows, columns = table
        created = document.add_table(rows=rows, cols=columns)
        for row in range(rows):
            for column in range(columns):
                created.cell(row, column).text = f"celda {row}{column}"
        if nested_table:
            inner = created.cell(0, 0).add_table(rows=1, cols=1)
            inner.cell(0, 0).text = "anidada"

    if header is not None:
        document.sections[0].header.paragraphs[0].text = header
    if footer is not None:
        document.sections[0].footer.paragraphs[0].text = footer

    buffer = io.BytesIO()
    document.save(buffer)
    data = buffer.getvalue()
    if tracked:
        data = append_xml_child(
            data,
            "word/document.xml",
            f'<w:ins xmlns:w="{W}" w:id="1" w:author="Test" w:date="2020-01-01T00:00:00Z"/>',
        )
    if protected:
        data = append_xml_child(
            data,
            "word/settings.xml",
            f'<w:documentProtection xmlns:w="{W}" w:edit="readOnly" w:enforcement="1"/>',
        )
    return data


def _add_paragraph(document: Any, item: str | Sequence[str] | Mapping[str, Any]) -> None:
    if isinstance(item, str):
        document.add_paragraph(item)
        return
    if isinstance(item, Mapping):
        text = str(item.get("text", ""))
        paragraph = document.add_paragraph(style=item.get("style"))
        runs = item.get("runs")
        if runs:
            for run_text in runs:
                paragraph.add_run(str(run_text))
        elif text and not item.get("mergefield"):
            paragraph.add_run(text)
        if item.get("numbered"):
            _number(paragraph)
        if item.get("mergefield"):
            _mergefield(paragraph, str(item["mergefield"]), text)
        return
    paragraph = document.add_paragraph()
    for run_text in item:
        paragraph.add_run(str(run_text))


def _number(paragraph: Any) -> None:
    properties = paragraph._p.get_or_add_pPr()
    numbering = OxmlElement("w:numPr")
    level = OxmlElement("w:ilvl")
    level.set(qn("w:val"), "0")
    number_id = OxmlElement("w:numId")
    number_id.set(qn("w:val"), "1")
    numbering.append(level)
    numbering.append(number_id)
    properties.append(numbering)


def _mergefield(paragraph: Any, name: str, result: str) -> None:
    begin = paragraph.add_run()
    begin._r.append(_field_char("begin"))
    instruction = paragraph.add_run()
    instruction_text = OxmlElement("w:instrText")
    instruction_text.set(qn("xml:space"), "preserve")
    instruction_text.text = f" MERGEFIELD {name} "
    instruction._r.append(instruction_text)
    separate = paragraph.add_run()
    separate._r.append(_field_char("separate"))
    paragraph.add_run(result)
    end = paragraph.add_run()
    end._r.append(_field_char("end"))


def _field_char(kind: str) -> Any:
    element = OxmlElement("w:fldChar")
    element.set(qn("w:fldCharType"), kind)
    return element


def add_content_control(data: bytes, text: str, alias: str) -> bytes:
    """Envuelve un párrafo nuevo en un content control con alias."""
    return append_xml_child(
        data,
        "word/document.xml",
        f'<w:sdt xmlns:w="{W}"><w:sdtPr><w:alias w:val="{alias}"/></w:sdtPr>'
        f"<w:sdtContent><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:sdtContent></w:sdt>",
    )


def add_textbox_limitation(data: bytes) -> bytes:
    return append_xml_child(
        data,
        "word/document.xml",
        f'<w:txbxContent xmlns:w="{W}"><w:p><w:r><w:t>Texto en cuadro</w:t></w:r></w:p>'
        "</w:txbxContent>",
    )


def append_xml_child(data: bytes, part: str, xml: str) -> bytes:
    """Añade un elemento al final del cuerpo o de la raíz de una parte XML."""
    entries, order = read_entries(data)

    def transform(payload: bytes) -> bytes:
        root = etree.fromstring(payload)
        element = etree.fromstring(xml.encode("utf-8"))
        body = root.find(f"{{{W}}}body")
        target = body if body is not None else root
        target.append(element)
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    entries[part] = transform(entries[part])
    return zip_bytes(entries, order)


def replace_part(data: bytes, part: str, transform: Callable[[bytes], bytes]) -> bytes:
    entries, order = read_entries(data)
    entries[part] = transform(entries[part])
    return zip_bytes(entries, order)


def read_entries(data: bytes) -> tuple[dict[str, bytes], list[str]]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        order = [info.filename for info in archive.infolist()]
        entries = {name: archive.read(name) for name in order}
    return entries, order


def zip_bytes(entries: Mapping[str, bytes], order: Iterable[str] | None = None) -> bytes:
    names = list(order) if order is not None else list(entries)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=_ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, entries[name])
    return buffer.getvalue()


def minimal_package(extra: Mapping[str, bytes] | None = None) -> bytes:
    """Paquete OPC mínimo con las partes obligatorias."""
    entries: dict[str, bytes] = {
        "[Content_Types].xml": (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'
        ),
        "word/document.xml": (
            f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}">'
            "<w:body><w:p><w:r><w:t>Hola</w:t></w:r></w:p></w:body></w:document>"
        ).encode(),
    }
    if extra:
        entries.update(extra)
    return zip_bytes(entries)
