"""CLI offline: `analyze` y `generate`.

No usa red ni servicios externos. La salida JSON es estable (claves ordenadas)
para que pueda compararse en tests y golden files.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
import zlib
from pathlib import Path
from typing import Any

from nexora_core import ENGINE_VERSION
from nexora_core.deadline import Deadline
from nexora_core.detection.fusion import fuse
from nexora_core.detection.rules_es import detect_rules
from nexora_core.detection.structural import detect_structural
from nexora_core.docx.clauses import segment_clauses
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.errors import NexoraError
from nexora_core.generation.diff import diff_payload
from nexora_core.generation.engine import Substitution, generate
from nexora_core.io_safety import read_file_bounded
from nexora_core.limits import DEFAULT_LIMITS
from nexora_core.validation.file_guard import validate_docx
from nexora_core.validation.ooxml_guard import inspect_package

_EXIT_ERROR = 2
_EXIT_IO = 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexora-core",
        description="Análisis y generación de contratos DOCX sin red.",
    )
    parser.add_argument("--version", action="version", version=ENGINE_VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="Analiza un DOCX y emite JSON.")
    analyze.add_argument("document", type=Path)

    generate_parser = subparsers.add_parser(
        "generate", help="Aplica sustituciones confirmadas y escribe un DOCX nuevo."
    )
    generate_parser.add_argument("document", type=Path)
    generate_parser.add_argument("changes", type=Path, help="JSON con las sustituciones.")
    generate_parser.add_argument("--output", type=Path, required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "analyze":
            payload = _analyze(args.document)
        else:
            payload = _generate(args.document, args.changes, args.output)
    except NexoraError as error:
        _emit(
            {
                "error": {
                    "code": str(error.code),
                    "title": error.title,
                    "detail": error.detail,
                }
            },
            stream=sys.stderr,
        )
        return _EXIT_ERROR
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError):
        _emit(
            {
                "error": {
                    "code": "INVALID_FILE",
                    "title": "Archivo no válido",
                    "detail": "El documento está dañado o no es un ZIP válido.",
                }
            },
            stream=sys.stderr,
        )
        return _EXIT_ERROR
    except (OSError, ValueError, json.JSONDecodeError) as error:
        _emit({"error": {"code": "INVALID_INPUT", "detail": str(error)}}, stream=sys.stderr)
        return _EXIT_IO
    except Exception:
        _emit(
            {
                "error": {
                    "code": "INTERNAL_ERROR",
                    "detail": "Se produjo un error interno al procesar el documento.",
                }
            },
            stream=sys.stderr,
        )
        return _EXIT_ERROR

    _emit(payload)
    return 0


def _analyze(path: Path) -> dict[str, Any]:
    data = read_file_bounded(path)
    report = validate_docx(path.name, data)
    package_report = inspect_package(data)
    package = DocxPackage.from_bytes(data, source=path)
    package.ensure_editable()
    deadline = Deadline(DEFAULT_LIMITS.analysis_timeout_seconds)
    structure = read_structure(package, deadline=deadline)
    clauses = segment_clauses(structure, deadline=deadline)
    detection_limitations: list[str] = []
    fields = fuse(
        detect_structural(structure, deadline=deadline),
        detect_rules(structure, deadline=deadline),
        limits=DEFAULT_LIMITS,
        limitations=detection_limitations,
        deadline=deadline,
    )

    limitations = sorted(
        {
            *structure.limitations,
            *package_report.limitations,
            *clauses.limitations,
            *detection_limitations,
        }
    )

    return {
        "engine_version": ENGINE_VERSION,
        "file": {
            "suffix": report.suffix,
            "size": report.size,
            "sha256": report.sha256,
        },
        "structure": {
            "paragraphs": len(structure.paragraphs),
            "tables": len(structure.tables),
            "sections": len(structure.sections),
            "headers": len(structure.headers),
            "footers": len(structure.footers),
            "has_numbering": structure.has_numbering,
        },
        "clauses": [
            {
                "index": clause.index,
                "title": clause.title,
                "text": clause.text,
                "start_paragraph": clause.start_paragraph,
                "end_paragraph": clause.end_paragraph,
                "basis": clause.basis,
                "confidence": round(clause.confidence, 4),
            }
            for clause in clauses.clauses
        ],
        "fields": [candidate.to_dict() for candidate in fields],
        "limitations": limitations,
    }


def _generate(document: Path, changes: Path, output: Path) -> dict[str, Any]:
    data = read_file_bounded(document)
    validate_docx(document.name, data)
    inspect_package(data)
    package = DocxPackage.from_bytes(data, source=document)

    raw = json.loads(changes.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("substitutions"), list):
        raise ValueError("El JSON debe contener una lista 'substitutions'.")
    substitutions = [
        Substitution.from_dict(item) for item in raw["substitutions"] if isinstance(item, dict)
    ]

    result = generate(package, substitutions, output)
    payload = result.to_dict()
    payload["diff"] = diff_payload(result)
    return payload


def _emit(payload: dict[str, Any], *, stream: Any = None) -> None:
    target = stream or sys.stdout
    target.write(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    target.write("\n")


if __name__ == "__main__":  # pragma: no cover - entrada de proceso
    raise SystemExit(main())


__all__ = ["build_parser", "main"]
