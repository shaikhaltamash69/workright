"""Deterministic checks for extracted employment contract fields."""
from typing import List, Literal, Optional, Set, Union

from pydantic import BaseModel, Field, PrivateAttr

from app.rules import common
from app.rules.exceptions import RuleNotVerifiedError


class DeductionClause(BaseModel):
    reason: Optional[str] = None
    percent: Optional[float] = None


class ContractDocument(BaseModel):
    _extraction_warnings: List[str] = PrivateAttr(default_factory=list)

    doc_type: Optional[Literal["offer", "contract", "payslip"]] = None
    work_pattern: Optional[str] = None
    worker_category: Optional[str] = None
    employer_name: Optional[str] = None
    employer_address: Optional[str] = None
    worker_name: Optional[str] = None
    nationality: Optional[str] = None
    date_of_birth: Optional[str] = None
    id_provided: Optional[bool] = None
    qualification: Optional[str] = None
    occupation: Optional[str] = None
    workplace: Optional[str] = None
    start_date: Optional[str] = None
    term_months: Optional[float] = None
    working_hours_per_day: Optional[float] = None
    working_hours_per_week: Optional[float] = None
    weekly_rest_days: Optional[float] = None
    probation_months: Optional[float] = None
    annual_leave_days: Optional[float] = None
    notice_period_days: Optional[float] = None
    notice_days_employer: Optional[float] = None
    notice_days_worker: Optional[float] = None
    total_monthly_wage: Optional[float] = None
    basic_wage: Optional[float] = None
    housing_allowance: Optional[float] = None
    transport_allowance: Optional[Union[float, Literal["employer_provided"]]] = None
    other_allowances: Optional[float] = None
    languages: Optional[Set[str]] = None
    worker_received_copy: Optional[bool] = None
    worker_paid_recruitment_fee: Optional[bool] = None
    employer_holds_documents: Optional[bool] = None
    contains_waiver_clause: Optional[bool] = None
    deduction_clauses: Optional[List[DeductionClause]] = None
    additional_terms_text: Optional[str] = None


class Finding(BaseModel):
    id: str
    severity: Literal["issue", "warning", "info"]
    message: str
    fields: List[str] = Field(default_factory=list)
    citation: Optional[str] = None
    status: Optional[Literal["verified", "interpretation"]] = "verified"


class ContractCheckResult(BaseModel):
    findings: List[Finding] = Field(default_factory=list)
    passed_checks: List[str] = Field(default_factory=list)
    not_verifiable: List[str] = Field(default_factory=list)
    routing: Optional[str] = None
    disclaimer: str = "This is information, not legal advice. Contact MOHRE if you are unsure."
    citations: List[str] = Field(default_factory=list)


_TOLERANCE_AED = 1.0
_MANDATORY_FIELDS = {
    "employer name and address": ("employer_name", "employer_address"),
    "worker name, nationality, date of birth, and identity proof": (
        "worker_name", "nationality", "date_of_birth", "id_provided"
    ),
    "qualifications, occupation or profession": ("qualification", "occupation"),
    "date of joining work": ("start_date",),
    "place of work": ("workplace",),
    "working hours": ("working_hours_per_day", "working_hours_per_week"),
    "rest days": ("weekly_rest_days",),
    "probation period (if available)": ("probation_months",),
    "term of contract": ("term_months",),
    "wage including benefits and allowances": (
        "total_monthly_wage", "basic_wage", "housing_allowance", "transport_allowance", "other_allowances"
    ),
    "length of annual leave": ("annual_leave_days",),
    "notice period": ("notice_period_days",),
}
_UNMAPPED_LABELS = {
    "termination procedures",
    "any other data required by Ministry",
}


def _metadata(rules: dict, *path: str) -> dict:
    node = rules
    for part in path:
        node = node[part]
    return node


def _citation(metadata: dict) -> Optional[str]:
    source = metadata.get("source_file")
    article = metadata.get("article")
    if not source or article is None or metadata.get("status") not in ("verified", "interpretation"):
        return None
    clause = metadata.get("clause")
    suffix = f"({clause})" if clause is not None else ""
    return f"{source}, Article {article}{suffix}"


def _record(result: ContractCheckResult, check_id: str, severity: str, message: str,
            fields: List[str], metadata: dict = None, status: str = "verified") -> None:
    citation = _citation(metadata or {})
    result.findings.append(Finding(
        id=check_id, severity=severity, message=message, fields=fields,
        citation=citation, status=status,
    ))
    if citation and citation not in result.citations:
        result.citations.append(citation)


def _missing(result: ContractCheckResult, check_id: str, fields: List[str], message: str,
             metadata: dict = None) -> None:
    if check_id not in result.not_verifiable:
        result.not_verifiable.append(check_id)
    _record(result, check_id, "warning", message, fields, metadata)


def _rule(rules: dict, *path: str) -> dict:
    """Read a fully sourced rule entry through the shared verified-value guard."""
    metadata = _metadata(rules, *path)
    for key in ("source_file", "article", "status"):
        common._require(rules, *path, key)
    if metadata.get("status") not in ("verified", "interpretation"):
        raise RuleNotVerifiedError(path[0], ".".join(path), "Rule has no usable verified citation")
    return metadata


def _value(rules: dict, *path: str):
    return common._require(rules, *path)


def _number_or_missing(result, check_id, value, field, message, metadata):
    if value is None:
        _missing(result, check_id, [field], message, metadata)
        return False
    return True


def check_contracts(
    offer: Optional[ContractDocument],
    contract: Optional[ContractDocument],
    payslip: Optional[ContractDocument],
) -> ContractCheckResult:
    """Check provided fields against cited rules; absent data never becomes a violation."""
    rules = common.load_rules()
    result = ContractCheckResult()
    document = contract or offer or payslip
    if document is None:
        _missing(result, "mandatory_fields", [], "No contract information was provided.")
        return result

    category = (document.worker_category or "").strip().lower().replace("_", " ")
    if "free zone" in category:
        result.routing = "Free zone rules are not covered by the available sources. Not sure; contact MOHRE."
        _record(result, "routing", "info", result.routing, ["worker_category"], None)
        result.findings[-1].status = None
        return result
    excluded = _value(rules, "scope", "excluded_categories", "categories")
    excluded_values = {str(item).lower() for item in excluded}
    if (category in excluded_values or category in {"government", "government employee"}
            or (category == "domestic" and "domestic workers" in excluded_values)):
        metadata = _rule(rules, "scope", "excluded_categories")
        result.routing = "This worker category is outside this law's scope. Contact the appropriate authority."
        _record(result, "routing", "info", result.routing, ["worker_category"], metadata)
        return result

    # Mandatory information appears in the agreement. Missing extracted fields are reported as unknown.
    mandatory_meta = _rule(rules, "contracts", "mandatory_fields")
    field_meta = _value(rules, "contracts", "mandatory_fields", "fields")
    missing = []
    for label in field_meta:
        if "(if available)" in label:
            continue
        for attr in _MANDATORY_FIELDS.get(label, ()):
            if getattr(document, attr) is None or (attr == "id_provided" and getattr(document, attr) is False):
                missing.append(attr)
    if missing:
        _missing(result, "mandatory_fields", sorted(set(missing)),
                 "Some required contract details could not be verified: " + ", ".join(sorted(set(missing))[:5]) + ".",
                 mandatory_meta)
    else:
        result.passed_checks.append("mandatory_fields")

    # Total wage must match the stated components, unless transport is provided as a benefit.
    sum_fields = ["basic_wage", "housing_allowance", "transport_allowance", "other_allowances", "total_monthly_wage"]
    if document.transport_allowance == "employer_provided":
        _missing(result, "salary_sum", ["transport_allowance"],
                 "Cannot verify the total because transport is listed as employer provided without an amount.")
    elif any(getattr(document, field) is None for field in sum_fields):
        _missing(result, "salary_sum", [f for f in sum_fields if getattr(document, f) is None],
                 "The wage details are incomplete, so the total cannot be verified.")
    else:
        components = document.basic_wage + document.housing_allowance + document.transport_allowance + document.other_allowances
        if abs(components - document.total_monthly_wage) > _TOLERANCE_AED:
            meta = _rule(rules, "contracts", "mandatory_fields")
            _record(
                result, "salary_sum", "warning",
                "The wage parts do not add up to the stated total; ask the employer which figure is correct. "
                "Our legal sources require the wage and allowances to be stated (Exec Regs Art 10(1)) "
                "but do not say the parts must sum.",
                sum_fields, meta, "interpretation",
            )
        else:
            result.passed_checks.append("salary_sum")

    if document.basic_wage is None or document.total_monthly_wage is None:
        _missing(result, "basic_share", [f for f in ("basic_wage", "total_monthly_wage") if getattr(document, f) is None],
                 "The basic wage share cannot be calculated.", _rule(rules, "gratuity", "calculation", "wage_basis"))
    elif document.total_monthly_wage > 0:
        share = round(document.basic_wage / document.total_monthly_wage * 100)
        meta = _rule(rules, "gratuity", "calculation", "wage_basis")
        _record(result, "basic_share", "info", f"The basic wage is {share}% of the total. Gratuity is calculated using basic wage.",
                ["basic_wage", "total_monthly_wage"], meta)
        result.passed_checks.append("basic_share")

    probation_meta = _rule(rules, "contracts", "probation")
    if _number_or_missing(result, "probation", document.probation_months, "probation_months", "Probation length was not provided.", probation_meta):
        maximum = _value(rules, "contracts", "probation", "max_duration_months")
        if document.probation_months > maximum:
            _record(result, "probation", "issue", "The probation period is longer than the permitted maximum.", ["probation_months"], probation_meta)
        else:
            result.passed_checks.append("probation")

    notice_meta = _rule(rules, "contracts", "notice_period")
    if _number_or_missing(result, "notice_period", document.notice_period_days, "notice_period_days", "Notice period was not provided.", notice_meta):
        minimum = _value(rules, "contracts", "notice_period", "min_days")
        try:
            maximum = _value(rules, "contracts", "notice_period", "max_days")
        except RuleNotVerifiedError:
            maximum = None
        if document.notice_period_days < minimum or (maximum is not None and document.notice_period_days > maximum):
            _record(result, "notice_period", "issue", "The notice period is outside the permitted range.", ["notice_period_days"], notice_meta)
        elif maximum is None:
            _missing(result, "notice_period_max", ["notice_period_days"], "The maximum notice period could not be verified from the available sourced rule.", notice_meta)
        else:
            result.passed_checks.append("notice_period")
    if document.notice_days_employer is None or document.notice_days_worker is None:
        _missing(result, "notice_balance", [f for f in ("notice_days_employer", "notice_days_worker") if getattr(document, f) is None],
                 "Both sides' notice periods were not provided, so they cannot be compared.", notice_meta)
    elif document.notice_days_worker > document.notice_days_employer:
        _record(result, "notice_balance", "warning", "Your notice period is longer than the employer's; the law allows a difference only if it favours the worker",
                ["notice_days_employer", "notice_days_worker"], notice_meta)
    else:
        result.passed_checks.append("notice_balance")

    hours_meta = _rule(rules, "working_hours", "standard")
    day, week = document.working_hours_per_day, document.working_hours_per_week
    if day is None or week is None:
        _missing(result, "working_hours", [f for f, v in (("working_hours_per_day", day), ("working_hours_per_week", week)) if v is None],
                 "Working hours are incomplete, so the limits cannot be checked.", hours_meta)
    elif day > _value(rules, "working_hours", "standard", "max_hours_per_day") or week > _value(rules, "working_hours", "standard", "max_hours_per_week"):
        _record(result, "working_hours", "issue", "The stated working hours exceed the standard limit.", ["working_hours_per_day", "working_hours_per_week"], hours_meta)
    else:
        result.passed_checks.append("working_hours")

    rest_meta = _rule(rules, "working_hours", "weekly_rest_min_days")
    if _number_or_missing(result, "weekly_rest", document.weekly_rest_days, "weekly_rest_days", "Weekly rest days were not provided.", rest_meta):
        minimum_rest = _value(rules, "working_hours", "weekly_rest_min_days", "value")
        if document.weekly_rest_days < minimum_rest:
            _record(result, "weekly_rest", "issue", "The weekly rest is below the minimum stated in the law.", ["weekly_rest_days"], rest_meta)
        else:
            result.passed_checks.append("weekly_rest")

    leave_meta = _rule(rules, "leave", "annual_leave")
    if _number_or_missing(result, "annual_leave", document.annual_leave_days, "annual_leave_days", "Annual leave details were not provided.", leave_meta):
        minimum_leave = _value(rules, "leave", "annual_leave", "full_year_days")
        if document.annual_leave_days < minimum_leave:
            _record(result, "annual_leave", "issue", "Annual leave is below the full-year minimum.", ["annual_leave_days"], leave_meta)
        else:
            result.passed_checks.append("annual_leave")

    for check_id, field, path, message in (
        ("recruitment_fee", "worker_paid_recruitment_fee", ("contracts", "prohibited", "recruitment_fees"), "The worker is shown as paying recruitment fees."),
        ("held_documents", "employer_holds_documents", ("contracts", "prohibited", "withheld_documents"), "The employer is shown as holding the worker's official documents."),
    ):
        meta = _rule(rules, *path)
        value = getattr(document, field)
        if value is None:
            _missing(result, check_id, [field], "This detail was not provided, so it could not be checked.", meta)
        elif value:
            _record(result, check_id, "issue", message, [field], meta)
        else:
            result.passed_checks.append(check_id)

    language_meta = _rule(rules, "contracts", "language")
    if document.languages is None:
        _missing(result, "languages", ["languages"], "Contract languages were not provided.", language_meta)
    elif "ar" not in {language.lower() for language in document.languages} or len(document.languages) < 2:
        _record(result, "languages", "issue", "The contract should be in Arabic and, when needed, another language the worker understands.", ["languages"], language_meta)
    else:
        result.passed_checks.append("languages")

    copy_meta = _rule(rules, "contracts", "copies")
    if document.worker_received_copy is None:
        _missing(result, "contract_copy", ["worker_received_copy"], "It is not known whether the worker received a copy.", copy_meta)
    elif not document.worker_received_copy:
        _record(result, "contract_copy", "issue", "The worker is shown as not receiving a copy of the contract.", ["worker_received_copy"], copy_meta)
    else:
        result.passed_checks.append("contract_copy")

    waiver_meta = _rule(rules, "termination", "waiver_of_rights")
    if document.contains_waiver_clause is None:
        _missing(result, "waiver_clause", ["contains_waiver_clause"], "Waiver clause details were not provided.", waiver_meta)
    elif document.contains_waiver_clause:
        _record(result, "waiver_clause", "issue", "A clause appears to waive worker rights; clauses that violate the law are void.", ["contains_waiver_clause"], waiver_meta)
    else:
        result.passed_checks.append("waiver_clause")

    deduction_meta = _rule(rules, "wage_deductions")
    caps = _value(rules, "wage_deductions", "caps")
    if document.deduction_clauses is None:
        _missing(result, "deduction_caps", ["deduction_clauses"], "Deduction clauses were not provided, so their limits could not be checked.", deduction_meta)
    else:
        over = []
        cap_map = {"overpayments": ("overpayment", "overpayments"), "penalties": ("penalty", "penalties"), "court_debts": ("court", "court debt", "court_debts"), "total_all_deductions": ("total", "all deductions")}
        unknown = []
        total_percent = 0.0
        for clause in document.deduction_clauses:
            if clause.percent is None:
                unknown.append(clause.reason or "deduction clause")
                continue
            reason = (clause.reason or "").lower()
            total_percent += clause.percent
            matched = False
            for cap_name, labels in cap_map.items():
                if cap_name != "total_all_deductions" and any(label in reason for label in labels):
                    matched = True
                    cap = _value(rules, "wage_deductions", "caps", cap_name)
                    if clause.percent / 100 > cap:
                        over.append(clause.reason or cap_name)
                    break
            if not matched and not any(label in reason for label in ("damage", "repair")):
                unknown.append(clause.reason or "deduction clause")
        total_cap = _value(rules, "wage_deductions", "caps", "total_all_deductions")
        if total_percent / 100 > total_cap:
            over.append("total deductions")
        if over:
            _record(result, "deduction_caps", "issue", "A listed deduction is above its stated percentage cap.", ["deduction_clauses"], deduction_meta)
        unverifiable = bool(unknown) or any(
            any(token in (clause.reason or "").lower() for token in ("damage", "repair"))
            for clause in document.deduction_clauses
        )
        if unverifiable:
            _missing(result, "deduction_caps", ["deduction_clauses"], "Some deduction limits could not be checked from the percentage details provided.", deduction_meta)
        if not over and not unverifiable:
            result.passed_checks.append("deduction_caps")

    if offer is not None and contract is not None:
        compared = (
            "total_monthly_wage", "basic_wage", "housing_allowance", "transport_allowance", "other_allowances",
            "occupation", "term_months", "probation_months", "annual_leave_days", "notice_period_days",
            "working_hours_per_day", "working_hours_per_week", "weekly_rest_days",
        )
        differences = [field for field in compared if getattr(offer, field) is not None and getattr(contract, field) is not None and getattr(offer, field) != getattr(contract, field)]
        if differences:
            _record(result, "offer_contract_mismatch", "warning",
                    "There is a difference to ask the employer about; our legal sources do not state a rule for it; contact MOHRE.",
                    differences, None, "interpretation")

    if document.work_pattern is None:
        _missing(result, "work_pattern", ["work_pattern"], "The work pattern was not provided, so settlement support cannot be checked.", _rule(rules, "gratuity", "part_time"))
    elif document.work_pattern.strip().lower().replace("_", " ").replace("-", " ") != "full time":
        meta = _rule(rules, "gratuity", "part_time")
        _record(result, "work_pattern", "info", "The final-settlement calculator does not support this work pattern. Contact MOHRE.", ["work_pattern"], meta)

    missing_ids = set(result.not_verifiable)
    missing_findings = [
        finding for finding in result.findings
        if finding.id in missing_ids and finding.severity == "warning"
    ]
    if missing_findings:
        fields = sorted({field for finding in missing_findings for field in finding.fields})
        labels = ", ".join(field.replace("_", " ") for field in fields)
        result.findings = [finding for finding in result.findings if finding not in missing_findings]
        result.findings.append(Finding(
            id="could_not_verify_details",
            severity="info",
            message="Some details were not stated or remain unknown, so they could not be verified: " + labels + ".",
            fields=fields,
            citation=None,
            status=None,
        ))
    return result
