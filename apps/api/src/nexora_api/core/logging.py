"""Logs estructurados con redacción de datos sensibles.

Nunca se registra contenido de documentos, valores de campos, nombres de
archivo ni rutas absolutas. La lista de claves sensibles se aplica también a
cualquier `extra` que se pase por error.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

SENSITIVE_KEYS = frozenset(
    {
        "content",
        "document_text",
        "field_values",
        "file_bytes",
        "filename",
        "password",
        "secret",
        "source_filename",
        "text",
        "token",
    }
)
REDACTED = "[redacted]"


def redact_sensitive(
    _logger: logging.Logger,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    for key in list(event_dict):
        if key.lower() in SENSITIVE_KEYS:
            event_dict[key] = REDACTED
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(format="%(message)s", level=numeric_level, stream=sys.stdout, force=True)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


__all__ = ["SENSITIVE_KEYS", "configure_logging", "redact_sensitive"]
