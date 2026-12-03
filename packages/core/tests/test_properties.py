from __future__ import annotations

from _docx_builders import build_docx
from hypothesis import given, settings
from hypothesis import strategies as st

from nexora_core.docx.anchor import build_anchor, resolve_anchor
from nexora_core.docx.package import DocxPackage
from nexora_core.docx.structure import read_structure
from nexora_core.docx.text_map import normalize_text, read_paragraph, replace_range

# Solo categorías asignadas y seguras para XML 1.0 (sin controles ni no-caracteres).
_TEXT = st.text(
    min_size=1,
    max_size=40,
    alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd", "Zs", "Po", "Pd")),
)


@st.composite
def text_and_span(draw):
    text = draw(_TEXT)
    start = draw(st.integers(min_value=0, max_value=len(text) - 1))
    end = draw(st.integers(min_value=start + 1, max_value=len(text)))
    replacement = draw(_TEXT)
    return text, start, end, replacement


@settings(max_examples=30, deadline=None)
@given(text_and_span())
def test_replace_range_matches_python_slicing(case) -> None:
    text, start, end, replacement = case
    structure = read_structure(DocxPackage.from_bytes(build_docx([text])))
    element = structure.paragraphs[0].element
    mapped = read_paragraph(element)
    replace_range(mapped, start, end, replacement)
    assert read_paragraph(element).text == text[:start] + replacement + text[end:]


@settings(max_examples=30, deadline=None)
@given(text_and_span())
def test_anchor_resolves_exactly_for_any_span(case) -> None:
    text, start, end, _replacement = case
    structure = read_structure(DocxPackage.from_bytes(build_docx([text])))
    paragraph = structure.paragraphs[0]
    anchor = build_anchor(paragraph, start, end)
    resolution = resolve_anchor(anchor, structure)
    assert resolution.status == "exact"
    assert resolution.span == (start, end)


@settings(max_examples=50)
@given(_TEXT)
def test_normalize_text_is_idempotent(text: str) -> None:
    once = normalize_text(text)
    assert normalize_text(once) == once
