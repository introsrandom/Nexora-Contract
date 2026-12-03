from __future__ import annotations

import pytest
from _docx_builders import add_textbox_limitation, build_docx, minimal_package, zip_bytes

from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import (
    element_xpath,
    find_by_xpath,
    read_structure,
    read_structure_from_trees,
)
from nexora_core.errors import NexoraError


def test_reads_paragraphs_tables_sections_and_headers() -> None:
    data = build_docx(
        ["Primero", {"text": "Numerado", "numbered": True}],
        header="Cabecera",
        footer="Pie",
        table=(2, 2),
        nested_table=True,
    )
    structure = read_structure(DocxPackage.from_bytes(data))

    assert [paragraph.text for paragraph in structure.paragraphs[:2]] == ["Primero", "Numerado"]
    assert structure.has_numbering
    assert len(structure.sections) == 1
    assert structure.sections[0].margins
    assert [paragraph.text for paragraph in structure.headers] == ["Cabecera"]
    assert [paragraph.text for paragraph in structure.footers] == ["Pie"]
    assert len(structure.tables) == 2
    assert structure.tables[0].rows == 2
    assert structure.tables[0].columns == 2
    assert any(paragraph.text == "anidada" for paragraph in structure.paragraphs)


def test_element_xpath_roundtrip() -> None:
    data = build_docx(["Primero", "Segundo"])
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    root = package.document_tree()

    for paragraph in structure.paragraphs:
        resolved = find_by_xpath(root, paragraph.xpath)
        assert resolved is not None
        assert element_xpath(resolved) == paragraph.xpath


def test_by_xpath_finds_only_matching_part() -> None:
    data = build_docx(["Cuerpo"], header="Cabecera")
    structure = read_structure(DocxPackage.from_bytes(data))
    body = structure.paragraphs[0]
    header = structure.headers[0]

    assert structure.by_xpath(body.part, body.xpath) is body
    assert structure.by_xpath(header.part, header.xpath) is header
    assert structure.by_xpath("word/other.xml", body.xpath) is None
    assert body in structure.all_paragraphs
    assert header in structure.all_paragraphs


def test_declares_text_boxes_as_limitation() -> None:
    data = add_textbox_limitation(build_docx(["Hola"]))
    structure = read_structure(DocxPackage.from_bytes(data))
    assert structure.limitations
    assert "no editables" in structure.limitations[0]


def test_read_structure_from_trees_uses_provided_trees() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    tree = package.document_tree()
    structure = read_structure_from_trees({"word/document.xml": tree})
    assert structure.paragraphs[0].text == "Hola"
    assert structure.paragraphs[0].element is tree.find(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}body/"
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"
    )


def test_missing_body_raises() -> None:
    document = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
    )
    package = DocxPackage.from_bytes(
        zip_bytes(
            {
                "[Content_Types].xml": b"<Types/>",
                "word/document.xml": document,
            }
        )
    )
    with pytest.raises(ValueError, match="w:body"):
        read_structure(package)


def test_minimal_package_has_no_tables_or_headers() -> None:
    structure = read_structure(DocxPackage.from_bytes(minimal_package()))
    assert structure.tables == ()
    assert structure.headers == ()
    assert structure.footers == ()
    assert structure.has_numbering is False
    assert not isinstance(structure.limitations, list)


def test_invalid_xml_raises_domain_error() -> None:
    package = DocxPackage.from_bytes(minimal_package())
    package.replace("word/document.xml", b"<broken>")
    with pytest.raises(NexoraError):
        read_structure(package)
