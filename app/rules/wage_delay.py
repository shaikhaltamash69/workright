"""
Wage delay check engine for UAE WPS (Wage Protection System).

Based on Ministerial Resolution No. 340 of 2026 and Labour Law Article 25.
All calculations based on knowledge/rules.yaml extracted from official sources.
"""
from datetime import date, timedelta
from typing import Optional, Set, List, Dict, Any
from pydantic import BaseModel
from app.rules.exceptions import InvalidInputError
from app.rules import common


class WageDelayAction(BaseModel):
    """An action triggered by wage delay."""
    day: int
    action: str
    citation: str


class WageDelayResult(BaseModel):
    """Result of wage delay check with triggered actions and guidance."""
    status: str
    due_date: date
    days_since_due: int
    actions_triggered: List[WageDelayAction]
    next_steps: List[str]
    warnings: List[str]
    disclaimer: str
    citations: List[str]


def _triggered_actions(
    days: int,
    rules: Dict[str, Any],
    employer_workers: int,
    sector: Optional[str],
    unpaid_workers_same_owner: Optional[int],
    repeat_6m: bool,
    repeat_2m: bool
) -> List[WageDelayAction]:
    """
    Build list of triggered Annex actions based on days since due.
    
    Deduplicates by (day, action_text) to prevent identical entries.
    """
    # Load all timeline rules
    day_2_day = common._require(rules, 'wages', 'delay_timeline', 'day_2', 'day')
    day_2_annex = common._require(rules, 'wages', 'delay_timeline', 'day_2', 'annex_row')
    
    day_5_day = common._require(rules, 'wages', 'delay_timeline', 'day_5', 'day')
    day_5_annex = common._require(rules, 'wages', 'delay_timeline', 'day_5', 'annex_row')
    
    day_11_day = common._require(rules, 'wages', 'delay_timeline', 'day_11', 'day')
    day_11_annex = common._require(rules, 'wages', 'delay_timeline', 'day_11', 'annex_row')
    day_11_repeat_months = common._require(rules, 'wages', 'delay_timeline', 'day_11', 'requires_repeat_within_months')
    
    day_16_day = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'day')
    day_16_annex = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'annex_row')
    day_16_min_workers = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'min_workers')
    day_16_sectors = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'covered_sectors')
    
    day_21_day = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'day')
    day_21_annex = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'annex_row')
    day_21_max_workers = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'max_workers_exclusive')
    day_21_same_owner_min = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'same_owner_min_unpaid_workers')
    
    prosecution_day = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'day')
    prosecution_annex = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'annex_row')
    prosecution_min_workers = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'min_workers')
    prosecution_repeat_months = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'requires_repeat_within_months')
    
    actions = []
    action_texts = set()  # Deduplicate by action text
    
    # Day 2: warnings
    if days >= day_2_day:
        action_text = "Notifications and alerts sent to employer"
        if action_text not in action_texts:
            action_texts.add(action_text)
            actions.append(WageDelayAction(
                day=day_2_day,
                action=action_text,
                citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_2_annex}"
            ))
    
    # Day 5: work permit suspension
    if days >= day_5_day:
        action_text = "Suspension of new work permit issuance"
        if action_text not in action_texts:
            action_texts.add(action_text)
            actions.append(WageDelayAction(
                day=day_5_day,
                action=action_text,
                citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_5_annex}"
            ))
    
    # Day 11: fine and reclassification (only if repeat within 6 months)
    if days >= day_11_day and repeat_6m:
        action_text = f"Administrative fine and Third Category reclassification (repeat within {day_11_repeat_months} months)"
        if action_text not in action_texts:
            action_texts.add(action_text)
            actions.append(WageDelayAction(
                day=day_11_day,
                action=action_text,
                citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_11_annex}"
            ))
    
    # Day 16: dispute registration + work permit suspension for targeted establishments
    if days >= day_16_day:
        day_16_applies = False
        if employer_workers >= day_16_min_workers:
            day_16_applies = True
        elif sector and sector in day_16_sectors and unpaid_workers_same_owner and unpaid_workers_same_owner >= day_16_min_workers:
            day_16_applies = True
        
        if day_16_applies:
            action_text = "Automatic registration of labour dispute"
            if action_text not in action_texts:
                action_texts.add(action_text)
                actions.append(WageDelayAction(
                    day=day_16_day,
                    action=action_text,
                    citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_16_annex}"
                ))
            
            # Second action from day 16: work permit suspension for targeted establishments
            action_text_2 = "Suspending the issuance of work permits for the targeted establishments"
            if action_text_2 not in action_texts:
                action_texts.add(action_text_2)
                actions.append(WageDelayAction(
                    day=day_16_day,
                    action=action_text_2,
                    citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_16_annex}"
                ))
    
    # Day 21: executive instrument (<50) or collective dispute (>=50)
    # Also check same-owner path for covered sectors
    if days >= day_21_day:
        day_21_applies_executive = False
        day_21_applies_collective = False
        
        if employer_workers < day_21_max_workers:
            day_21_applies_executive = True
        elif employer_workers >= day_21_max_workers:
            day_21_applies_collective = True
        
        # Check same-owner path for covered sectors
        if sector and sector in day_16_sectors and unpaid_workers_same_owner and unpaid_workers_same_owner >= day_21_same_owner_min:
            day_21_applies_collective = True
            day_21_applies_executive = False
        
        if day_21_applies_executive:
            action_text = "Executive instrument issued; precautionary attachment; travel ban on person in charge"
            if action_text not in action_texts:
                action_texts.add(action_text)
                actions.append(WageDelayAction(
                    day=day_21_day,
                    action=action_text,
                    citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_21_annex}"
                ))
        
        if day_21_applies_collective:
            action_text = "Collective labour dispute registration procedures initiated"
            if action_text not in action_texts:
                action_texts.add(action_text)
                actions.append(WageDelayAction(
                    day=day_21_day,
                    action=action_text,
                    citation=f"Ministerial Resolution No. 340 of 2026, Annex #{day_21_annex}"
                ))
    
    # Prosecution: independent check, requires 50+ workers and 2-month repeat
    if days >= prosecution_day and employer_workers >= prosecution_min_workers and repeat_2m:
        action_text = f"Referral to Public Prosecution (repeat within {prosecution_repeat_months} months, {prosecution_min_workers}+ workers)"
        if action_text not in action_texts:
            action_texts.add(action_text)
            actions.append(WageDelayAction(
                day=prosecution_day,
                action=action_text,
                citation=f"Ministerial Resolution No. 340 of 2026, Annex #{prosecution_annex}"
            ))
    
    return actions


def check_wage_delay(
    wage_month_end: date,
    as_of_date: date,
    paid_date: Optional[date],
    amount_due: float,
    amount_received: float,
    *,
    lawful_deductions: float = 0,
    employer_workers: int,
    sector: Optional[str] = None,
    unpaid_workers_same_owner: Optional[int] = None,
    repeat_violation_within_6_months: bool = False,
    repeat_violation_within_2_months: bool = False,
    worker_status: Set[str] = None
) -> WageDelayResult:
    """
    Check wage payment status and determine applicable WPS actions.
    
    Args:
        wage_month_end: Last day of the wage month (e.g., 2024-10-31 for October wages)
        as_of_date: Date of this check
        paid_date: Date payment was made, or None if still unpaid
        amount_due: Total wage amount due
        amount_received: Amount actually received
        lawful_deductions: Amount of lawful deductions per Article 25
        employer_workers: Number of workers employed by establishment (required)
        sector: Business sector (for sector-specific thresholds)
        unpaid_workers_same_owner: Total unpaid workers across same-owner establishments
        repeat_violation_within_6_months: Whether this is a repeat within 6 months (for day 11)
        repeat_violation_within_2_months: Whether this is a repeat within 2 months (for prosecution)
        worker_status: Set of worker status codes (e.g., {'court_claim', 'absconding_report'})
    
    Returns:
        WageDelayResult with status, triggered actions, and next steps
    
    Raises:
        InvalidInputError: Invalid input parameters
    """
    if worker_status is None:
        worker_status = set()
    
    # Load rules
    rules = common.load_rules()
    
    # Validation
    if as_of_date < wage_month_end:
        raise InvalidInputError("as_of_date must be on or after wage_month_end")
    
    if amount_due <= 0:
        raise InvalidInputError("amount_due must be positive")
    
    if amount_received < 0:
        raise InvalidInputError("amount_received cannot be negative")
    
    if lawful_deductions < 0:
        raise InvalidInputError("lawful_deductions cannot be negative")
    
    if employer_workers < 0:
        raise InvalidInputError("employer_workers cannot be negative")
    
    # Load required rules
    compliance_threshold = common._require(rules, 'wages', 'compliance_threshold', 'percentage') / 100
    max_deduction_cap = common._require(rules, 'wages', 'deduction_cap', 'max_total_percentage') / 100
    call_center = common._require(rules, 'wages', 'contact', 'call_center')
    claim_limit_years = common._require(rules, 'disputes', 'statute_of_limitations', 'duration_years')
    excluded_status_codes = common._require(rules, 'wages', 'wps_exclusions', 'status_codes')
    effective_date_str = common._require(rules, 'wages', 'effective_date')
    effective_date = date.fromisoformat(effective_date_str)
    
    # Check if worker is excluded from WPS
    if worker_status & set(excluded_status_codes):
        return WageDelayResult(
            status="not_covered_by_wps",
            due_date=wage_month_end + timedelta(days=1),
            days_since_due=0,
            actions_triggered=[],
            next_steps=[
                "This worker is excluded from the Wage Protection System per Resolution 340 Article 4",
                f"Contact MOHRE directly for guidance on this case",
                f"MOHRE Contact: Visit mohre.gov.ae or call {call_center}"
            ],
            warnings=[],
            disclaimer=(
                "This is general information based on UAE labour law. "
                "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer."
            ),
            citations=[
                "Ministerial Resolution No. 340 of 2026, Article 4"
            ]
        )
    
    # Calculate due date (first day of month after wage_month_end)
    next_month_start = wage_month_end + timedelta(days=1)
    due_date = date(next_month_start.year, next_month_start.month, 1)
    
    # Check if Resolution 340 is in effect for this wage period
    resolution_340_applies = due_date >= effective_date
    
    # Check if paid on time
    if paid_date and paid_date <= due_date:
        return WageDelayResult(
            status="paid_on_time",
            due_date=due_date,
            days_since_due=0,
            actions_triggered=[],
            next_steps=[
                "Wage was paid on or before the due date",
                "No action needed"
            ],
            warnings=[],
            disclaimer=(
                "This is general information based on UAE labour law. "
                "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer."
            ),
            citations=[
                "Ministerial Resolution No. 340 of 2026, Article 1(1)"
            ]
        )
    
    # Calculate days since due for delay calculations
    days_since_due = (as_of_date - due_date).days
    
    # Check 85% rule with lawful deductions (Article 2(2))
    # Only applies when paid_date is None or paid on time (already handled above)
    if paid_date is None and amount_received >= compliance_threshold * amount_due:
        shortfall = amount_due - amount_received
        if shortfall <= lawful_deductions:
            warnings = []
            if lawful_deductions > max_deduction_cap * amount_due:
                warnings.append(
                    f"Deductions ({lawful_deductions:.2f}) exceed the {int(max_deduction_cap * 100)}% cap per Labour Law Article 25"
                )
            
            # Check if amount_received actually covers the full amount
            if amount_received + lawful_deductions >= amount_due:
                warnings.append(
                    "Amount received covers the wage but paid_date is missing; provide the payment date"
                )
            
            return WageDelayResult(
                status="paid_with_lawful_deductions",
                due_date=due_date,
                days_since_due=0,
                actions_triggered=[],
                next_steps=[
                    "Worker received ≥85% of wage and shortfall explained by lawful deductions",
                    "Worker retains right to claim any balance owed",
                    "Review deductions against Labour Law Article 25 caps",
                    "Keep payslips and bank statements"
                ],
                warnings=warnings,
                disclaimer=(
                    "This is general information based on UAE labour law. "
                    "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer."
                ),
                citations=[
                    "Ministerial Resolution No. 340 of 2026, Article 2(2)",
                    "Federal Decree-Law No. 33 of 2021, Article 25"
                ]
            )
    
    # Build triggered actions
    actions_triggered = _triggered_actions(
        days=days_since_due,
        rules=rules,
        employer_workers=employer_workers,
        sector=sector,
        unpaid_workers_same_owner=unpaid_workers_same_owner,
        repeat_6m=repeat_violation_within_6_months,
        repeat_2m=repeat_violation_within_2_months
    ) if resolution_340_applies else []
    
    # Check if day 16 should have applied but didn't (for warning)
    day_16_day = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'day')
    day_16_min_workers = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'min_workers')
    day_16_sectors = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'covered_sectors')
    day_16_should_check = resolution_340_applies and days_since_due >= day_16_day
    day_16_applies = False
    if day_16_should_check:
        if employer_workers >= day_16_min_workers:
            day_16_applies = True
        elif sector and sector in day_16_sectors and unpaid_workers_same_owner and unpaid_workers_same_owner >= day_16_min_workers:
            day_16_applies = True
    
    # Handle late payment (paid after due date)
    if paid_date and paid_date > due_date:
        days_late = (paid_date - due_date).days
        
        # Check if payment is complete
        if amount_received + lawful_deductions >= amount_due:
            # Paid in full but late
            # Recalculate actions for days_late instead of days_since_due
            actions_would_trigger = _triggered_actions(
                days=days_late,
                rules=rules,
                employer_workers=employer_workers,
                sector=sector,
                unpaid_workers_same_owner=unpaid_workers_same_owner,
                repeat_6m=repeat_violation_within_6_months,
                repeat_2m=repeat_violation_within_2_months
            ) if resolution_340_applies else []
            
            warnings = []
            if lawful_deductions > max_deduction_cap * amount_due:
                warnings.append(
                    f"Deductions ({lawful_deductions:.2f}) exceed the {int(max_deduction_cap * 100)}% cap per Labour Law Article 25"
                )
            
            if not resolution_340_applies:
                warnings.append(
                    f"Resolution 340 applies from {effective_date_str}; earlier wages fall under the previous resolution, which WorkRight does not cover"
                )
            
            if resolution_340_applies and actions_would_trigger:
                warnings.append(
                    f"These steps apply if MOHRE treats the establishment as non-compliant (paid less than {int(compliance_threshold * 100)}% of total wages by the due date); one worker's delay alone may not trigger them"
                )
                warnings.append(
                    "Row 6 applicability should be confirmed with MOHRE"
                )
            
            return WageDelayResult(
                status="paid_late",
                due_date=due_date,
                days_since_due=days_late,
                actions_triggered=actions_would_trigger,
                next_steps=[
                    "Payment was late; the worker may still raise the delay with MOHRE",
                    f"Claim limit: {claim_limit_years} years from the end of the work relationship (Labour Law Article 54(9))",
                    "Keep all payslips, bank statements, and employment documents",
                    f"Contact MOHRE: Visit mohre.gov.ae or call {call_center}"
                ],
                warnings=warnings,
                disclaimer=(
                    "This is general information based on UAE labour law. "
                    "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer. "
                    "WorkRight does not file complaints - this tool generates information only."
                ),
                citations=[
                    "Ministerial Resolution No. 340 of 2026",
                    "Federal Decree-Law No. 33 of 2021 (Labour Law)"
                ]
            )
        else:
            # Partial payment late - still delayed
            warnings = ["Days counted to the check date for the unpaid balance"]
            
            if not resolution_340_applies:
                warnings.append(
                    f"Resolution 340 applies from {effective_date_str}; earlier wages fall under the previous resolution, which WorkRight does not cover"
                )
            
            if resolution_340_applies and actions_triggered:
                warnings.append(
                    f"These steps apply if MOHRE treats the establishment as non-compliant (paid less than {int(compliance_threshold * 100)}% of total wages by the due date); one worker's delay alone may not trigger them"
                )
                warnings.append(
                    "Row 6 applicability should be confirmed with MOHRE"
                )
            
            return WageDelayResult(
                status="delayed",
                due_date=due_date,
                days_since_due=days_since_due,
                actions_triggered=actions_triggered,
                next_steps=[
                    "File a complaint with MOHRE as soon as possible",
                    f"Claim limit: {claim_limit_years} years from the end of the work relationship (Labour Law Article 54(9))",
                    "Keep all payslips, bank statements, and employment documents",
                    f"Contact MOHRE: Visit mohre.gov.ae or call {call_center}"
                ],
                warnings=warnings,
                disclaimer=(
                    "This is general information based on UAE labour law. "
                    "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer. "
                    "WorkRight does not file complaints - this tool generates information only."
                ),
                citations=[
                    "Ministerial Resolution No. 340 of 2026",
                    "Federal Decree-Law No. 33 of 2021 (Labour Law)"
                ]
            )
    
    # Wage is delayed - still unpaid or insufficient payment
    warnings = []
    
    # Check deductions cap
    if lawful_deductions > max_deduction_cap * amount_due:
        warnings.append(
            f"Deductions ({lawful_deductions:.2f}) exceed the {int(max_deduction_cap * 100)}% cap per Labour Law Article 25"
        )
    
    # Add warning if day 16 threshold not met
    if day_16_should_check and not day_16_applies:
        warnings.append(
            f"No automatic dispute registration for this employer size ({employer_workers} workers); "
            "the worker should file a complaint with MOHRE"
        )
    
    if not resolution_340_applies:
        warnings.append(
            f"Resolution 340 applies from {effective_date_str}; earlier wages fall under the previous resolution, which WorkRight does not cover"
        )
    
    if resolution_340_applies and actions_triggered:
        warnings.append(
            f"These steps apply if MOHRE treats the establishment as non-compliant (paid less than {int(compliance_threshold * 100)}% of total wages by the due date); one worker's delay alone may not trigger them"
        )
        warnings.append(
            "Row 6 applicability should be confirmed with MOHRE"
        )
    
    # Build next steps
    next_steps = [
        "File a complaint with MOHRE as soon as possible",
        f"Claim limit: {claim_limit_years} years from the end of the work relationship (Labour Law Article 54(9))",
        "Keep all payslips, bank statements, and employment documents",
        f"Contact MOHRE: Visit mohre.gov.ae or call {call_center}"
    ]
    
    # Build citations
    citations = [
        "Ministerial Resolution No. 340 of 2026",
        "Federal Decree-Law No. 33 of 2021 (Labour Law)"
    ]
    
    return WageDelayResult(
        status="delayed",
        due_date=due_date,
        days_since_due=days_since_due,
        actions_triggered=actions_triggered,
        next_steps=next_steps,
        warnings=warnings,
        disclaimer=(
            "This is general information based on UAE labour law. "
            "For official guidance, contact MOHRE or consult a licensed UAE labour lawyer. "
            "WorkRight does not file complaints - this tool generates information only."
        ),
        citations=citations
    )
