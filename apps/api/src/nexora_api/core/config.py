"""Configuración tipada de la API (variables de entorno con prefijo NEXORA_)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from nexora_core.limits import DEFAULT_RETENTION, Limits, RetentionPolicy


class Settings(BaseSettings):
    """Configuración de ejecución.

    El MVP es local y monousuario (D-01): por defecto escucha en 127.0.0.1 y no
    tiene autenticación. Cambiar el host a 0.0.0.0 es una decisión de despliegue
    que exige autenticación (etapa online).
    """

    model_config = SettingsConfigDict(
        env_prefix="NEXORA_",
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NEXORA Contract API"
    environment: Literal["local", "test", "production"] = "local"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    storage_root: Path = Path("storage")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )
    log_level: str = "INFO"
    office_binary: str | None = None
    max_upload_bytes: int = 25 * 1024 * 1024

    @field_validator("office_binary", mode="before")
    @classmethod
    def _blank_office_is_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def limits(self) -> Limits:
        return Limits(max_upload_bytes=self.max_upload_bytes)

    def retention(self) -> RetentionPolicy:
        return DEFAULT_RETENTION


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
