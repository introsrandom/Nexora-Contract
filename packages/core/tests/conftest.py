from __future__ import annotations

import contextlib
import os
from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _cleanup_read_only_files(tmp_path: Path) -> Iterator[None]:
    """Los originales son de solo lectura; hay que restaurar permisos al limpiar."""
    yield
    for path in tmp_path.rglob("*"):
        if path.is_file():
            with contextlib.suppress(OSError):
                path.chmod(0o666)
    if os.name == "nt":  # pragma: no cover - específico de Windows
        for path in tmp_path.rglob("*"):
            if path.is_dir():
                with contextlib.suppress(OSError):
                    path.chmod(0o777)
