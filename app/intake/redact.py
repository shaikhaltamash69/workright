"""Local PII redaction for extracted document text.

Known limits: free-text names without a nearby Name/Employee label are not detected.
Pattern matching cannot guarantee detection of misspelled labels, unusual ID formats,
handwritten values, or PII embedded in text the patterns do not recognize. Review the
returned warnings and the redacted text before any later use.
"""
import re
from typing import Dict, List
import unicodedata

from pydantic import BaseModel, Field


_DIGIT_TRANSLATION = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"
)
_KINDS = ("EMIRATES_ID", "PASSPORT", "PHONE", "EMAIL", "IBAN", "CARD", "LABOUR_CARD", "REFERENCE", "DOB", "NAME")
# A pre-2009 full date is treated as possible date of birth, not as a legal threshold.
_DOB_LIKELY_YEAR_MAX = 2008
_ARABIC_PASSPORT_MOJIBAKE = "Ø±Ù‚Ù… Ø§Ù„Ø¬ÙˆØ§Ø²"
_ARABIC_DOB_MOJIBAKE = "ØªØ§Ø±ÙŠØ® Ø§Ù„Ù…ÙŠÙ„Ø§Ø¯"
_ARABIC_NAME_MOJIBAKE = "Ø§Ù„Ø§Ø³Ù…"


class RedactionResult(BaseModel):
    text: str
    counts: Dict[str, int] = Field(default_factory=dict)
    mapping: Dict[str, str] = Field(default_factory=dict, repr=False, exclude=True)


def normalise_digits(text: str) -> str:
    """Convert Arabic-Indic and Persian digits to ASCII digits."""
    return text.translate(_DIGIT_TRANSLATION)


def normalise_text(text: str) -> str:
    """Apply compatibility normalization before digit normalization/redaction."""
    return normalise_digits(unicodedata.normalize("NFKC", text))


def _luhn_valid(value: str) -> bool:
    digits = [int(char) for char in value if char.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def _likely_dob(value: str) -> bool:
    years = [int(part) for part in re.findall(r"\d{4}", value)]
    return bool(years and min(years) <= _DOB_LIKELY_YEAR_MAX)


def _not_zero_date(value: str) -> bool:
    return any(char.isdigit() and char != "0" for char in value)


_KNOWN_LABEL_WORDS = (
    "nationality", "passport", "date of birth", "telephone", "phone", "emirate",
    "e-mail", "email", "title", "academic", "qualification", "occupation", "address",
)


def _looks_like_label_row(value: str) -> bool:
    normalized = value.casefold()
    return sum(normalized.count(label) for label in _KNOWN_LABEL_WORDS) >= 2


def _candidates(text: str, *, layout: str = "generic"):
    found = []

    def add(pattern: str, kind: str, *, flags=re.IGNORECASE, group=0, priority=0, validator=None):
        for match in re.finditer(pattern, text, flags):
            start, end = match.span(group)
            value = match.group(group)
            if start < end and (validator is None or validator(value)):
                found.append((start, end, kind, value, priority))

    add(r"(?<!\d)784[\s-]?\d{4}[\s-]?\d{7}[\s-]?\d(?!\d)", "EMIRATES_ID", priority=100)
    add(r"(?<![A-Z0-9])AE\s?\d{2}(?:[ -]?\d){19}(?!\d)", "IBAN", priority=95)
    add(r"(?<!\w)[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?!\w)", "EMAIL", priority=90)

    passport_label = (
        r"(?<!\w)(?:passport\s*(?:no\.?|number|#)?|رقم\s*الجواز|"
        + re.escape(_ARABIC_PASSPORT_MOJIBAKE)
        + r")(?!\w)\s*[:#\-]?\s*([A-Z]{1,2}[ -]?\d{6,9})"
    )
    add(passport_label, "PASSPORT", group=1, priority=85)
    add(r"(?<!\w)[A-Z]{1,2}\d{7,9}[A-Z]?(?!\w)", "PASSPORT", priority=60)

    dob_label = (
        r"(?<!\w)(?:date\s+of\s+birth|dob|تاريخ\s*الميلاد|"
        + re.escape(_ARABIC_DOB_MOJIBAKE)
        + r")(?!\w)\s*[:#\-]?\s*(\d{1,4}[./-]\d{1,2}[./-]\d{1,4})"
    )
    add(dob_label, "DOB", group=1, priority=80, validator=_not_zero_date)
    date_pattern = r"(?<!\d)(?:\d{4}[./-]\d{1,2}[./-]\d{1,2}|\d{1,2}[./-]\d{1,2}[./-]\d{4})(?!\d)"
    if layout != "mohre_form":
        add(date_pattern, "DOB", priority=55, validator=lambda value: _likely_dob(value) and _not_zero_date(value))

    card_pattern = r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"
    add(card_pattern, "CARD", priority=75, validator=lambda value: _luhn_valid(value))

    label_value = r"(?<!\w)(?:labou?r\s*card\s*(?:no\.?|number|#)?|labou?r\s*id|person\s*code|transaction\s*(?:no\.?|number|#)?|work\s*permit\s*(?:no\.?|number|#)?|رقم\s*(?:بطاقة\s*العمل|الشخص|المعاملة))(?!\w)"
    add(label_value + r"\s*[:#\-]?\s*([A-Z0-9][A-Z0-9 /-]{4,23})", "LABOUR_CARD", group=1, priority=70)
    add(
        r"(?<!\w)job\s+offer\s*(?:no\.?|number|#)\s*[:#\-]?\s*([A-Z0-9][A-Z0-9/-]{4,23})",
        "REFERENCE", group=1, priority=75,
    )
    add(r"(?<!\w)[A-Z]\d{7,9}[A-Z]{2}(?!\w)", "REFERENCE", priority=74)

    add(r"(?<![\w])(?:\+|00)\s?\d{1,3}(?:[\s().-]*\d){7,12}(?!\d)", "PHONE", priority=65)
    add(r"(?<!\d)0?5\d(?:[\s.-]*\d){7}(?!\d)", "PHONE", priority=65)
    add(r"(?<!\d)971(?:[\s.-]*\d){9}(?!\d)", "PHONE", priority=65)

    if layout == "mohre_form":
        anchored_name = re.compile(
            r"(?im)^\s*(?:full\s+name|employee|name|الاسم|اسم\s*الموظف)\b\s*(?::\s*|\s+)([^;\r\n|]+?)(?=\s*(?:\|\||;|\r?$))"
        )
        for match in anchored_name.finditer(text):
            start, end = match.span(1)
            value = match.group(1).strip()
            if start < end and not _looks_like_label_row(value):
                found.append((start, end, "NAME", value, 40))
        return found

    name_label = (
        r"(?<!\w)(?:full\s+name|employee|name|الاسم|اسم\s*الموظف|"
        + re.escape(_ARABIC_NAME_MOJIBAKE)
        + r")(?!\w)\s*[:#\-]?\s*(?:([^;\r\n|]+?)|\r?\n\s*([^;\r\n|]+?))"
        + r"(?=\s+(?:passport|phone|mobile|email|e-?mail|iban|labou?r|person\s*code|transaction|date\s+of\s+birth|dob|salary|wage|basic|allowance|occupation|nationality|address|workplace|employer|start\s+date|contract\s+term)\b\s*[:#\-]|[;\r\n|]|$)"
    )
    for match in re.finditer(name_label, text, re.IGNORECASE):
        group = 1 if match.group(1) is not None else 2
        start, end = match.span(group)
        value = match.group(group).strip()
        while end > start and text[end - 1].isspace():
            end -= 1
        while start < end and text[start].isspace():
            start += 1
        if start < end and not _looks_like_label_row(value):
            found.append((start, end, "NAME", value, 40))

    return found


def _canonical(kind: str, value: str) -> str:
    value = normalise_digits(value).strip()
    if kind in {"EMIRATES_ID", "IBAN", "CARD", "PHONE", "PASSPORT", "LABOUR_CARD", "REFERENCE", "DOB"}:
        return re.sub(r"[\s-]", "", value).casefold()
    if kind == "EMAIL":
        return value.casefold()
    return " ".join(value.casefold().split())


def redact(text: str, *, layout: str = "generic") -> RedactionResult:
    """Replace recognized PII with stable placeholders; keep the source-to-token map private."""
    text = normalise_digits(text)
    candidates = _candidates(text, layout=layout)
    # Prefer high-confidence/specific patterns, then longer spans; reject overlaps.
    accepted = []
    for candidate in sorted(candidates, key=lambda item: (-item[4], -(item[1] - item[0]), item[0])):
        start, end = candidate[0], candidate[1]
        if not any(start < old_end and end > old_start for old_start, old_end, *_ in accepted):
            accepted.append(candidate)
    accepted.sort(key=lambda item: item[0])

    counts = {kind: 0 for kind in _KINDS}
    mapping: Dict[str, str] = {}
    canonical_tokens: Dict[tuple, str] = {}
    token_numbers = {kind: 0 for kind in _KINDS}
    replacements = []
    for start, end, kind, original, _priority in accepted:
        counts[kind] += 1
        key = (kind, _canonical(kind, original))
        token = canonical_tokens.get(key)
        if token is None:
            token_numbers[kind] += 1
            token = f"[{kind}_{token_numbers[kind]}]"
            canonical_tokens[key] = token
        mapping[original] = token
        replacements.append((start, end, token))

    redacted = text
    for start, end, token in reversed(replacements):
        redacted = redacted[:start] + token + redacted[end:]
    return RedactionResult(text=redacted, counts=counts, mapping=mapping)


def needs_review(text: str) -> List[str]:
    """Return generic review warnings when likely PII patterns remain."""
    normalized = normalise_digits(text)
    warnings = []
    if re.search(r"(?<!\d)\d(?:[\s-]*\d){12,}(?!\d)", normalized):
        warnings.append("A long digit sequence remains; review it for personal or account numbers.")
    capitalised_line = re.compile(r"^[A-Z][a-z]{1,30}(?:\s+[A-Z][a-z]{1,30}){1,3}$")
    if any(capitalised_line.fullmatch(line.strip()) for line in normalized.splitlines()):
        warnings.append("A name-like line remains without a recognized name label; review it manually.")
    return warnings
