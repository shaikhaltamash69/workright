"""
Wage delay check engine for UAE WPS (Wage Protection System).

Based on Ministerial Resolution No. 340 of 2026 and Labour Law Article 25.
All calculations based on knowledge/rules.yaml extracted from official sources.
"""
from datetime import date, timedelta
from typing import Optional, Set, List, Dict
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


def check_wage_delay(
    wage_month_end: date,
    as_of_date: date,
    paid_date: Optional[date],
    amount_due: float,
    amount_received: float,
    lawful_deductions: float = 0,
    employer_workers: int = 0,
    sector: Optional[str] = None,
    unpaid_workers_same_owner: Optional[int] = None,
    repeat_violation_within_6_months: bool = False,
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
        employer_workers: Number of workers employed by establishment
        sector: Business sector (for sector-specific thresholds)
        unpaid_workers_same_owner: Total unpaid workers across same-owner establishments
        repeat_violation_within_6_months: Whether this is a repeat within 6 months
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
    max_deduction_cap = 0.50  # Article 25 total deduction cap
    
    # WPS exclusions
    excluded_statuses = {
        'court_claim',
        'absconding_report',
        'restricted_liberty',
        'unpaid_leave',
        'seafarer',
        'paid_abroad',
        'mission_permit'
    }
    
    # Check if worker is excluded from WPS
    if worker_status & excluded_statuses:
        return WageDelayResult(
            status="not_covered_by_wps",
            due_date=wage_month_end + timedelta(days=1),
            days_since_due=0,
            actions_triggered=[],
            next_steps=[
                "This worker is excluded from the Wage Protection System per Resolution 340 Article 4",
                "Contact MOHRE directly for guidance on this case",
                "MOHRE Contact: Visit mohre.gov.ae or call 600590000"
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
    # Add 1 day to get first of next month, then normalize
    next_month_start = wage_month_end + timedelta(days=1)
    # Find the first day of that month
    due_date = date(next_month_start.year, next_month_start.month, 1)
    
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
    
    # Check 85% rule with lawful deductions (Article 2(2))
    if amount_received >= compliance_threshold * amount_due:
        shortfall = amount_due - amount_received
        if shortfall <= lawful_deductions:
            warnings = []
            if lawful_deductions > max_deduction_cap * amount_due:
                warnings.append(
                    f"Deductions ({lawful_deductions:.2f}) exceed the 50% cap per Labour Law Article 25"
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
    
    # Wage is delayed - calculate days since due
    days_since_due = (as_of_date - due_date).days
    
    # Load timeline rules
    day_2_day = common._require(rules, 'wages', 'delay_timeline', 'day_2', 'day')
    day_5_day = common._require(rules, 'wages', 'delay_timeline', 'day_5', 'day')
    day_11_day = common._require(rules, 'wages', 'delay_timeline', 'day_11', 'day')
    day_11_repeat_months = common._require(rules, 'wages', 'delay_timeline', 'day_11', 'requires_repeat_within_months')
    day_16_day = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'day')
    day_16_min_workers = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'min_workers')
    day_16_sectors = common._require(rules, 'wages', 'delay_timeline', 'day_16', 'covered_sectors')
    day_21_day = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'day')
    day_21_max_workers = common._require(rules, 'wages', 'delay_timeline', 'day_21', 'max_workers_exclusive')
    prosecution_min_workers = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'min_workers')
    prosecution_repeat_months = common._require(rules, 'wages', 'delay_timeline', 'prosecution', 'requires_repeat_within_months')
    
    # Determine which actions have triggered
    actions_triggered = []
    warnings = []
    
    # Day 2: Warnings
    if days_since_due >= day_2_day:
        actions_triggered.append(WageDelayAction(
            day=day_2_day,
            action="Notifications and alerts sent to employer",
            citation="Ministerial Resolution No. 340 of 2026, Annex #2"
        ))
    
    # Day 5: Work permit suspension
    if days_since_due >= day_5_day:
        actions_triggered.append(WageDelayAction(
            day=day_5_day,
            action="Suspension of new work permit issuance",
            citation="Ministerial Resolution No. 340 of 2026, Annex #3"
        ))
    
    # Day 11: Fine and reclassification (only if repeat violation)
    if days_since_due >= day_11_day and repeat_violation_within_6_months:
        actions_triggered.append(WageDelayAction(
            day=day_11_day,
            action=f"Administrative fine and Third Category reclassification (repeat within {day_11_repeat_months} months)",
            citation="Ministerial Resolution No. 340 of 2026, Annex #4"
        ))
    
    # Day 16: Automatic dispute registration
    day_16_applies = False
    if days_since_due >= day_16_day:
        # Check if threshold met
        if employer_workers >= day_16_min_workers:
            day_16_applies = True
        elif sector and sector in day_16_sectors and unpaid_workers_same_owner and unpaid_workers_same_owner >= day_16_min_workers:
            day_16_applies = True
        
        if day_16_applies:
            actions_triggered.append(WageDelayAction(
                day=day_16_day,
                action="Automatic registration of labour dispute",
                citation="Ministerial Resolution No. 340 of 2026, Annex #5"
            ))
        else:
            warnings.append(
                f"No automatic dispute registration for this employer size ({employer_workers} workers); "
                "the worker should file a complaint with MOHRE"
            )
    
    # Day 21: Executive instrument or collective dispute
    if days_since_due >= day_21_day:
        if employer_workers < day_21_max_workers:
            actions_triggered.append(WageDelayAction(
                day=day_21_day,
                action="Executive instrument issued; precautionary attachment; travel ban on person in charge",
                citation="Ministerial Resolution No. 340 of 2026, Annex #6"
            ))
        else:
            # 50+ workers: collective dispute procedures
            actions_triggered.append(WageDelayAction(
                day=day_21_day,
                action="Collective labour dispute registration procedures initiated",
                citation="Ministerial Resolution No. 340 of 2026, Annex #6"
            ))
            
            # Check prosecution conditions
            if repeat_violation_within_6_months:
                actions_triggered.append(WageDelayAction(
                    day=day_21_day,
                    action=f"Referral to Public Prosecution (repeat within {prosecution_repeat_months} months, {prosecution_min_workers}+ workers)",
                    citation="Ministerial Resolution No. 340 of 2026, Annex #6"
                ))
    
    # Check deductions cap
    if lawful_deductions > max_deduction_cap * amount_due:
        warnings.append(
            f"Deductions ({lawful_deductions:.2f}) exceed the 50% cap per Labour Law Article 25"
        )
    
    # Build next steps
    next_steps = [
        "File a complaint with MOHRE as soon as possible",
        "Claim limit: 2 years from the end of the work relationship (Labour Law Article 54(9))",
        "Keep all payslips, bank statements, and employment documents",
        "Contact MOHRE: Visit mohre.gov.ae or call 600590000"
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
