"""Router agregador de la API v1."""

from __future__ import annotations

from fastapi import APIRouter

from nexora_api.api.v1 import health, system

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(system.router)

__all__ = ["api_router"]
