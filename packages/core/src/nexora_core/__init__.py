"""Núcleo de procesamiento de NEXORA Contract.

Este paquete no conoce la web, la base de datos ni la red. Es el activo
reutilizable por la futura aplicación de escritorio.
"""

from __future__ import annotations

__version__ = "0.1.0"

#: Versión del motor de documentos. Se persiste junto a cada análisis y salida
#: para poder reproducir y auditar un documento generado.
ENGINE_VERSION = "0.1.0"

__all__ = ["ENGINE_VERSION", "__version__"]
