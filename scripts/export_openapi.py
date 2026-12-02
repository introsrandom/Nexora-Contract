#!/usr/bin/env python
"""Exporta el contrato OpenAPI a `apps/api/openapi.json`.

El archivo es la entrada para generar el cliente TypeScript. Se regenera de
forma determinista y se revisa en CI para detectar cambios accidentales.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from nexora_api.core.config import Settings
from nexora_api.main import create_app

OUTPUT = Path("apps/api/openapi.json")


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        app = create_app(
            Settings(
                environment="test",
                storage_root=Path(temporary) / "storage",
                cors_origins=[],
                log_level="WARNING",
            )
        )
        schema = app.openapi()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"OpenAPI escrito en {OUTPUT} ({len(schema['paths'])} rutas).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
