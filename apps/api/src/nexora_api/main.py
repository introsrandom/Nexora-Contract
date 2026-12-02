"""Aplicación FastAPI de NEXORA Contract.

Fase 0: esqueleto verificable. Sin base de datos, sin autenticación y sin
procesamiento de documentos. La API escucha en 127.0.0.1 por defecto (D-01).
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nexora_api import __version__
from nexora_api.api.v1.router import api_router
from nexora_api.core.config import Settings, get_settings
from nexora_api.core.errors import install_error_handlers
from nexora_api.core.logging import configure_logging
from nexora_api.core.middleware import RequestContextMiddleware
from nexora_core import ENGINE_VERSION
from nexora_core.storage.local import LocalFileStore


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    app = FastAPI(
        title=resolved.app_name,
        version=__version__,
        summary="Crea contratos a partir de plantillas, sin alterar el original.",
        docs_url=None if resolved.is_production else "/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    app.state.settings = resolved
    try:
        app.state.store = LocalFileStore(resolved.storage_root)
    except OSError:
        # La API sigue arrancando; /health/ready informará del problema.
        app.state.store = None

    if resolved.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=resolved.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["*"],
            expose_headers=["x-request-id"],
        )

    # Se añade al final para quedar por fuera de CORS y cubrir toda la petición.
    app.add_middleware(RequestContextMiddleware)

    install_error_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "name": resolved.app_name,
            "version": __version__,
            "engine_version": ENGINE_VERSION,
            "docs": "/api/docs" if not resolved.is_production else "disabled",
        }

    return app


app = create_app()

__all__ = ["app", "create_app"]
