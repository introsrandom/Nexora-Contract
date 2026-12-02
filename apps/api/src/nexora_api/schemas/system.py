"""Esquemas de salud e información del sistema.

Son parte del contrato OpenAPI: el frontend consume estos tipos generados, no
versiones escritas a mano.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CheckStatus = Literal["ok", "error", "skipped"]
OverallStatus = Literal["ok", "degraded"]


class CheckResult(BaseModel):
    status: CheckStatus
    detail: str


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class ReadyResponse(BaseModel):
    status: OverallStatus
    version: str
    checks: dict[str, CheckResult]


class LimitsInfo(BaseModel):
    max_upload_bytes: int
    max_pdf_pages: int
    max_zip_entries: int
    max_uncompressed_bytes: int
    max_compression_ratio: int
    max_fields: int
    max_clauses: int
    max_field_value_chars: int
    analysis_timeout_seconds: int
    render_timeout_seconds: int
    max_concurrent_conversions: int
    allowed_extensions: list[str]
    rejected_extensions: dict[str, str]


class RetentionInfo(BaseModel):
    original_grace_days: int
    preview_days: int
    tmp_hours: int
    log_days: int
    audit_days: int
    backup_days: int


class SystemInfo(BaseModel):
    name: str
    version: str
    engine_version: str
    environment: Literal["local", "test", "production"]
    limits: LimitsInfo = Field(description="Límites vigentes de entrada y procesamiento")
    retention: RetentionInfo = Field(description="Plazos de conservación de datos")
    authentication: Literal["none"] = Field(
        default="none",
        description="El MVP local no tiene autenticación (decisión D-01)",
    )
