#!/usr/bin/env python
"""Verifica que `nexora_core` siga siendo independiente de la web y la infraestructura.

Falla si el núcleo importa FastAPI, Starlette, SQLAlchemy, clientes HTTP, sockets
o la propia API. Es una puerta de CI, no una convención verbal.
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

FORBIDDEN_TOP_LEVEL = frozenset(
    {
        "fastapi",
        "starlette",
        "uvicorn",
        "sqlalchemy",
        "alembic",
        "httpx",
        "httpx2",
        "requests",
        "aiohttp",
        "urllib3",
        "socket",
        "nexora_api",
    }
)
FORBIDDEN_PREFIXES = ("urllib.request", "http.client", "urllib.error")


def _imports(tree: ast.AST) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append((node.lineno, node.module))
    return found


def _violates(module: str) -> bool:
    top = module.split(".", 1)[0]
    return top in FORBIDDEN_TOP_LEVEL or any(
        module == prefix or module.startswith(prefix + ".") for prefix in FORBIDDEN_PREFIXES
    )


def check_root(root: Path) -> list[str]:
    violations: list[str] = []
    for path in sorted(root.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            violations.append(f"{path}: no se pudo analizar ({exc.msg})")
            continue
        for line, module in _imports(tree):
            if _violates(module):
                relative = path.relative_to(root) if path.is_relative_to(root) else path
                violations.append(f"{relative}:{line}: import prohibido '{module}'")
    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("packages/core/src"),
        help="Directorio raíz del núcleo (por defecto: packages/core/src)",
    )
    args = parser.parse_args(argv)

    if not args.root.is_dir():
        print(f"ERROR: no existe el directorio {args.root}", file=sys.stderr)
        return 2

    violations = check_root(args.root.resolve())
    if violations:
        print("Aislamiento del núcleo ROMPIDO:", file=sys.stderr)
        for violation in violations:
            print(f"  - {violation}", file=sys.stderr)
        return 1

    print(f"OK: {args.root} no importa capas prohibidas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
