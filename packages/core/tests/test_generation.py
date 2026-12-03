from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from _docx_builders import add_textbox_limitation, build_docx
from lxml import etree

from nexora_core.docx.anchor import Anchor, build_anchor, paragraph_hash
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.generation.diff import diff_payload, render_diff
from nexora_core.generation.engine import Substitution, generate
from nexora_core.generation.metadata import (
    docprops_digest,
    docprops_snapshot,
    verify_docprops_preserved,
)
from nexora_core.limits import Limits


def test_generates_a_new_document_without_touching_the_original(tmp_path: Path) -> None:
    data = build_docx(["El plazo es de 30 días."])
    source = tmp_path / "original.docx"
    source.write_bytes(data)
    original_hash = hashlib.sha256(data).hexdigest()

    package = DocxPackage.open(source)
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    substitution = Substitution("plazo", build_anchor(paragraph, start, start + 7), "60 días")

    output = tmp_path / "salida.docx"
    result = generate(package, [substitution], output)

    assert output.exists()
    assert result.output == output
    assert result.sha256 == hashlib.sha256(output.read_bytes()).hexdigest()
    assert result.applied[0].before == "30 días"
    assert result.applied[0].after == "60 días"
    assert result.docprops_preserved
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash
    assert read_structure(DocxPackage.open(output)).paragraphs[0].text == (
        "El plazo es de 60 días."
    )


def test_generates_inside_headers(tmp_path: Path) -> None:
    data = build_docx(["Cuerpo"], header="Plazo de 30 días")
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    paragraph = structure.headers[0]
    start = paragraph.text.index("30 días")
    substitution = Substitution("plazo", build_anchor(paragraph, start, start + 7), "60 días")

    output = tmp_path / "salida.docx"
    generate(package, [substitution], output)
    assert read_structure(DocxPackage.open(output)).headers[0].text == "Plazo de 60 días"


def test_generates_inside_nested_tables(tmp_path: Path) -> None:
    data = build_docx([], table=(1, 1), nested_table=True)
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    paragraph = next(item for item in structure.paragraphs if item.text == "anidada")
    substitution = Substitution("celda", build_anchor(paragraph, 0, 7), "cambiada")

    output = tmp_path / "salida.docx"
    generate(package, [substitution], output)
    texts = [item.text for item in read_structure(DocxPackage.open(output)).paragraphs]
    assert "cambiada" in texts
    assert "anidada" not in texts


def test_generates_inside_content_controls(tmp_path: Path) -> None:
    from _docx_builders import add_content_control

    data = add_content_control(build_docx(["Antes"]), "ACME S.L.", "Cliente")
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    paragraph = next(item for item in structure.paragraphs if item.text == "ACME S.L.")
    substitution = Substitution("cliente", build_anchor(paragraph, 0, 9), "Nueva S.L.")

    output = tmp_path / "salida.docx"
    generate(package, [substitution], output)
    texts = [item.text for item in read_structure(DocxPackage.open(output)).paragraphs]
    assert "Nueva S.L." in texts


def test_applies_multiple_changes_in_the_same_paragraph(tmp_path: Path) -> None:
    data = build_docx(["El plazo es de 30 días y 30 horas."])
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    first = paragraph.text.index("30")
    second = paragraph.text.index("30", first + 1)
    substitutions = [
        Substitution("dias", build_anchor(paragraph, first, first + 2), "60"),
        Substitution("horas", build_anchor(paragraph, second, second + 2), "90"),
    ]

    output = tmp_path / "salida.docx"
    result = generate(package, substitutions, output)
    assert len(result.applied) == 2
    assert read_structure(DocxPackage.open(output)).paragraphs[0].text == (
        "El plazo es de 60 días y 90 horas."
    )


def test_preserves_run_formatting(tmp_path: Path) -> None:
    data = build_docx([["El plazo es de ", "30 días", "."]])
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    element = structure.paragraphs[0].element
    runs = element.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r")
    properties = etree.SubElement(
        runs[1], "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rPr"
    )
    etree.SubElement(properties, "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}b")
    root = element.getroottree().getroot()
    package.replace(
        "word/document.xml",
        etree.tostring(root, xml_declaration=True, encoding="UTF-8"),
    )

    package = DocxPackage.from_bytes(package.to_bytes())
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    substitution = Substitution("plazo", build_anchor(paragraph, start, start + 7), "60 días")

    output = tmp_path / "salida.docx"
    generate(package, [substitution], output)

    body = DocxPackage.open(output).document_tree()
    assert (
        body.find(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}b") is not None
    )
    assert read_structure(DocxPackage.open(output)).paragraphs[0].text == (
        "El plazo es de 60 días."
    )


def test_skips_ambiguous_missing_and_too_long(tmp_path: Path) -> None:
    data = build_docx(["El plazo es de 30 días y 30 días."])
    package = DocxPackage.from_bytes(data)
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    ambiguous = Anchor(
        part=paragraph.part,
        xpath=paragraph.xpath,
        char_span=(0, 7),
        quote="30 días",
        paragraph_hash=paragraph_hash(paragraph.text),
    )
    missing = Anchor(
        part=paragraph.part,
        xpath=paragraph.xpath,
        char_span=(0, 9),
        quote="no existe",
        paragraph_hash="",
    )
    substitutions = [
        Substitution("ambiguo", ambiguous, "60 días"),
        Substitution("perdido", missing, "x"),
        Substitution("largo", build_anchor(paragraph, 0, 8), "demasiado largo para el campo"),
    ]

    result = generate(
        package,
        substitutions,
        tmp_path / "salida.docx",
        limits=Limits(max_field_value_chars=20),
    )
    statuses = {change.status for change in result.skipped}
    assert "ambiguous" in statuses
    assert "missing" in statuses
    assert "value_too_long" in statuses
    assert result.applied == ()


def test_skips_overlapping_substitutions(tmp_path: Path) -> None:
    package = DocxPackage.from_bytes(build_docx(["El plazo es de 30 días."]))
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)
    substitutions = [
        Substitution("primero", anchor, "60 días"),
        Substitution("segundo", anchor, "90 días"),
    ]

    result = generate(package, substitutions, tmp_path / "salida.docx")
    assert len(result.applied) == 1
    assert result.skipped[0].status == "overlapping"
    assert read_structure(DocxPackage.open(tmp_path / "salida.docx")).paragraphs[0].text == (
        "El plazo es de 60 días."
    )


def test_detects_overlap_when_anchors_resolve_to_the_same_paragraph(
    tmp_path: Path,
) -> None:
    # Dos XPath distintos pueden resolver al mismo párrafo. El solape debe
    # detectarse por la identidad del párrafo resuelto, no por el XPath.
    package = DocxPackage.from_bytes(build_docx(["El plazo es de 30 días."]))
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")

    exact = build_anchor(paragraph, start, start + 7)
    relocated = Anchor(
        part=paragraph.part,
        xpath="/document/body[1]/p[99]",
        char_span=(start, start + 7),
        quote="30 días",
        paragraph_hash=paragraph_hash(paragraph.text),
    )
    substitutions = [
        Substitution("exacto", exact, "60 días"),
        Substitution("reubicado", relocated, "90 días"),
    ]

    result = generate(package, substitutions, tmp_path / "salida.docx")
    assert len(result.applied) == 1
    assert any(change.status == "overlapping" for change in result.skipped)
    assert read_structure(DocxPackage.open(tmp_path / "salida.docx")).paragraphs[0].text == (
        "El plazo es de 60 días."
    )


def test_rejects_tracked_and_protected_documents(tmp_path: Path) -> None:
    for data, code in (
        (build_docx(["Hola"], tracked=True), ErrorCode.TRACKED_CHANGES_PRESENT),
        (build_docx(["Hola"], protected=True), ErrorCode.DOCUMENT_PROTECTED),
    ):
        package = DocxPackage.from_bytes(data)
        with pytest.raises(NexoraError) as caught:
            generate(package, [], tmp_path / "salida.docx")
        assert caught.value.code is code


def test_expected_source_hash_is_enforced(tmp_path: Path) -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    with pytest.raises(NexoraError) as caught:
        generate(
            package,
            [],
            tmp_path / "salida.docx",
            expected_source_sha256="0" * 64,
        )
    assert caught.value.code is ErrorCode.ORIGINAL_HASH_MISMATCH


def test_refuses_to_write_over_the_original(tmp_path: Path) -> None:
    source = tmp_path / "original.docx"
    source.write_bytes(build_docx(["Hola"]))
    package = DocxPackage.open(source)
    with pytest.raises(NexoraError) as caught:
        generate(package, [], source)
    assert caught.value.code is ErrorCode.INVALID_STORAGE_KEY


def test_generation_is_deterministic(tmp_path: Path) -> None:
    package = DocxPackage.from_bytes(build_docx(["El plazo es de 30 días."]))
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    substitution = Substitution("plazo", build_anchor(paragraph, start, start + 7), "60 días")

    first = generate(package, [substitution], tmp_path / "uno.docx")
    second = generate(package, [substitution], tmp_path / "dos.docx")
    assert first.sha256 == second.sha256
    assert (tmp_path / "uno.docx").read_bytes() == (tmp_path / "dos.docx").read_bytes()


def test_reports_limitations(tmp_path: Path) -> None:
    package = DocxPackage.from_bytes(add_textbox_limitation(build_docx(["Hola"])))
    result = generate(package, [], tmp_path / "salida.docx")
    assert result.limitations
    assert any("no editables" in limitation for limitation in result.limitations)


def test_docprops_are_preserved_and_digest_is_stable() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    snapshot = docprops_snapshot(package)
    assert snapshot
    assert docprops_digest(package) == docprops_digest(package)
    verify_docprops_preserved(snapshot, snapshot)

    changed = dict(snapshot)
    changed["docProps/core.xml"] = b"<changed/>"
    with pytest.raises(NexoraError) as caught:
        verify_docprops_preserved(snapshot, changed)
    assert caught.value.code is ErrorCode.PROCESSING_FAILED


def test_diff_payload_and_render(tmp_path: Path) -> None:
    package = DocxPackage.from_bytes(build_docx(["El plazo es de 30 días."]))
    structure = read_structure(package)
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    substitution = Substitution("plazo", build_anchor(paragraph, start, start + 7), "60 días")
    result = generate(package, [substitution], tmp_path / "salida.docx")

    payload = diff_payload(result)
    assert payload["totals"] == {"applied": 1, "skipped": 0}
    assert payload["applied"][0]["before"] == "30 días"
    text = render_diff(result)
    assert "Cambios aplicados: 1" in text
    assert "30 días" in text and "60 días" in text
