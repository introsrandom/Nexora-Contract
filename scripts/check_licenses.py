#!/usr/bin/env python
"""Bloquea dependencias con licencias incompatibles con el producto propietario.

Comprueba las distribuciones instaladas en el entorno activo. Se ejecuta en CI
sobre el entorno real, no sobre una lista escrita a mano que podría quedar
desactualizada.

Uso:
    python scripts/check_licenses.py --deny AGPL --deny SSPL
    python scripts/check_licenses.py --allow-missing-metadata
"""

from __future__ import annotations

import argparse
import sys
from importlib import metadata


def _metadata_value(dist: metadata.Distribution, key: str) -> str | None:
    values = dist.metadata.get_all(key)
    return values[0] if values else None


def _license_text(dist: metadata.Distribution) -> str:
    parts: list[str] = []
    expression = _metadata_value(dist, "License-Expression")
    if expression:
        parts.append(expression)
    declared = _metadata_value(dist, "License")
    if declared:
        parts.append(declared)
    parts.extend(dist.metadata.get_all("Classifier") or [])
    return " | ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--deny",
        action="append",
        default=[],
        help="Fragmento de licencia a bloquear (repetible). Por defecto: AGPL",
    )
    parser.add_argument(
        "--allow-missing-metadata",
        action="store_true",
        help="Advierte, pero no falla, si una distribución no declara licencia.",
    )
    args = parser.parse_args(argv)
    denied = [token.upper() for token in (args.deny or ["AGPL"])]

    matches: list[tuple[str, str, str]] = []
    missing: list[str] = []
    inspected = 0
    for dist in sorted(metadata.distributions(), key=lambda d: (d.metadata["Name"] or "").lower()):
        name = dist.metadata["Name"] or "(sin nombre)"
        if name.lower() in {"nexora-core", "nexora-api"}:
            continue
        text = _license_text(dist)
        if not text.strip():
            missing.append(name)
            continue
        inspected += 1
        upper = text.upper()
        for token in denied:
            if token in upper:
                matches.append((name, dist.version, token))

    if missing:
        print("Distribuciones sin metadatos de licencia:", file=sys.stderr)
        for name in missing:
            print(f"  - {name}", file=sys.stderr)
    if matches:
        print("Licencias bloqueadas detectadas:", file=sys.stderr)
        for name, version, token in matches:
            print(f"  - {name} {version}: coincide con '{token}'", file=sys.stderr)
    if matches or (missing and not args.allow_missing_metadata):
        return 1

    print(f"OK: {inspected} distribuciones revisadas; ninguna licencia bloqueada.")
    if missing:
        print(
            f"ADVERTENCIA: {len(missing)} distribuciones sin metadatos "
            "(permitidas por --allow-missing-metadata).",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
