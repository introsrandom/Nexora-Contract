"""Control de tiempo para el análisis de documentos.

El reloj es inyectable para poder probar el agotamiento sin esperas reales.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from nexora_core.errors import ErrorCode, NexoraError


@dataclass(slots=True)
class Deadline:
    """Fecha límite monotónica compartida por las fases de análisis."""

    seconds: float
    clock: Callable[[], float] = time.monotonic
    _start: float = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._start = self.clock()

    def check(self) -> None:
        if self.clock() - self._start >= self.seconds:
            raise NexoraError(
                code=ErrorCode.TIMEOUT,
                title="Tiempo de análisis agotado",
                detail="El documento es demasiado grande o complejo; vuelve a intentarlo.",
            )


__all__ = ["Deadline"]
