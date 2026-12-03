from __future__ import annotations

import io
import struct
import zipfile

import pytest
from _docx_builders import W, build_docx, minimal_package, read_entries, zip_bytes

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import Limits
from nexora_core.validation.ooxml_guard import _check_entry_names, inspect_package

_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _patch_first_entry_declared_size(data: bytes, declared: int) -> bytes:
    """Falsifica el tamaño declarado de la primera entrada (local y central)."""
    patched = bytearray(data)
    local = patched.find(b"PK\x03\x04")
    central = patched.find(b"PK\x01\x02")
    if local < 0 or central < 0:
        raise AssertionError("El ZIP de prueba no tiene cabeceras")
    struct.pack_into("<I", patched, local + 22, declared)
    struct.pack_into("<I", patched, central + 24, declared)
    return bytes(patched)


def _patch_all_compression_methods(data: bytes, method: int) -> bytes:
    patched = bytearray(data)
    for signature, offset in ((b"PK\x03\x04", 8), (b"PK\x01\x02", 10)):
        index = patched.find(signature)
        while index >= 0:
            struct.pack_into("<H", patched, index + offset, method)
            index = patched.find(signature, index + 4)
    return bytes(patched)


def _corrupt_first_deflate_stream(data: bytes) -> bytes:
    patched = bytearray(data)
    local = patched.find(b"PK\x03\x04")
    if local < 0:
        raise AssertionError("El ZIP de prueba no tiene cabecera local")
    name_length, extra_length = struct.unpack_from("<HH", patched, local + 26)
    start = local + 30 + name_length + extra_length
    for index in range(start, min(start + 20, len(patched))):
        patched[index] ^= 0xFF
    return bytes(patched)


def _document_with(body: str) -> bytes:
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>'
        f'<w:document xmlns:w="{W}" xmlns:r="{rel_ns}">'
        f"<w:body>{body}</w:body></w:document>"
    ).encode()


def _relationships(rel_type: str, target: str, mode: str = "External") -> bytes:
    return (
        f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{_REL_NS}">'
        f'<Relationship Id="rId1" Type="{rel_type}" Target="{target}" TargetMode="{mode}"/>'
        "</Relationships>"
    ).encode()


def test_inspects_a_valid_package() -> None:
    report = inspect_package(build_docx(["Hola"]))
    assert report.parts
    assert report.total_uncompressed > 0
    assert report.blocked_relationships == ()
    assert report.limitations == ()


def test_rejects_too_many_entries() -> None:
    with pytest.raises(NexoraError) as caught:
        inspect_package(build_docx(["Hola"]), limits=Limits(max_zip_entries=1))
    assert caught.value.code is ErrorCode.ZIP_BOMB_SUSPECTED


def test_rejects_uncompressed_bomb() -> None:
    with pytest.raises(NexoraError) as caught:
        inspect_package(build_docx(["Hola"]), limits=Limits(max_uncompressed_bytes=10))
    assert caught.value.code is ErrorCode.ZIP_BOMB_SUSPECTED


def test_rejects_bomb_with_falsified_declared_size() -> None:
    # La entrada declara 10 bytes pero descomprime 2 MB reales. El límite debe
    # aplicarse sobre los bytes reales, no sobre ZipInfo.file_size.
    payload = zip_bytes({"word/big.bin": b"A" * (2 * 1024 * 1024)})
    bomb = _patch_first_entry_declared_size(payload, 10)
    with pytest.raises(NexoraError) as caught:
        inspect_package(
            bomb,
            limits=Limits(max_uncompressed_bytes=1_000_000, max_compression_ratio=10_000),
        )
    assert caught.value.code is ErrorCode.ZIP_BOMB_SUSPECTED


def test_rejects_declared_size_that_does_not_match_content() -> None:
    payload = zip_bytes({"word/big.bin": b"B" * 100_000})
    tampered = _patch_first_entry_declared_size(payload, 10)
    with pytest.raises(NexoraError) as caught:
        inspect_package(tampered)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_suspicious_ratio() -> None:
    payload = minimal_package({"word/big.xml": b"<x>" + b"A" * 50_000 + b"</x>"})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload, limits=Limits(max_compression_ratio=2))
    assert caught.value.code is ErrorCode.ZIP_BOMB_SUSPECTED


@pytest.mark.parametrize(
    "name",
    ["../evil.xml", "/absolute.xml", "word/a:b.xml"],
)
def test_rejects_dangerous_entry_names(name: str) -> None:
    entries, order = read_entries(minimal_package())
    entries[name] = b"<x/>"
    with pytest.raises(NexoraError) as caught:
        inspect_package(zip_bytes(entries, [*order, name]))
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_backslash_entry_name() -> None:
    # zipfile normaliza `\` a `/` al escribir; se prueba la guarda directamente.
    info = zipfile.ZipInfo("placeholder.xml")
    info.filename = "word\\evil.xml"
    with pytest.raises(NexoraError) as caught:
        _check_entry_names([info])
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_duplicate_entries_case_insensitive() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", b"<Types/>")
        archive.writestr("word/document.xml", b"<x/>")
        archive.writestr("word/DOCUMENT.xml", b"<y/>")
    with pytest.raises(NexoraError) as caught:
        inspect_package(buffer.getvalue())
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_activex_content() -> None:
    payload = minimal_package({"word/activeX/activeX1.xml": b"<x/>"})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.MACROS_NOT_ALLOWED


def test_rejects_embedded_objects() -> None:
    payload = minimal_package({"word/embeddings/object1.bin": b"x"})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.UNSUPPORTED_FORMAT


def test_rejects_altchunk_entry() -> None:
    payload = minimal_package({"word/afchunk.htm": b"<script>alert(1)</script>"})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.UNSUPPORTED_FORMAT


def test_rejects_altchunk_element() -> None:
    payload = minimal_package({"word/document.xml": _document_with('<w:altChunk r:id="rId1"/>')})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.UNSUPPORTED_FORMAT


def test_rejects_subdocument_element() -> None:
    payload = minimal_package({"word/document.xml": _document_with('<w:subDoc r:id="rId1"/>')})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.EXTERNAL_CONTENT_BLOCKED


def test_rejects_includetext_field() -> None:
    payload = minimal_package(
        {
            "word/document.xml": _document_with(
                '<w:p><w:r><w:instrText> INCLUDETEXT "C:\\\\secreto.docx" </w:instrText>'
                "</w:r></w:p>"
            )
        }
    )
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.EXTERNAL_CONTENT_BLOCKED


def test_rejects_includetext_split_across_runs() -> None:
    payload = minimal_package(
        {
            "word/document.xml": _document_with(
                "<w:p><w:r><w:instrText> INCLUDE</w:instrText></w:r>"
                '<w:r><w:instrText>TEXT "C:\\\\secreto.docx"</w:instrText></w:r></w:p>'
            )
        }
    )
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.EXTERNAL_CONTENT_BLOCKED


def test_blocks_external_non_hyperlink_relationship() -> None:
    payload = minimal_package(
        {
            "word/_rels/document.xml.rels": _relationships(
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                "https://example.com/logo.png",
            )
        }
    )
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.EXTERNAL_CONTENT_BLOCKED


def test_keeps_external_hyperlink_as_limitation() -> None:
    payload = minimal_package(
        {
            "word/_rels/document.xml.rels": _relationships(
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                "https://example.com",
            )
        }
    )
    report = inspect_package(payload)
    assert len(report.external_relationships) == 1
    assert report.external_relationships[0].allowed
    assert "https://example.com" in report.limitations[0]


@pytest.mark.parametrize(
    "target",
    [
        "file:///C:/Windows/System32/calc.exe",
        "file://localhost/etc/passwd",
        "\\\\servidor\\recurso\\archivo.docx",
        "//servidor/recurso",
        "ftp://example.com/archivo",
        "javascript:alert(1)",
    ],
)
def test_blocks_unsafe_hyperlink_targets(target: str) -> None:
    payload = minimal_package(
        {
            "word/_rels/document.xml.rels": _relationships(
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                target,
            )
        }
    )
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.EXTERNAL_CONTENT_BLOCKED


@pytest.mark.parametrize("target", ["mailto:legal@example.com", "tel:+34600000000"])
def test_keeps_allowed_hyperlink_schemes(target: str) -> None:
    payload = minimal_package(
        {
            "word/_rels/document.xml.rels": _relationships(
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                target,
            )
        }
    )
    report = inspect_package(payload)
    assert report.external_relationships[0].allowed


def test_rejects_corrupt_deflate_stream() -> None:
    # Un flujo deflate corrupto debe reportarse como archivo inválido, no
    # propagar zlib.error fuera de la capa de validación.
    payload = _corrupt_first_deflate_stream(build_docx(["Hola"]))
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_unsupported_compression_method() -> None:
    payload = _patch_all_compression_methods(build_docx(["Hola"]), 99)
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_dtd_declaration() -> None:
    payload = minimal_package(
        {"word/evil.xml": (b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY y "z">]><x>&y;</x>')}
    )
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_invalid_xml_part() -> None:
    payload = minimal_package({"word/broken.xml": b"<x>"})
    with pytest.raises(NexoraError) as caught:
        inspect_package(payload)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_invalid_zip() -> None:
    with pytest.raises(NexoraError) as caught:
        inspect_package(b"not a zip")
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_empty_zip() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w"):
        pass
    with pytest.raises(NexoraError) as caught:
        inspect_package(buffer.getvalue())
    assert caught.value.code is ErrorCode.INVALID_FILE
