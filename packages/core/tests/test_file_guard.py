from __future__ import annotations

import io
import zipfile

import pytest
from _docx_builders import build_docx, minimal_package, read_entries, zip_bytes

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.io_safety import read_file_bounded
from nexora_core.limits import Limits
from nexora_core.validation.file_guard import validate_docx


def test_accepts_a_valid_docx() -> None:
    data = build_docx(["Hola"])
    report = validate_docx("contrato.DOCX", data)
    assert report.suffix == ".docx"
    assert report.size == len(data)
    assert report.sha256 == report.digest
    assert len(report.sha256) == 64


@pytest.mark.parametrize(
    ("filename", "code"),
    [
        ("contrato", ErrorCode.UNSUPPORTED_FORMAT),
        ("contrato.pdf", ErrorCode.UNSUPPORTED_FORMAT),
        ("contrato.docm", ErrorCode.UNSUPPORTED_FORMAT),
        ("contrato.doc", ErrorCode.UNSUPPORTED_FORMAT),
        ("contrato.exe", ErrorCode.UNSUPPORTED_FORMAT),
    ],
)
def test_rejects_unsupported_extensions(filename: str, code: ErrorCode) -> None:
    with pytest.raises(NexoraError) as caught:
        validate_docx(filename, b"PK\x03\x04")
    assert caught.value.code is code


def test_rejects_empty_file() -> None:
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", b"")
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_file_over_limit() -> None:
    with pytest.raises(NexoraError) as caught:
        validate_docx(
            "contrato.docx", b"PK\x03\x04" + b"x" * 20, limits=Limits(max_upload_bytes=10)
        )
    assert caught.value.code is ErrorCode.FILE_TOO_LARGE


def test_read_file_bounded_rejects_before_loading(tmp_path) -> None:
    path = tmp_path / "grande.bin"
    path.write_bytes(b"x" * 100)
    with pytest.raises(NexoraError) as caught:
        read_file_bounded(path, limits=Limits(max_upload_bytes=50))
    assert caught.value.code is ErrorCode.FILE_TOO_LARGE
    assert "50 bytes" in caught.value.detail


def test_rejects_encrypted_cfb_container() -> None:
    payload = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + "EncryptedPackage".encode("utf-16-le")
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", payload)
    assert caught.value.code is ErrorCode.FILE_ENCRYPTED


def test_rejects_plain_cfb_container() -> None:
    payload = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", payload)
    assert caught.value.code is ErrorCode.UNSUPPORTED_FORMAT


def test_rejects_non_zip_payload() -> None:
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", b"no soy un zip")
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_zip_without_required_parts() -> None:
    payload = zip_bytes({"[Content_Types].xml": b"<Types/>"})
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", payload)
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_empty_zip() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w"):
        pass
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", buffer.getvalue())
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_rejects_macros() -> None:
    entries, order = read_entries(build_docx(["Hola"]))
    entries["word/vbaProject.bin"] = b"macros"
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", zip_bytes(entries, [*order, "word/vbaProject.bin"]))
    assert caught.value.code is ErrorCode.MACROS_NOT_ALLOWED


def test_rejects_corrupt_zip() -> None:
    data = build_docx(["Hola"])
    with pytest.raises(NexoraError) as caught:
        validate_docx("contrato.docx", data[: len(data) // 2])
    assert caught.value.code is ErrorCode.INVALID_FILE


def test_minimal_package_is_accepted() -> None:
    report = validate_docx("contrato.docx", minimal_package())
    assert report.size > 0
