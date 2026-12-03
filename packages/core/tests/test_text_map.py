from __future__ import annotations

import io

import pytest
from _docx_builders import add_content_control, build_docx
from docx import Document
from lxml import etree

from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.docx.text_map import (
    W,
    apply_changes,
    normalize_text,
    paragraph_style,
    read_paragraph,
    rebuilt_text,
    replace_range,
)
from nexora_core.errors import ErrorCode, NexoraError


def _paragraph(data: bytes, index: int = 0):
    structure = read_structure(DocxPackage.from_bytes(data))
    return structure.paragraphs[index].element


def test_maps_split_runs_to_characters() -> None:
    data = build_docx([["Hola ", "mun", "do"]])
    mapped = read_paragraph(_paragraph(data))
    assert mapped.text == "Hola mundo"
    assert mapped.slots[0].char == "H"
    assert mapped.slots[0].offset == 0
    assert mapped.slots[5].char == "m"
    assert mapped.slots[5].offset == 0
    assert mapped.find("mundo") == (5, 10)
    assert mapped.find_all("o") == [(1, 2), (9, 10)]
    assert mapped.slice(0, 4) == "Hola"


def test_maps_tabs_and_line_breaks_as_non_editable() -> None:
    document = Document()
    paragraph = document.add_paragraph("A")
    run = paragraph.add_run()
    run.add_tab()
    run.add_text("B")
    run.add_break()
    run.add_text("C")
    buffer = io.BytesIO()
    document.save(buffer)

    mapped = read_paragraph(_paragraph(buffer.getvalue()))
    assert mapped.text == "A\tB\nC"
    assert mapped.slots[1].editable is False
    assert mapped.slots[3].editable is False


def test_reads_paragraph_inside_content_control() -> None:
    data = add_content_control(build_docx(["Antes"]), "ACME S.L.", "Cliente")
    structure = read_structure(DocxPackage.from_bytes(data))
    texts = [paragraph.text for paragraph in structure.paragraphs]
    assert "ACME S.L." in texts


def test_collects_field_codes() -> None:
    data = build_docx([{"text": "ACME", "mergefield": "Cliente"}])
    mapped = read_paragraph(_paragraph(data))
    assert any("MERGEFIELD Cliente" in code for code in mapped.field_codes)


def test_paragraph_style_is_read() -> None:
    data = build_docx([{"text": "Título", "style": "Heading 1"}])
    assert paragraph_style(_paragraph(data)) is not None


def test_replace_range_across_runs_keeps_first_run_format() -> None:
    data = build_docx([["Hola ", "mun", "do"]])
    element = _paragraph(data)
    first_run = element.find(f"{{{W}}}r")
    assert first_run is not None
    properties = etree.SubElement(first_run, f"{{{W}}}rPr")
    etree.SubElement(properties, f"{{{W}}}b")

    mapped = read_paragraph(element)
    replace_range(mapped, 0, 10, "Adiós")

    assert read_paragraph(element).text == "Adiós"
    assert element.find(f"{{{W}}}r/{{{W}}}rPr/{{{W}}}b") is not None


def test_replace_range_preserves_suffix_and_sets_space() -> None:
    data = build_docx(["Hola mundo"])
    element = _paragraph(data)
    mapped = read_paragraph(element)
    replace_range(mapped, 0, 4, " con espacio ")
    assert read_paragraph(element).text == " con espacio  mundo"
    text_node = element.find(f".//{{{W}}}t")
    assert text_node is not None
    assert text_node.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve"


def test_replace_range_rejects_invalid_input() -> None:
    data = build_docx(["Hola"])
    mapped = read_paragraph(_paragraph(data))
    with pytest.raises(NexoraError) as caught:
        replace_range(mapped, 2, 2, "x")
    assert caught.value.code is ErrorCode.VALIDATION_ERROR

    with pytest.raises(NexoraError):
        replace_range(mapped, 0, 4, "demasiado largo", max_length=3)

    with pytest.raises(NexoraError):
        replace_range(mapped, 0, 10, "x")


def test_replace_range_rejects_tabs() -> None:
    document = Document()
    paragraph = document.add_paragraph("A")
    paragraph.add_run().add_tab()
    paragraph.add_run("B")
    buffer = io.BytesIO()
    document.save(buffer)
    mapped = read_paragraph(_paragraph(buffer.getvalue()))
    with pytest.raises(NexoraError) as caught:
        replace_range(mapped, 0, 3, "x")
    assert caught.value.code is ErrorCode.VALIDATION_ERROR


def test_apply_changes_processes_descending() -> None:
    data = build_docx(["El importe es 100 euros."])
    element = _paragraph(data)
    mapped = read_paragraph(element)
    start = mapped.text.index("100")
    applied = apply_changes(
        mapped,
        [(start, start + 3, "250"), (0, 2, "Un")],
    )
    assert read_paragraph(element).text == "Un importe es 250 euros."
    assert applied == [("El", "Un"), ("100", "250")]


def test_replacing_whole_run_prunes_it() -> None:
    data = build_docx(["Hola"])
    element = _paragraph(data)
    replace_range(read_paragraph(element), 0, 4, "")
    assert read_paragraph(element).text == ""
    assert element.find(f"{{{W}}}r") is None


def test_normalize_and_rebuild() -> None:
    data = build_docx(["  Hola   mundo  ", "Segundo"])
    structure = read_structure(DocxPackage.from_bytes(data))
    mapped = [read_paragraph(paragraph.element) for paragraph in structure.paragraphs]
    assert normalize_text("  Hola \n mundo ") == "Hola mundo"
    assert rebuilt_text(mapped) == "  Hola   mundo  \nSegundo"
