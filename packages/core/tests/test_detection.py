from __future__ import annotations

import pytest
from _docx_builders import add_content_control, build_docx

from nexora_core.deadline import Deadline
from nexora_core.detection.fusion import confidence_level, fuse, make_candidate
from nexora_core.detection.rules_es import (
    detect_rules,
    is_valid_cif,
    is_valid_iban,
    is_valid_nie,
    is_valid_nif,
)
from nexora_core.detection.structural import detect_structural
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import Limits


def _structure(paragraphs, **kwargs):
    return read_structure(DocxPackage.from_bytes(build_docx(paragraphs, **kwargs)))


def test_detects_placeholders_and_blanks() -> None:
    structure = _structure(["Estimado {{NOMBRE}}, firme antes del ______."])
    candidates = detect_structural(structure)
    kinds = {(candidate.kind, candidate.text) for candidate in candidates}
    assert ("placeholder", "{{NOMBRE}}") in kinds
    assert ("blank", "______") in kinds
    placeholder = next(candidate for candidate in candidates if candidate.kind == "placeholder")
    assert placeholder.label == "NOMBRE"
    assert placeholder.layer == "structural"


def test_detects_alternate_placeholder_syntax() -> None:
    structure = _structure(["Fecha: [[FECHA]]"])
    candidates = detect_structural(structure)
    assert any(
        candidate.kind == "placeholder" and candidate.label == "FECHA" for candidate in candidates
    )


def test_detects_content_controls() -> None:
    data = add_content_control(build_docx(["Antes"]), "ACME S.L.", "Cliente")
    structure = read_structure(DocxPackage.from_bytes(data))
    candidates = detect_structural(structure)
    control = next(candidate for candidate in candidates if candidate.kind == "content_control")
    assert control.label == "Cliente"
    assert control.text == "ACME S.L."
    assert control.confidence == 0.8


def test_detects_mergefields() -> None:
    structure = _structure([{"text": "ACME", "mergefield": "Cliente"}])
    candidates = detect_structural(structure)
    field = next(candidate for candidate in candidates if candidate.kind == "mergefield")
    assert field.label == "Cliente"
    assert field.text == "ACME"
    assert field.confidence == 0.7


def test_rules_detect_spanish_identifiers() -> None:
    structure = _structure(
        [
            "NIF: 12345678Z",
            "NIE: X1234567L",
            "CIF: A58818501",
            "IBAN: ES91 2100 0418 4502 0005 1332",
        ]
    )
    candidates = detect_rules(structure)
    kinds = {candidate.kind for candidate in candidates}
    assert {"nif", "nie", "cif", "iban"} <= kinds


def test_rules_detect_dates_amounts_and_contacts() -> None:
    structure = _structure(
        [
            "Firmado el 15/03/2026 y revisado el 1 de enero de 2027.",
            "Importe total: 1.000,50 € y una fianza de 250 euros.",
            "Teléfono 612 345 678, correo persona@example.com.",
            "Domicilio en Calle Mayor 10, CP 28001.",
        ]
    )
    candidates = detect_rules(structure)
    kinds = {candidate.kind for candidate in candidates}
    assert {"date", "amount", "phone", "email", "address", "postal_code"} <= kinds
    postal = next(candidate for candidate in candidates if candidate.kind == "postal_code")
    assert postal.text == "28001"


def test_rules_reject_invalid_identifiers() -> None:
    structure = _structure(
        [
            "NIF inválido 12345678A",
            "IBAN inválido ES00 0000 0000 0000 0000 0000",
            "Fecha imposible 32/13/2020",
            "Fecha imposible 31/02/2026",
            "Teléfono inválido 123456789",
            "CP inválido CP 99999",
        ]
    )
    kinds = {candidate.kind for candidate in detect_rules(structure)}
    assert "nif" not in kinds
    assert "iban" not in kinds
    assert "date" not in kinds
    assert "phone" not in kinds
    assert "postal_code" not in kinds


def test_identifier_validators() -> None:
    assert is_valid_nif("12345678Z")
    assert not is_valid_nif("12345678A")
    assert not is_valid_nif("1234")
    assert is_valid_nie("X1234567L")
    assert not is_valid_nie("X1234567A")
    assert is_valid_cif("A58818501")
    assert is_valid_cif("P1234567D")
    assert not is_valid_cif("A58818502")
    assert is_valid_iban("ES91 2100 0418 4502 0005 1332")
    assert not is_valid_iban("ES00 0000 0000 0000 0000 0000")
    assert not is_valid_iban("FR76 3000")


def test_fusion_keeps_structural_over_rules_on_overlap() -> None:
    structure = _structure(["Contacto: {{a@b.com}}"])
    structural = detect_structural(structure)
    rules = detect_rules(structure)
    fused = fuse(structural, rules)
    emails = [candidate for candidate in fused if candidate.kind in {"placeholder", "email"}]
    assert len(emails) == 1
    assert emails[0].kind == "placeholder"


def test_fusion_deduplicates_and_keeps_non_overlapping() -> None:
    structure = _structure(["NIF 12345678Z y correo persona@example.com"])
    rules = detect_rules(structure)
    fused = fuse(rules, rules)
    assert len(fused) == len({candidate.field_id for candidate in fused})
    assert {candidate.kind for candidate in fused} == {"nif", "email"}
    assert [candidate.start for candidate in fused] == sorted(
        candidate.start for candidate in fused
    )


def test_confidence_levels_and_clamping() -> None:
    assert confidence_level(0.9) == "high"
    assert confidence_level(0.7) == "medium"
    assert confidence_level(0.4) == "low"

    structure = _structure(["Hola"])
    candidate = make_candidate(
        structure.paragraphs[0],
        0,
        4,
        kind="test",
        label="",
        layer="rules",
        confidence=2.0,
    )
    assert candidate.confidence == 1.0
    assert candidate.label == "test"
    payload = candidate.to_dict()
    assert payload["level"] == "high"
    assert payload["anchor"]["quote"] == "Hola"


def test_no_candidates_in_plain_text() -> None:
    structure = _structure(["Un texto normal sin datos relevantes."])
    assert detect_structural(structure) == ()
    assert detect_rules(structure) == ()
    assert fuse((), ()) == ()


@pytest.mark.parametrize("text", ["", "   ", "sin datos"])
def test_empty_or_plain_paragraphs_are_safe(text: str) -> None:
    structure = _structure([text] if text else [])
    assert isinstance(detect_structural(structure), tuple)
    assert isinstance(detect_rules(structure), tuple)


def test_fusion_truncates_to_max_fields() -> None:
    structure = _structure(["Datos {{A}}, {{B}}, {{C}} y {{D}}."])
    limitations: list[str] = []
    fused = fuse(
        detect_structural(structure),
        limits=Limits(max_fields=2),
        limitations=limitations,
    )
    assert len(fused) == 2
    assert any("truncaron" in limitation for limitation in limitations)


def test_deadline_raises_timeout_when_exceeded() -> None:
    ticks = iter([0.0, 0.0, 5.0])
    deadline = Deadline(1.0, clock=lambda: next(ticks))
    deadline.check()
    with pytest.raises(NexoraError) as caught:
        deadline.check()
    assert caught.value.code is ErrorCode.TIMEOUT


def test_detection_respects_deadline() -> None:
    structure = _structure(["Datos {{A}}."])
    ticks = iter([0.0, 5.0])
    deadline = Deadline(1.0, clock=lambda: next(ticks))
    with pytest.raises(NexoraError) as caught:
        detect_structural(structure, deadline=deadline)
    assert caught.value.code is ErrorCode.TIMEOUT
