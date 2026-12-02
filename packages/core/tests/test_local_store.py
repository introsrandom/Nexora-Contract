from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.storage.local import LocalFileStore


def test_put_original_uses_content_addressed_key(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path / "data")
    data = b"PK\x03\x04contenido-de-prueba"

    stored = store.put_original(data, ".docx")

    digest = hashlib.sha256(data).hexdigest()
    assert stored.sha256 == digest
    assert stored.size == len(data)
    assert stored.key == f"originals/{digest[:2]}/{digest}.docx"
    assert store.exists(stored.key)
    assert store.read(stored.key) == data


def test_put_original_is_deduplicated(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    data = b"%PDF-1.7 contenido"

    first = store.put_original(data, ".pdf")
    second = store.put_original(data, ".pdf")

    assert first == second
    files = list((tmp_path / "originals").rglob("*.pdf"))
    assert len(files) == 1


def test_original_is_read_only(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    stored = store.put_original(b"%PDF-1.7x", ".pdf")
    path = store.root / stored.key

    with pytest.raises(PermissionError):
        path.write_bytes(b"otro contenido")


def test_original_with_same_hash_but_different_suffix_is_a_new_blob(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    data = b"contenido"

    docx = store.put_original(data, ".docx")
    pdf = store.put_original(data, ".pdf")

    assert docx.sha256 == pdf.sha256
    assert docx.key != pdf.key


def test_rejects_unsupported_suffix(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)

    with pytest.raises(NexoraError) as captured:
        store.put_original(b"datos", ".exe")

    assert captured.value.code is ErrorCode.UNSUPPORTED_FORMAT


def test_rejects_empty_file(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)

    with pytest.raises(NexoraError) as captured:
        store.put_original(b"", ".pdf")

    assert captured.value.code is ErrorCode.INVALID_FILE


@pytest.mark.parametrize(
    "key",
    [
        "../fuera.pdf",
        "originals/../../fuera.pdf",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "desconocido/aa/blob.pdf",
        "",
    ],
)
def test_rejects_path_traversal_and_unknown_areas(tmp_path: Path, key: str) -> None:
    store = LocalFileStore(tmp_path)

    with pytest.raises(NexoraError) as captured:
        store.read(key)

    assert captured.value.code is ErrorCode.INVALID_STORAGE_KEY


def test_verify_detects_corruption(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    stored = store.put_original(b"%PDF-1.7 original", ".pdf")
    path = store.root / stored.key
    path.chmod(0o644)
    path.write_bytes(b"%PDF-1.7 manipulado")

    assert store.verify(stored.key, stored.sha256) is False


def test_put_detects_a_corrupted_existing_blob(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    data = b"%PDF-1.7 original"
    stored = store.put_original(data, ".pdf")
    path = store.root / stored.key
    path.chmod(0o644)
    path.write_bytes(b"contenido distinto")

    with pytest.raises(NexoraError) as captured:
        store.put_original(data, ".pdf")

    assert captured.value.code is ErrorCode.ORIGINAL_HASH_MISMATCH


def test_verify_returns_false_for_missing_blob(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    assert store.verify("originals/aa/inexistente.pdf", "0" * 64) is False


def test_delete_refuses_originals_without_explicit_permission(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    stored = store.put_original(b"%PDF-1.7x", ".pdf")

    with pytest.raises(NexoraError) as captured:
        store.delete(stored.key)

    assert captured.value.code is ErrorCode.INVALID_STORAGE_KEY
    assert store.exists(stored.key)


def test_delete_allows_originals_during_authorized_purge(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)
    stored = store.put_original(b"%PDF-1.7x", ".pdf")

    store.delete(stored.key, allow_original=True)

    assert not store.exists(stored.key)


def test_delete_missing_blob_reports_not_found(tmp_path: Path) -> None:
    store = LocalFileStore(tmp_path)

    with pytest.raises(NexoraError) as captured:
        store.delete("outputs/aa/inexistente.docx")

    assert captured.value.code is ErrorCode.ORIGINAL_NOT_FOUND
