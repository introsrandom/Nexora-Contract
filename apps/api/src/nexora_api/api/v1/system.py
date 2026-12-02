"""Información del sistema: versión, límites y retención.

Es el contrato mínimo que el frontend necesita en la Fase 0 para mostrar el
estado real del producto sin inventar datos.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from nexora_api import __version__
from nexora_api.core.config import Settings
from nexora_api.core.errors import ProblemDetail
from nexora_api.schemas.system import LimitsInfo, RetentionInfo, SystemInfo
from nexora_core import ENGINE_VERSION

router = APIRouter(prefix="/system", tags=["sistema"])


@router.get(
    "/info",
    response_model=SystemInfo,
    summary="Versión, límites y retención",
    responses={500: {"model": ProblemDetail, "description": "Error interno"}},
)
def system_info(request: Request) -> SystemInfo:
    settings: Settings = request.app.state.settings
    limits = settings.limits()
    retention = settings.retention()

    return SystemInfo(
        name=settings.app_name,
        version=__version__,
        engine_version=ENGINE_VERSION,
        environment=settings.environment,
        limits=LimitsInfo(
            max_upload_bytes=limits.max_upload_bytes,
            max_pdf_pages=limits.max_pdf_pages,
            max_zip_entries=limits.max_zip_entries,
            max_uncompressed_bytes=limits.max_uncompressed_bytes,
            max_compression_ratio=limits.max_compression_ratio,
            max_fields=limits.max_fields,
            max_clauses=limits.max_clauses,
            max_field_value_chars=limits.max_field_value_chars,
            analysis_timeout_seconds=limits.analysis_timeout_seconds,
            render_timeout_seconds=limits.render_timeout_seconds,
            max_concurrent_conversions=limits.max_concurrent_conversions,
            allowed_extensions=sorted(limits.allowed_extensions),
            rejected_extensions=dict(limits.rejected_extensions),
        ),
        retention=RetentionInfo(
            original_grace_days=retention.original_grace_days,
            preview_days=retention.preview_days,
            tmp_hours=retention.tmp_hours,
            log_days=retention.log_days,
            audit_days=retention.audit_days,
            backup_days=retention.backup_days,
        ),
    )
