from __future__ import annotations

from _docx_builders import build_docx

from nexora_core.docx.clauses import (
    ClauseLimits,
    iter_clause_paragraphs,
    segment_clauses,
)
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure


def _structure(paragraphs, **kwargs):
    return read_structure(DocxPackage.from_bytes(build_docx(paragraphs, **kwargs)))


def test_segments_by_heading_style() -> None:
    structure = _structure(
        [
            {"text": "CLÁUSULA PRIMERA", "style": "Heading 1"},
            "El objeto del contrato es la prestación de servicios.",
            {"text": "CLÁUSULA SEGUNDA", "style": "Heading 1"},
            "La duración será de doce meses desde la firma.",
        ]
    )
    result = segment_clauses(structure)
    assert len(result.clauses) == 2
    assert result.clauses[0].basis == "style"
    assert result.clauses[0].confidence == 0.9
    assert "objeto" in result.clauses[0].text
    assert result.clauses[1].start_paragraph == 2


def test_segments_by_numbering() -> None:
    structure = _structure(
        [
            {"text": "1. OBJETO", "numbered": True},
            "Texto suficientemente largo para formar una cláusula.",
            {"text": "2. DURACIÓN", "numbered": True},
            "Otro texto suficientemente largo para la segunda cláusula.",
        ]
    )
    result = segment_clauses(structure)
    assert len(result.clauses) == 2
    assert result.clauses[0].basis == "numbering"
    assert result.clauses[0].confidence == 0.8


def test_segments_by_uppercase() -> None:
    structure = _structure(
        [
            "CLÁUSULA PRIMERA",
            "Texto en minúsculas que pertenece al cuerpo de la cláusula.",
        ]
    )
    result = segment_clauses(structure)
    assert len(result.clauses) == 1
    assert result.clauses[0].basis == "uppercase"
    assert result.clauses[0].confidence == 0.6


def test_falls_back_to_a_single_clause() -> None:
    structure = _structure(["Texto sin títulos ni numeración.", "Segundo párrafo normal."])
    result = segment_clauses(structure)
    assert len(result.clauses) == 1
    assert result.clauses[0].basis == "fallback"
    assert result.clauses[0].confidence == 0.3
    assert result.limitations


def test_empty_document_has_no_clauses() -> None:
    structure = _structure([])
    result = segment_clauses(structure)
    assert result.clauses == ()
    assert result.limitations


def test_splits_oversized_clauses_with_custom_limit() -> None:
    long_text = "palabra " * 40
    structure = _structure([{"text": "TÍTULO", "style": "Heading 1"}, long_text])
    result = segment_clauses(structure, limits=ClauseLimits(max_clause_chars=60))
    assert len(result.clauses) > 1
    assert any("+split" in clause.basis for clause in result.clauses)
    assert all(len(clause.text) <= 60 for clause in result.clauses)


def test_limits_number_of_clauses() -> None:
    structure = _structure(
        [
            {"text": "UNO", "style": "Heading 1"},
            "Texto suficientemente largo para la primera cláusula.",
            {"text": "DOS", "style": "Heading 1"},
            "Texto suficientemente largo para la segunda cláusula.",
        ]
    )
    result = segment_clauses(structure, limits=ClauseLimits(max_clauses=1))
    assert len(result.clauses) == 1
    assert result.limitations


def test_iter_clause_paragraphs_returns_body_paragraphs() -> None:
    structure = _structure(
        [
            {"text": "UNO", "style": "Heading 1"},
            "Cuerpo de la cláusula con longitud suficiente.",
        ]
    )
    clause = segment_clauses(structure).clauses[0]
    paragraphs = list(iter_clause_paragraphs(structure, clause))
    assert [paragraph.text for paragraph in paragraphs] == [
        "UNO",
        "Cuerpo de la cláusula con longitud suficiente.",
    ]


def test_can_include_headers() -> None:
    structure = _structure(
        [
            {"text": "UNO", "style": "Heading 1"},
            "Cuerpo de la cláusula con longitud suficiente.",
        ],
        header="CABECERA DEL DOCUMENTO",
    )
    without = segment_clauses(structure)
    with_headers = segment_clauses(structure, include_headers=True)
    assert len(with_headers.clauses) >= len(without.clauses)
    assert "CABECERA DEL DOCUMENTO" in "\n".join(clause.text for clause in with_headers.clauses)


def test_heading_style_matching_is_case_and_accent_insensitive() -> None:
    limits = ClauseLimits()
    assert limits.is_heading_style("Heading 2")
    assert limits.is_heading_style("TÍTULO 1")
    assert limits.is_heading_style("titulo")
    assert not limits.is_heading_style("Normal")
    assert not limits.is_heading_style(None)
