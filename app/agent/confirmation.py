"""Shared, content-free normalization and error reporting for confirmation forms."""
import math
from typing import Any


NUMERIC_CONFIRMATION_FIELDS = frozenset({
    "total_monthly_wage", "basic_wage", "housing_allowance", "other_allowances",
    "probation_months", "notice_period_days", "notice_days_employer",
    "notice_days_worker", "annual_leave_days", "weekly_rest_days", "term_months",
    "working_hours_per_day", "working_hours_per_week",
})
TRANSPORT_FIELD = "transport_allowance"
ANSWER_FIELD_NAMES = frozenset({
    "paid_recruitment_fee", "employer_holds_documents", "received_copy",
})
ALLOWED_CONFIRMATION_FIELDS = NUMERIC_CONFIRMATION_FIELDS | {
    TRANSPORT_FIELD, *ANSWER_FIELD_NAMES, "session_id", "values", "answers", "lang",
}


def _number_or_original(value: Any):
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return value
    return number if math.isfinite(number) else value


def normalize_confirmation_payload(values: Any):
    """Convert browser form strings to the strict nullable confirmation types."""
    if not isinstance(values, dict):
        return values
    normalized = dict(values)
    for field in NUMERIC_CONFIRMATION_FIELDS:
        if field in normalized:
            normalized[field] = _number_or_original(normalized[field])
    if TRANSPORT_FIELD in normalized:
        transport = normalized[TRANSPORT_FIELD]
        if isinstance(transport, str) and transport.strip() == "employer_provided":
            normalized[TRANSPORT_FIELD] = "employer_provided"
        else:
            normalized[TRANSPORT_FIELD] = _number_or_original(transport)
    return normalized


def safe_validation_problems(errors) -> list[dict[str, str]]:
    """Return field names and generic problem descriptions without submitted data."""
    problems = []
    descriptions = {
        "missing": "Enter a value or leave the field blank.",
        "float_type": "Enter a number or leave the field blank.",
        "float_parsing": "Enter a valid number or leave the field blank.",
        "literal_error": "Choose one of the available answers.",
        "extra_forbidden": "Remove the unexpected field.",
    }
    for error in errors:
        location = [str(part) for part in error.get("loc", ()) if str(part) not in {"body", "values", "answers"}]
        candidate = location[-1] if location else "request"
        field = candidate if candidate in ALLOWED_CONFIRMATION_FIELDS else "request"
        problems.append({
            "field": field,
            "problem": descriptions.get(error.get("type"), "Check this field and try again."),
        })
    return problems or [{"field": "request", "problem": "Check the submitted form and try again."}]
