"""Detección de campos.

Dos capas independientes (estructura y reglas) producen candidatos; la fusión
los ordena, elimina duplicados y resuelve solapamientos. Ningún candidato se
aplica por sí solo: la generación exige una lista explícita de sustituciones.
"""

from __future__ import annotations

from nexora_core.detection.fusion import (
    Candidate,
    confidence_level,
    fuse,
    make_candidate,
)
from nexora_core.detection.rules_es import detect_rules
from nexora_core.detection.structural import detect_structural

__all__ = [
    "Candidate",
    "confidence_level",
    "detect_rules",
    "detect_structural",
    "fuse",
    "make_candidate",
]
