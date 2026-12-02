"""Endpoints de salud.

`/live` responde si el proceso está vivo.
`/ready` comprueba dependencias reales: almacenamiento y, si está configurado,
LibreOffice. En la Fase 0 LibreOffice es opcional: su ausencia no degrada la API
porque todavía no se convierte nada.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Request

from nexora_api import __version__
from nexora_api.core.config import Settings
from nexora_api.schemas.system import CheckResult, HealthResponse, ReadyResponse
from nexora_core.storage.local import LocalFileStore

router = APIRouter(prefix="/health", tags=["salud"])


@router.get("/live", response_model=HealthResponse, summary="Proceso vivo")
def live() -> HealthResponse:
    return HealthResponse(version=__version__)


@router.get("/ready", response_model=ReadyResponse, summary="Dependencias disponibles")
def ready(request: Request) -> ReadyResponse:
    settings: Settings = request.app.state.settings
    store: LocalFileStore | None = request.app.state.store

    checks = {
        "storage": _check_storage(store),
        "office": _check_office(settings.office_binary),
    }
    healthy = checks["storage"].status == "ok" and checks["office"].status != "error"

    return ReadyResponse(
        status="ok" if healthy else "degraded",
        version=__version__,
        checks=checks,
    )


def _check_storage(store: LocalFileStore | None) -> CheckResult:
    if store is None:
        return CheckResult(
            status="error",
            detail="El almacenamiento no se pudo inicializar.",
        )
    probe_dir: Path = store.root / "tmp"
    probe = probe_dir / f".probe-{uuid4().hex}"
    content = b""
    try:
        probe_dir.mkdir(parents=True, exist_ok=True)
        probe.write_bytes(b"ok")
        content = probe.read_bytes()
        probe.unlink()
    except OSError:
        return CheckResult(
            status="error",
            detail="El almacenamiento no está disponible para escritura.",
        )
    finally:
        probe.unlink(missing_ok=True)
    if content != b"ok":
        return CheckResult(status="error", detail="El almacenamiento devolvió datos corruptos.")
    return CheckResult(status="ok", detail="Almacenamiento disponible.")


def _check_office(binary: str | None) -> CheckResult:
    if not binary:
        return CheckResult(
            status="skipped",
            detail="LibreOffice no está configurado (no se usa en la Fase 0).",
        )
    try:
        completed = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return CheckResult(status="error", detail="LibreOffice no responde.")
    if completed.returncode != 0:
        return CheckResult(status="error", detail="LibreOffice devolvió un error al arrancar.")
    return CheckResult(status="ok", detail="LibreOffice disponible.")
