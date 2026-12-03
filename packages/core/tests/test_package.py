from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from _docx_builders import W, append_xml_child, build_docx

from nexora_core.docx.package import DocxPackage
from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import Limits


def test_reads_parts_and_inspects_metadata() -> None:
    data = build_docx(["Hola"], header="Cabecera", footer="Pie")
    package = DocxPackage.from_bytes(data)

    assert package.sha256
    assert "word/document.xml" in package.names
    assert package.has("word/document.xml")
    assert package.get("word/missing.xml") is None
    assert package.require("word/document.xml").startswith(b"<?xml")

    inspection = package.inspection()
    assert inspection.has_tracked_changes is False
    assert inspection.protected is False
    assert inspection.docprops_parts
    assert inspection.header_footer_parts


def test_require_missing_part_raises() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    with pytest.raises(NexoraError) as caught:
        package.require("word/missing.xml")
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_document_tree_parses_the_body() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    root = package.document_tree()
    assert root.tag.endswith("document")


def test_detects_tracked_changes() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"], tracked=True))
    assert package.inspection().has_tracked_changes
    with pytest.raises(NexoraError) as caught:
        package.ensure_editable()
    assert caught.value.code is ErrorCode.TRACKED_CHANGES_PRESENT


def test_detects_document_protection() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"], protected=True))
    assert package.inspection().protected
    with pytest.raises(NexoraError) as caught:
        package.ensure_editable()
    assert caught.value.code is ErrorCode.DOCUMENT_PROTECTED


def test_detects_track_changes_flag_without_value() -> None:
    data = append_xml_child(
        build_docx(["Hola"]),
        "word/settings.xml",
        f'<w:trackChanges xmlns:w="{W}"/>',
    )
    package = DocxPackage.from_bytes(data)
    assert package.inspection().has_tracked_changes
    with pytest.raises(NexoraError) as caught:
        package.ensure_editable()
    assert caught.value.code is ErrorCode.TRACKED_CHANGES_PRESENT


def test_detects_tracked_changes_in_header_part() -> None:
    # D-17 exige revisar todas las partes WordprocessingML, no solo el cuerpo.
    data = build_docx(["Hola"], header="Cabecera")
    data = append_xml_child(
        data,
        "word/header1.xml",
        f'<w:ins xmlns:w="{W}" w:id="2" w:author="Test"/>',
    )
    package = DocxPackage.from_bytes(data)
    assert package.inspection().has_tracked_changes
    with pytest.raises(NexoraError) as caught:
        package.ensure_editable()
    assert caught.value.code is ErrorCode.TRACKED_CHANGES_PRESENT


def test_detects_protection_without_enforcement_attribute() -> None:
    data = append_xml_child(
        build_docx(["Hola"]),
        "word/settings.xml",
        f'<w:documentProtection xmlns:w="{W}" w:edit="readOnly"/>',
    )
    package = DocxPackage.from_bytes(data)
    assert package.inspection().protected


def test_copy_is_independent() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    clone = package.copy()
    clone.replace("word/extra.xml", b"<x/>")
    assert clone.has("word/extra.xml")
    assert not package.has("word/extra.xml")


def test_replace_adds_a_new_part_in_order() -> None:
    package = DocxPackage.from_bytes(build_docx(["Hola"]))
    package.replace("word/new.xml", b"<x/>")
    assert package.names[-1] == "word/new.xml"
    assert package.require("word/new.xml") == b"<x/>"


def test_serialization_is_deterministic() -> None:
    data = build_docx(["Hola"])
    first = DocxPackage.from_bytes(data)
    second = DocxPackage.from_bytes(data)
    assert first.to_bytes() == first.to_bytes()
    assert first.to_bytes() == second.to_bytes()


def test_open_and_save_atomic(tmp_path: Path) -> None:
    source = tmp_path / "original.docx"
    source.write_bytes(build_docx(["Hola"]))
    package = DocxPackage.open(source)

    destination = tmp_path / "salida.docx"
    digest = package.save_atomic(destination)
    assert destination.exists()
    assert digest == hashlib.sha256(destination.read_bytes()).hexdigest()
    assert DocxPackage.open(destination).sha256 == digest


def test_save_atomic_refuses_to_overwrite_the_original(tmp_path: Path) -> None:
    source = tmp_path / "original.docx"
    source.write_bytes(build_docx(["Hola"]))
    package = DocxPackage.open(source)
    with pytest.raises(NexoraError) as caught:
        package.save_atomic(source)
    assert caught.value.code is ErrorCode.INVALID_STORAGE_KEY


def test_save_atomic_checks_expected_hash(tmp_path: Path) -> None:
    source = tmp_path / "original.docx"
    source.write_bytes(build_docx(["Hola"]))
    package = DocxPackage.open(source)
    with pytest.raises(NexoraError) as caught:
        package.save_atomic(tmp_path / "salida.docx", expected_source_sha256="0" * 64)
    assert caught.value.code is ErrorCode.ORIGINAL_HASH_MISMATCH


def test_verify_original_detects_missing_and_changed_file(tmp_path: Path) -> None:
    source = tmp_path / "original.docx"
    source.write_bytes(build_docx(["Hola"]))
    package = DocxPackage.open(source)

    source.write_bytes(build_docx(["Otro"]))
    with pytest.raises(NexoraError) as changed:
        package.verify_original()
    assert changed.value.code is ErrorCode.ORIGINAL_HASH_MISMATCH

    source.unlink()
    with pytest.raises(NexoraError) as missing:
        package.verify_original()
    assert missing.value.code is ErrorCode.ORIGINAL_NOT_FOUND


def test_invalid_document_part_raises_on_tree() -> None:
    data = build_docx(["Hola"])
    package = DocxPackage.from_bytes(data)
    package.replace("word/document.xml", b"<broken>")
    with pytest.raises(NexoraError) as caught:
        package.document_tree()
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_from_bytes_requires_document_part() -> None:
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", b"<Types/>")
    with pytest.raises(NexoraError) as caught:
        DocxPackage.from_bytes(buffer.getvalue())
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_open_rejects_oversized_file(tmp_path: Path) -> None:
    path = tmp_path / "grande.docx"
    path.write_bytes(b"PK\x03\x04" + b"x" * 100)
    with pytest.raises(NexoraError) as caught:
        DocxPackage.open(path, limits=Limits(max_upload_bytes=10))
    assert caught.value.code is ErrorCode.FILE_TOO_LARGE


def test_from_bytes_rejects_too_many_entries() -> None:
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", b"<x/>")
        archive.writestr("extra.xml", b"<x/>")
    with pytest.raises(NexoraError) as caught:
        DocxPackage.from_bytes(buffer.getvalue(), limits=Limits(max_zip_entries=1))
    assert caught.value.code is ErrorCode.ZIP_BOMB_SUSPECTED
