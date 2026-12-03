from __future__ import annotations

import json
from pathlib import Path

from _docx_builders import build_docx

from nexora_core.cli import build_parser, main
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure


def _write_docx(path: Path, paragraphs) -> Path:
    path.write_bytes(build_docx(paragraphs))
    return path


def test_analyze_emits_stable_json(tmp_path: Path, capsys) -> None:
    document = _write_docx(
        tmp_path / "contrato.docx",
        ["Estimado {{NOMBRE}}, con NIF 12345678Z."],
    )

    assert main(["analyze", str(document)]) == 0
    first = capsys.readouterr().out
    assert main(["analyze", str(document)]) == 0
    second = capsys.readouterr().out
    assert first == second

    payload = json.loads(first)
    assert payload["engine_version"]
    assert payload["file"]["sha256"]
    assert payload["structure"]["paragraphs"] == 1
    kinds = {field["kind"] for field in payload["fields"]}
    assert {"placeholder", "nif"} <= kinds
    assert payload["clauses"]


def test_generate_end_to_end(tmp_path: Path, capsys) -> None:
    document = _write_docx(
        tmp_path / "contrato.docx",
        ["El plazo vence el 30/06/2026."],
    )
    assert main(["analyze", str(document)]) == 0
    analysis = json.loads(capsys.readouterr().out)
    field = analysis["fields"][0]
    assert field["text"] == "30/06/2026"

    changes = tmp_path / "cambios.json"
    changes.write_text(
        json.dumps(
            {
                "substitutions": [
                    {
                        "field_id": field["field_id"],
                        "anchor": field["anchor"],
                        "value": "30/06/2027",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "salida.docx"

    assert main(["generate", str(document), str(changes), "--output", str(output)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["applied"][0]["after"] == "30/06/2027"
    assert payload["diff"]["totals"] == {"applied": 1, "skipped": 0}
    assert output.exists()
    assert read_structure(DocxPackage.open(output)).paragraphs[0].text == (
        "El plazo vence el 30/06/2027."
    )


def test_analyze_reports_domain_errors(tmp_path: Path, capsys) -> None:
    document = tmp_path / "contrato.docx"
    document.write_bytes(build_docx(["Hola"], tracked=True))

    assert main(["analyze", str(document)]) == 2
    error = json.loads(capsys.readouterr().err)
    assert error["error"]["code"] == "TRACKED_CHANGES_PRESENT"


def test_analyze_unsupported_extension(tmp_path: Path, capsys) -> None:
    document = tmp_path / "contrato.pdf"
    document.write_bytes(b"%PDF-1.7")
    assert main(["analyze", str(document)]) == 2
    error = json.loads(capsys.readouterr().err)
    assert error["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_io_errors_are_reported(tmp_path: Path, capsys) -> None:
    assert main(["analyze", str(tmp_path / "no-existe.docx")]) == 3
    error = json.loads(capsys.readouterr().err)
    assert error["error"]["code"] == "INVALID_INPUT"


def test_analyze_rejects_oversized_file_before_reading(tmp_path: Path, capsys) -> None:
    document = tmp_path / "contrato-grande.docx"
    document.write_bytes(b"x" * (25 * 1024 * 1024 + 1))

    assert main(["analyze", str(document)]) == 2
    error = json.loads(capsys.readouterr().err)
    assert error["error"]["code"] == "FILE_TOO_LARGE"


def test_invalid_changes_json(tmp_path: Path, capsys) -> None:
    document = _write_docx(tmp_path / "contrato.docx", ["Hola"])
    changes = tmp_path / "cambios.json"
    changes.write_text("{no es json", encoding="utf-8")
    assert (
        main(
            [
                "generate",
                str(document),
                str(changes),
                "--output",
                str(tmp_path / "salida.docx"),
            ]
        )
        == 3
    )
    assert json.loads(capsys.readouterr().err)["error"]["code"] == "INVALID_INPUT"


def test_changes_without_substitutions_is_invalid(tmp_path: Path, capsys) -> None:
    document = _write_docx(tmp_path / "contrato.docx", ["Hola"])
    changes = tmp_path / "cambios.json"
    changes.write_text('{"otra": []}', encoding="utf-8")
    assert (
        main(
            [
                "generate",
                str(document),
                str(changes),
                "--output",
                str(tmp_path / "salida.docx"),
            ]
        )
        == 3
    )
    assert json.loads(capsys.readouterr().err)["error"]["code"] == "INVALID_INPUT"


def test_parser_requires_a_command() -> None:
    parser = build_parser()
    assert parser.prog == "nexora-core"
    try:
        parser.parse_args([])
    except SystemExit as error:
        assert error.code == 2
    else:  # pragma: no cover - argparse siempre sale
        raise AssertionError("Se esperaba SystemExit")
