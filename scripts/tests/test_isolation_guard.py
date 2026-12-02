from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "verify_isolation.py"


def _run(target: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_guard_accepts_the_real_core() -> None:
    result = _run(ROOT / "packages" / "core" / "src")

    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_guard_rejects_web_and_network_imports(tmp_path: Path) -> None:
    package = tmp_path / "nexora_core"
    package.mkdir()
    (package / "__init__.py").write_text(
        "import fastapi\nfrom urllib.request import urlopen\n",
        encoding="utf-8",
    )

    result = _run(tmp_path)

    assert result.returncode == 1
    assert "import prohibido 'fastapi'" in result.stderr
    assert "import prohibido 'urllib.request'" in result.stderr


def test_guard_reports_missing_root(tmp_path: Path) -> None:
    result = _run(tmp_path / "no-existe")

    assert result.returncode == 2
    assert "no existe" in result.stderr
