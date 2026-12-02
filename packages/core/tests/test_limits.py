from __future__ import annotations

import pytest

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import (
    DEFAULT_LIMITS,
    DEFAULT_RETENTION,
    Limits,
    RetentionPolicy,
)


def test_default_limits_are_the_documented_ones() -> None:
    assert DEFAULT_LIMITS.max_upload_bytes == 25 * 1024 * 1024
    assert DEFAULT_LIMITS.max_pdf_pages == 150
    assert DEFAULT_LIMITS.max_zip_entries == 10_000
    assert DEFAULT_LIMITS.max_uncompressed_bytes == 250 * 1024 * 1024
    assert DEFAULT_LIMITS.max_compression_ratio == 100
    assert DEFAULT_LIMITS.analysis_timeout_seconds == 60
    assert DEFAULT_LIMITS.render_timeout_seconds == 120


def test_only_docx_and_pdf_are_allowed_originals() -> None:
    assert DEFAULT_LIMITS.is_allowed_extension(".DOCX")
    assert DEFAULT_LIMITS.is_allowed_extension(".pdf")
    assert not DEFAULT_LIMITS.is_allowed_extension(".docm")
    assert DEFAULT_LIMITS.rejection_reason(".DOCM")
    assert DEFAULT_LIMITS.rejection_reason(".exe") is None


def test_limits_are_immutable() -> None:
    limits = Limits()
    with pytest.raises(AttributeError):
        limits.max_upload_bytes = 1  # type: ignore[misc]


def test_retention_rejects_non_positive_values() -> None:
    with pytest.raises(ValueError, match="tmp_hours"):
        RetentionPolicy(tmp_hours=0)


def test_default_retention_is_explicit() -> None:
    assert DEFAULT_RETENTION.original_grace_days == 30
    assert DEFAULT_RETENTION.preview_days == 7
    assert DEFAULT_RETENTION.tmp_hours == 24
    assert DEFAULT_RETENTION.audit_days == 365


def test_domain_error_has_stable_code_and_safe_message() -> None:
    error = NexoraError(
        code=ErrorCode.FILE_TOO_LARGE,
        title="Archivo demasiado grande",
        detail="El límite es 25 MB.",
        extra={"max_bytes": 26214400},
    )

    assert error.code is ErrorCode.FILE_TOO_LARGE
    assert str(error) == "FILE_TOO_LARGE: El límite es 25 MB."
    assert error.extra["max_bytes"] == 26214400
