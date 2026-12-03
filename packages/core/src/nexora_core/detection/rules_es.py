"""Reglas españolas: fechas, importes, identificadores, contacto y domicilio.

Las reglas son conservadoras: si un identificador no supera su dígito de control
no se propone. Cada coincidencia conserva su rango exacto para poder sustituirla
sin tocar el resto del párrafo.
"""

from __future__ import annotations

import datetime as dt
import re

from nexora_core.deadline import Deadline
from nexora_core.detection.fusion import Candidate, make_candidate
from nexora_core.docx.structure import DocumentStructure, ParagraphInfo

_MONTHS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "setiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
_NIF_PATTERN = re.compile(r"\b\d{8}[A-HJ-NP-TV-Z]\b")
_NIE_PATTERN = re.compile(r"\b[XYZ]\d{7}[A-HJ-NP-TV-Z]\b")
_CIF_PATTERN = re.compile(r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b")
_IBAN_PATTERN = re.compile(r"\bES\d{2}(?:[ ]?\d{4}){5}\b")
_DATE_PATTERN = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
_TEXT_DATE_PATTERN = re.compile(
    r"\b\d{1,2}\s+de\s+(?:" + "|".join(_MONTHS) + r")\s+(?:de\s+)?\d{4}\b",
    re.IGNORECASE,
)
_AMOUNT_SUFFIX_PATTERN = re.compile(
    r"(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?\s*(?:€|EUR|euros?)(?=\s|$|[.,;:])",
    re.IGNORECASE,
)
_AMOUNT_PREFIX_PATTERN = re.compile(
    r"(?:€|EUR)\s*(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?(?![\d.,])",
    re.IGNORECASE,
)
_PHONE_PATTERN = re.compile(
    r"(?<![\d+])(?:\+34[\s.-]?)?(?:6\d{2}|7\d{2}|9\d{2})(?:[\s.-]?\d){6}(?!\d)"
)
_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_POSTAL_PATTERN = re.compile(r"\b(?:CP|C\.P\.|Código Postal)\s*:?\s*(\d{5})(?!\d)", re.IGNORECASE)
_ADDRESS_PATTERN = re.compile(
    r"\b(?:Calle|C/|Avenida|Avda\.?|Plaza|Paseo|Camino|Ronda|Travesía)\s+"
    r"[^\n,;]{3,80}?\d+[^\n,;]{0,40}",
    re.IGNORECASE,
)
_NIF_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
_CIF_LETTERS = "JABCDEFGHI"


def detect_rules(
    structure: DocumentStructure,
    *,
    deadline: Deadline | None = None,
) -> tuple[Candidate, ...]:
    """Aplica las reglas ES a todos los párrafos y devuelve candidatos."""
    found: list[Candidate] = []
    for paragraph in structure.all_paragraphs:
        if deadline is not None:
            deadline.check()
        found.extend(_identifiers(paragraph))
        found.extend(_dates(paragraph))
        found.extend(_amounts(paragraph))
        found.extend(_contacts(paragraph))
        found.extend(_address(paragraph))
    return tuple(found)


def is_valid_nif(value: str) -> bool:
    if not _NIF_PATTERN.fullmatch(value):
        return False
    return _NIF_LETTERS[int(value[:8]) % 23] == value[8]


def is_valid_nie(value: str) -> bool:
    if not _NIE_PATTERN.fullmatch(value):
        return False
    prefix = {"X": "0", "Y": "1", "Z": "2"}[value[0]]
    return _NIF_LETTERS[int(prefix + value[1:8]) % 23] == value[8]


def is_valid_cif(value: str) -> bool:
    if not _CIF_PATTERN.fullmatch(value):
        return False
    digits = value[1:8]
    total = 0
    for position, char in enumerate(digits):
        number = int(char)
        if position % 2 == 0:
            doubled = number * 2
            total += doubled // 10 + doubled % 10
        else:
            total += number
    control = (10 - total % 10) % 10
    expected = str(control)
    if value[0] in "ABEH":
        return value[8] == expected
    if value[0] in "PQSNW":
        return value[8] == _CIF_LETTERS[control]
    return value[8] in {expected, _CIF_LETTERS[control]}


def is_valid_iban(value: str) -> bool:
    compact = value.replace(" ", "").upper()
    if not re.fullmatch(r"ES\d{22}", compact):
        return False
    rearranged = compact[4:] + compact[:4]
    remainder = 0
    for char in rearranged:
        if char.isdigit():
            remainder = (remainder * 10 + int(char)) % 97
        else:
            remainder = (remainder * 100 + ord(char) - 55) % 97
    return remainder == 1


def _identifiers(paragraph: ParagraphInfo) -> list[Candidate]:
    candidates: list[Candidate] = []
    for match in _NIF_PATTERN.finditer(paragraph.text):
        if is_valid_nif(match.group()):
            candidates.append(_candidate(paragraph, match, "nif", "NIF", 0.9))
    for match in _NIE_PATTERN.finditer(paragraph.text):
        if is_valid_nie(match.group()):
            candidates.append(_candidate(paragraph, match, "nie", "NIE", 0.9))
    for match in _CIF_PATTERN.finditer(paragraph.text):
        if is_valid_cif(match.group()):
            candidates.append(_candidate(paragraph, match, "cif", "CIF", 0.9))
    for match in _IBAN_PATTERN.finditer(paragraph.text):
        if is_valid_iban(match.group()):
            candidates.append(_candidate(paragraph, match, "iban", "IBAN", 0.9))
    return candidates


def _dates(paragraph: ParagraphInfo) -> list[Candidate]:
    candidates: list[Candidate] = []
    for match in _DATE_PATTERN.finditer(paragraph.text):
        if _valid_numeric_date(match.group()):
            candidates.append(_candidate(paragraph, match, "date", "Fecha", 0.75))
    for match in _TEXT_DATE_PATTERN.finditer(paragraph.text):
        candidates.append(_candidate(paragraph, match, "date", "Fecha", 0.8))
    return candidates


def _amounts(paragraph: ParagraphInfo) -> list[Candidate]:
    candidates: list[Candidate] = []
    for pattern in (_AMOUNT_SUFFIX_PATTERN, _AMOUNT_PREFIX_PATTERN):
        for match in pattern.finditer(paragraph.text):
            candidates.append(_candidate(paragraph, match, "amount", "Importe", 0.8))
    return candidates


def _contacts(paragraph: ParagraphInfo) -> list[Candidate]:
    candidates: list[Candidate] = []
    for match in _EMAIL_PATTERN.finditer(paragraph.text):
        candidates.append(_candidate(paragraph, match, "email", "Correo", 0.9))
    for match in _PHONE_PATTERN.finditer(paragraph.text):
        digits = re.sub(r"\D", "", match.group())
        if digits.startswith("34") and len(digits) == 11:
            digits = digits[2:]
        if len(digits) == 9 and digits[0] in "679":
            candidates.append(_candidate(paragraph, match, "phone", "Teléfono", 0.75))
    for match in _POSTAL_PATTERN.finditer(paragraph.text):
        if _valid_postal(match.group(1)):
            candidates.append(
                _candidate(
                    paragraph,
                    match,
                    "postal_code",
                    "Código postal",
                    0.85,
                    group=1,
                )
            )
    return candidates


def _address(paragraph: ParagraphInfo) -> list[Candidate]:
    return [
        _candidate(paragraph, match, "address", "Dirección", 0.6)
        for match in _ADDRESS_PATTERN.finditer(paragraph.text)
    ]


def _candidate(
    paragraph: ParagraphInfo,
    match: re.Match[str],
    kind: str,
    label: str,
    confidence: float,
    *,
    group: int = 0,
) -> Candidate:
    start, end = match.span(group)
    return make_candidate(
        paragraph,
        start,
        end,
        kind=kind,
        label=label,
        layer="rules",
        confidence=confidence,
    )


def _valid_numeric_date(value: str) -> bool:
    parts = re.split(r"[/-]", value)
    if len(parts) != 3:
        return False
    day, month, year = (int(part) for part in parts)
    if year < 100:
        year += 2000
    try:
        dt.date(year, month, day)
    except ValueError:
        return False
    return True


def _valid_postal(value: str) -> bool:
    return len(value) == 5 and value.isdigit() and "01000" <= value <= "52999"


__all__ = [
    "detect_rules",
    "is_valid_cif",
    "is_valid_iban",
    "is_valid_nie",
    "is_valid_nif",
]
