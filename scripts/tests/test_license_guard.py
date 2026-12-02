from __future__ import annotations

import importlib.util
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_licenses.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_licenses_guard", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Metadata:
    def __init__(self, name: str, **values: list[str]) -> None:
        self._name = name
        self._values = values

    def __getitem__(self, key: str) -> str:
        if key == "Name":
            return self._name
        raise KeyError(key)

    def get_all(self, key: str) -> list[str] | None:
        return self._values.get(key)


class _Distribution:
    def __init__(
        self,
        name: str,
        *,
        license_text: str | None = None,
        classifiers: Iterable[str] = (),
    ) -> None:
        self.version = "1.0"
        self.metadata = _Metadata(
            name,
            License=[license_text] if license_text else [],
            Classifier=list(classifiers),
        )


def _run(
    module: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    distributions: list[_Distribution],
    argv: list[str] | None = None,
) -> int:
    runtime = cast(Any, module)
    monkeypatch.setattr(runtime.metadata, "distributions", lambda: iter(distributions))
    return int(runtime.main(argv or []))


def test_missing_license_metadata_fails(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load()

    code = _run(module, monkeypatch, [_Distribution("paquete-sin-licencia")])

    captured = capsys.readouterr()
    assert code == 1
    assert "sin metadatos" in captured.err
    assert "paquete-sin-licencia" in captured.err


def test_missing_license_metadata_can_be_allowed(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load()

    code = _run(
        module,
        monkeypatch,
        [_Distribution("paquete-sin-licencia")],
        ["--allow-missing-metadata"],
    )

    captured = capsys.readouterr()
    assert code == 0
    assert "ADVERTENCIA" in captured.err


def test_denied_license_fails(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load()

    code = _run(module, monkeypatch, [_Distribution("copyleft", license_text="AGPL-3.0")])

    captured = capsys.readouterr()
    assert code == 1
    assert "Licencias bloqueadas" in captured.err
    assert "copyleft" in captured.err


def test_clean_license_passes(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load()

    code = _run(module, monkeypatch, [_Distribution("permisiva", license_text="MIT")])

    captured = capsys.readouterr()
    assert code == 0
    assert "OK:" in captured.out
