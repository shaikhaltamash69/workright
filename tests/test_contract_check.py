from pathlib import Path

import yaml

from app.rules.contract_check import ContractDocument, _MANDATORY_FIELDS, _UNMAPPED_LABELS, check_contracts


def clean(**changes):
    values = dict(
        doc_type="contract", work_pattern="full-time", worker_category="private",
        employer_name="Example LLC", employer_address="Dubai", worker_name="A Worker",
        nationality="Example", date_of_birth="1990-01-01", id_provided=True,
        qualification="Secondary", occupation="Clerk", workplace="Dubai",
        start_date="2026-01-01", term_months=12, working_hours_per_day=8,
        working_hours_per_week=48, weekly_rest_days=1, probation_months=3,
        annual_leave_days=30, notice_period_days=30, notice_days_employer=30,
        notice_days_worker=30, total_monthly_wage=3500, basic_wage=1650,
        housing_allowance=825, transport_allowance=1025, other_allowances=0,
        languages={"ar", "en"}, worker_received_copy=True,
        worker_paid_recruitment_fee=False, employer_holds_documents=False,
        contains_waiver_clause=False, deduction_clauses=[],
    )
    values.update(changes)
    return ContractDocument(**values)


def test_clean_contract_has_no_issues_and_some_passes():
    result = check_contracts(None, clean(), None)
    assert not [f for f in result.findings if f.severity == "issue"]
    assert result.passed_checks


def test_missing_mandatory_fields_are_reported():
    result = check_contracts(None, ContractDocument(doc_type="contract"), None)
    assert any(f.id == "could_not_verify_details" and f.severity == "info" and "mandatory_fields" in result.not_verifiable for f in result.findings)
    assert "mandatory_fields" not in result.passed_checks


def test_salary_parts_mismatch_is_interpretation_warning():
    result = check_contracts(None, clean(transport_allowance=500), None)
    finding = next(f for f in result.findings if f.id == "salary_sum")
    assert finding.severity == "warning"
    assert finding.status == "interpretation"
    assert finding.message == (
        "The wage parts do not add up to the stated total; ask the employer which figure is correct. "
        "Our legal sources require the wage and allowances to be stated (Exec Regs Art 10(1)) "
        "but do not say the parts must sum."
    )


def test_specimen_employer_provided_transport_is_not_verifiable():
    result = check_contracts(None, clean(transport_allowance="employer_provided", other_allowances=None), None)
    assert "salary_sum" in result.not_verifiable
    assert any(f.id == "could_not_verify_details" and "transport allowance" in f.message.lower() for f in result.findings)
    share = next(f for f in result.findings if f.id == "basic_share")
    assert "47%" in share.message
    assert share.severity == "info"


def test_specimen_with_amount_passes_sum():
    result = check_contracts(None, clean(transport_allowance=1025), None)
    assert "salary_sum" in result.passed_checks


def test_basic_share_is_informational():
    result = check_contracts(None, clean(), None)
    assert next(f for f in result.findings if f.id == "basic_share").severity == "info"


def test_probation_over_limit_is_issue():
    result = check_contracts(None, clean(probation_months=7), None)
    assert any(f.id == "probation" and f.severity == "issue" for f in result.findings)


def test_notice_outside_range_is_issue_and_employer_longer_notice_is_not_warning():
    result = check_contracts(None, clean(notice_period_days=120, notice_days_employer=60, notice_days_worker=30), None)
    assert any(f.id == "notice_period" and f.severity == "issue" for f in result.findings)
    assert not any(f.id == "notice_balance" and f.severity == "warning" for f in result.findings)
    assert "notice_balance" in result.passed_checks


def test_worker_longer_notice_period_warns_with_article_43_citation():
    result = check_contracts(None, clean(notice_days_employer=30, notice_days_worker=90), None)
    finding = next(f for f in result.findings if f.id == "notice_balance")
    assert finding.severity == "warning"
    assert finding.message == "Your notice period is longer than the employer's; the law allows a difference only if it favours the worker"
    assert "Article 43" in finding.citation


def test_mandatory_field_labels_are_all_mapped_or_explicitly_unmapped():
    rules_path = Path(__file__).parent.parent / "knowledge" / "rules.yaml"
    with open(rules_path, "r", encoding="utf-8") as stream:
        labels = set(yaml.safe_load(stream)["contracts"]["mandatory_fields"]["fields"])
    assert set(_MANDATORY_FIELDS).isdisjoint(_UNMAPPED_LABELS)
    assert set(_MANDATORY_FIELDS) | _UNMAPPED_LABELS == labels


def test_missing_contract_term_is_reported_as_mandatory_field():
    result = check_contracts(None, clean(term_months=None), None)
    finding = next(f for f in result.findings if f.id == "could_not_verify_details")
    assert "term_months" in finding.fields


def test_optional_missing_probation_is_not_a_missing_mandatory_field():
    result = check_contracts(None, clean(probation_months=None), None)
    mandatory = next((f for f in result.findings if f.id == "mandatory_fields"), None)
    assert mandatory is None or "probation_months" not in mandatory.fields
    assert "probation" in result.not_verifiable


def test_unverifiable_damage_deduction_is_not_also_passed():
    result = check_contracts(None, clean(deduction_clauses=[{"reason": "damage repair", "percent": 10}]), None)
    assert "deduction_caps" in result.not_verifiable
    assert "deduction_caps" not in result.passed_checks


def test_full_time_work_pattern_accepts_underscore_case_insensitively():
    result = check_contracts(None, clean(work_pattern="FULL_time"), None)
    assert not any(f.id == "work_pattern" and f.severity == "info" for f in result.findings)


def test_notice_over_90_days_is_issue_citing_law_article_43():
    result = check_contracts(None, clean(notice_period_days=120), None)
    finding = next(f for f in result.findings if f.id == "notice_period")
    assert finding.severity == "issue"
    assert finding.citation is not None
    assert "labour-law-33-2021.pdf" in finding.citation
    assert "Article 43" in finding.citation


def test_working_hours_over_daily_or_weekly_limit_is_issue():
    result = check_contracts(None, clean(working_hours_per_day=9, working_hours_per_week=50), None)
    assert any(f.id == "working_hours" and f.severity == "issue" for f in result.findings)


def test_no_weekly_rest_is_issue():
    result = check_contracts(None, clean(weekly_rest_days=0), None)
    assert any(f.id == "weekly_rest" and f.severity == "issue" for f in result.findings)


def test_annual_leave_below_full_year_minimum_is_issue():
    result = check_contracts(None, clean(annual_leave_days=20), None)
    assert any(f.id == "annual_leave" and f.severity == "issue" for f in result.findings)


def test_recruitment_fee_and_held_documents_are_issues():
    result = check_contracts(None, clean(worker_paid_recruitment_fee=True, employer_holds_documents=True), None)
    assert {"recruitment_fee", "held_documents"}.issubset({f.id for f in result.findings if f.severity == "issue"})


def test_language_and_copy_requirements_are_checked():
    result = check_contracts(None, clean(languages={"en"}, worker_received_copy=False), None)
    assert {"languages", "contract_copy"}.issubset({f.id for f in result.findings if f.severity == "issue"})


def test_waiver_and_over_cap_deduction_are_issues():
    result = check_contracts(None, clean(contains_waiver_clause=True, deduction_clauses=[{"reason": "penalties", "percent": 10}]), None)
    assert {"waiver_clause", "deduction_caps"}.issubset({f.id for f in result.findings if f.severity == "issue"})


def test_offer_and_contract_differences_are_interpretation_warnings():
    result = check_contracts(clean(doc_type="offer", total_monthly_wage=4000), clean(), None)
    mismatch = next(f for f in result.findings if f.id == "offer_contract_mismatch")
    assert mismatch.severity == "warning"
    assert mismatch.status == "interpretation"
    assert "contact MOHRE" in mismatch.message
    assert mismatch.citation is None


def test_domestic_worker_routes_and_skips_checks():
    result = check_contracts(None, clean(worker_category="domestic"), None)
    assert result.routing
    assert result.findings
    assert all(f.id == "routing" for f in result.findings)
    assert not result.passed_checks


def test_government_employee_routes():
    result = check_contracts(None, clean(worker_category="government employee"), None)
    assert result.routing
    assert result.findings[0].citation.endswith("Article 3(2)")
    assert all(f.id == "routing" for f in result.findings)


def test_free_zone_routes_without_invented_citation():
    result = check_contracts(None, clean(worker_category="free zone"), None)
    assert result.routing
    assert result.findings[0].citation is None
    assert result.findings[0].status is None
    assert all(f.id == "routing" for f in result.findings)


def test_part_time_is_routed_for_settlement_scope():
    result = check_contracts(None, clean(work_pattern="part-time"), None)
    assert any(f.id == "work_pattern" and f.severity == "info" for f in result.findings)


def test_all_none_inputs_never_create_violations():
    result = check_contracts(None, ContractDocument(), None)
    assert "mandatory_fields" in result.not_verifiable
    assert any(f.id == "could_not_verify_details" and f.severity == "info" for f in result.findings)
    assert not [f for f in result.findings if f.severity == "issue"]
