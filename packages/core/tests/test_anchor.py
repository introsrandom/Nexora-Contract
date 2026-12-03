from __future__ import annotations

import pytest
from _docx_builders import build_docx

from nexora_core.docx.anchor import (
    Anchor,
    build_anchor,
    paragraph_hash,
    resolve_anchor,
)
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.errors import ErrorCode, NexoraError


def _structure(paragraphs: list[str]):
    return read_structure(DocxPackage.from_bytes(build_docx(paragraphs)))


def test_build_and_resolve_exact() -> None:
    structure = _structure(["El plazo es de 30 días."])
    paragraph = structure.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + len("30 días"))

    assert anchor.quote == "30 días"
    assert anchor.part == "word/document.xml"
    assert anchor.prefix
    assert anchor.paragraph_hash == paragraph_hash(paragraph.text)

    resolution = resolve_anchor(anchor, structure)
    assert resolution.status == "exact"
    assert resolution.span == (start, start + 7)
    assert resolution.require_usable() == (paragraph, (start, start + 7))


def test_relocates_within_the_same_paragraph() -> None:
    original = _structure(["El plazo es de 30 días."])
    paragraph = original.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)

    moved = _structure(["Plazo: el plazo es de 30 días desde hoy."])
    resolution = resolve_anchor(anchor, moved)
    assert resolution.status == "relocated"
    assert resolution.span is not None
    assert moved.paragraphs[0].text[resolution.span[0] : resolution.span[1]] == "30 días"


def test_ambiguous_within_the_same_paragraph() -> None:
    original = _structure(["El plazo es de 30 días."])
    paragraph = original.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)

    repeated = _structure(["Hoy: el plazo es de 30 días y otros 30 días."])
    resolution = resolve_anchor(anchor, repeated)
    assert resolution.status == "ambiguous"
    with pytest.raises(NexoraError) as caught:
        resolution.require_usable()
    assert caught.value.code is ErrorCode.ANCHOR_AMBIGUOUS


def test_relocates_to_another_paragraph() -> None:
    original = _structure(["El plazo es de 30 días.", "Otra línea."])
    paragraph = original.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)

    moved = _structure(["Texto distinto.", "El plazo es de 30 días."])
    resolution = resolve_anchor(anchor, moved)
    assert resolution.status == "relocated"
    assert resolution.paragraph is moved.paragraphs[1]


def test_hash_resolves_a_global_ambiguity() -> None:
    original = _structure(["Relleno.", "El plazo es de 30 días."])
    paragraph = original.paragraphs[1]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)

    moved = _structure(
        [
            "Prefacio con 30 días de margen.",
            "Relleno.",
            "El plazo es de 30 días.",
        ]
    )
    resolution = resolve_anchor(anchor, moved)
    assert resolution.status == "relocated"
    assert resolution.paragraph is moved.paragraphs[2]
    assert "hash" in resolution.detail


def test_missing_quote() -> None:
    original = _structure(["El plazo es de 30 días."])
    paragraph = original.paragraphs[0]
    start = paragraph.text.index("30 días")
    anchor = build_anchor(paragraph, start, start + 7)

    resolution = resolve_anchor(anchor, _structure(["Nada que ver."]))
    assert resolution.status == "missing"
    with pytest.raises(NexoraError) as caught:
        resolution.require_usable()
    assert caught.value.code is ErrorCode.ANCHOR_INVALID


def test_invalid_anchors() -> None:
    structure = _structure(["Hola"])
    paragraph = structure.paragraphs[0]

    empty = Anchor(
        part=paragraph.part,
        xpath=paragraph.xpath,
        char_span=(0, 4),
        quote="",
        paragraph_hash=paragraph_hash(paragraph.text),
    )
    assert resolve_anchor(empty, structure).status == "invalid"

    bad_range = Anchor(
        part=paragraph.part,
        xpath=paragraph.xpath,
        char_span=(3, 1),
        quote="Hola",
        paragraph_hash=paragraph_hash(paragraph.text),
    )
    assert resolve_anchor(bad_range, structure).status == "invalid"

    with pytest.raises(NexoraError):
        build_anchor(paragraph, 0, 99)


def test_anchor_dict_roundtrip() -> None:
    structure = _structure(["El plazo es de 30 días."])
    paragraph = structure.paragraphs[0]
    anchor = build_anchor(paragraph, 0, 8)
    restored = Anchor.from_dict(anchor.to_dict())
    assert restored == anchor

    with pytest.raises(NexoraError) as caught:
        Anchor.from_dict({"char_span": [1]})
    assert caught.value.code is ErrorCode.ANCHOR_INVALID

    with pytest.raises(NexoraError):
        Anchor.from_dict({"char_span": ["a", "b"]})


def test_paragraph_hash_ignores_extra_whitespace() -> None:
    assert paragraph_hash("  Hola   mundo ") == paragraph_hash("Hola mundo")
