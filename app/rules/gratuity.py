"""
Gratuity calculation engine for UAE Labour Law Article 51.

All calculations based on knowledge/rules.yaml extracted from official sources.
No hardcoded legal values - all loaded from rules.yaml.
"""
from datetime import date
from pathlib import Path
from typing import Optional
import yaml
from pydantic import BaseModel
from app.rules.exceptions import RuleNotVerifiedError, InvalidInputError


class GratuityResult(BaseModel):
    """Result of gratuity calculation with full breakdown."""
    amount: float
    days_earned: float
    daily_wage: float
    basic_salary_used: float
    citation: str
    breakdown: str
    percentage_applied: int
    cap_applied: bool
    warning: Optional[str] = None


def load_rules() -> dict:
    """
    Load and parse knowledge/rules.yaml.
    
    This function is at module level so the monkeypatch test can replace it.
    """
    rules_path = Path(__file__).parent.parent.parent / "knowledge" / "rules.yaml"
    with open(rules_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def _require(rules: dict, *path: str):
    """
    Navigate through nested dict and return value.
    
    Raises RuleNotVerifiedError if any key is missing OR the final value is None.
    
    Args:
        rules: The rules dictionary
        *path: Keys to navigate (e.g., 'gratuity', 'calculation', 'rate_first_5_years')
    
    Returns:
        The value at the path
    
    Raises:
        RuleNotVerifiedError: If path not found or value is None
    """
    current = rules
    path_str = " -> ".join(path)
    
    for key in path:
        if not isinstance(current, dict) or key not in current:
            raise RuleNotVerifiedError(
                rule_name=path[0] if path else "unknown",
                field=path_str,
                message=f"Rule not found in rules.yaml: {path_str}"
            )
        current = current[key]
    
    if current is None:
        raise RuleNotVerifiedError(
            rule_name=path[0] if path else "unknown",
            field=path_str,
            message=f"Rule value is None (not verified): {path_str}"
        )
    
    return current


def calculate_gratuity(
    start_date: date,
    end_date: date,
    basic_salary: float,
    termination_reason: str,
    total_monthly_wage: Optional[float] = None,
    unpaid_absence_days: int = 0
) -> GratuityResult:
    """
    Calculate end-of-service gratuity according to UAE Labour Law Article 51.
    
    Args:
        start_date: Employment start date
        end_date: Last working day (not counted in service calculation)
        basic_salary: Last basic wage received
        termination_reason: One of: 'employer_termination', 'resignation', 'dismissal',
                           'contract_expiry', 'mutual_agreement' (all pay 100%)
        total_monthly_wage: Total monthly wage (basic + allowances) for cap calculation
        unpaid_absence_days: Days of unpaid absence to deduct from service
    
    Returns:
        GratuityResult with amount, breakdown, and all calculation details
    
    Raises:
        InvalidInputError: Invalid input parameters
        RuleNotVerifiedError: Required rule is missing or not verified
    """
    # Load rules
    rules = load_rules()
    
    # Validation
    if end_date < start_date:
        raise InvalidInputError("end_date must be on or after start_date")
    
    if basic_salary <= 0:
        raise InvalidInputError("basic_salary must be positive")
    
    if unpaid_absence_days < 0:
        raise InvalidInputError("unpaid_absence_days cannot be negative")
    
    total_employment_days = (end_date - start_date).days
    if unpaid_absence_days > total_employment_days:
        raise InvalidInputError(
            f"unpaid_absence_days ({unpaid_absence_days}) cannot exceed total employment days ({total_employment_days})"
        )
    
    if total_monthly_wage is not None and total_monthly_wage < basic_salary:
        raise InvalidInputError(
            "total_monthly_wage cannot be less than basic_salary "
            "(total wage includes basic salary plus allowances)"
        )
    
    # Valid termination reasons (all pay 100% per Article 51)
    valid_reasons = [
        'employer_termination',
        'resignation',
        'dismissal',
        'contract_expiry',
        'mutual_agreement'
    ]
    if termination_reason not in valid_reasons:
        raise InvalidInputError(
            f"Invalid termination_reason: {termination_reason}. "
            f"Must be one of: {', '.join(valid_reasons)}"
        )
    
    # Load all required rules using _require
    year_days = _require(rules, 'gratuity', 'time_calculation', 'year_days')
    month_days = _require(rules, 'gratuity', 'time_calculation', 'month_days')
    minimum_service_days = _require(rules, 'gratuity', 'eligibility', 'minimum_service_days')
    boundary_days = _require(rules, 'gratuity', 'calculation', 'boundary_days')
    rate_first_5_years = _require(rules, 'gratuity', 'calculation', 'rate_first_5_years')
    rate_after_5_years = _require(rules, 'gratuity', 'calculation', 'rate_after_5_years')
    
    # Calculate service days (total_employment_days already calculated in validation)
    service_days = total_employment_days - unpaid_absence_days
    
    # Check minimum service requirement
    if service_days < minimum_service_days:
        return GratuityResult(
            amount=0.0,
            days_earned=0.0,
            daily_wage=basic_salary / month_days,
            basic_salary_used=basic_salary,
            citation="Federal Decree-Law No. 33 of 2021, Article 51",
            breakdown=(
                f"Service days: {service_days} (less than minimum {minimum_service_days} days)\n"
                "No gratuity earned - minimum 1 year service required"
            ),
            percentage_applied=0,
            cap_applied=False,
            warning="Service less than 1 year - minimum 1 year required for gratuity"
        )
    
    # Split service into first 5 years and after
    first_days = min(service_days, boundary_days)
    after_days = max(service_days - boundary_days, 0)
    
    # Calculate days earned
    days_earned = (rate_first_5_years * first_days / year_days) + (rate_after_5_years * after_days / year_days)
    
    # Calculate daily wage
    daily_wage = basic_salary / month_days
    
    # Calculate uncapped amount
    uncapped_amount = days_earned * daily_wage
    
    # Apply percentage (100% for both termination reasons per rules.yaml)
    percentage_applied = 100
    amount = uncapped_amount * (percentage_applied / 100)
    
    # Build breakdown
    breakdown_lines = [
        f"Service days: {service_days} days"
    ]
    
    if unpaid_absence_days > 0:
        breakdown_lines.append(f"  (Total employment: {total_employment_days} days - {unpaid_absence_days} unpaid absence days)")
    
    breakdown_lines.append(f"\nDays earned calculation:")
    breakdown_lines.append(f"  First {boundary_days} days (5 years): {first_days} days × {rate_first_5_years}/{year_days} = {rate_first_5_years * first_days / year_days:.2f} days")
    
    if after_days > 0:
        breakdown_lines.append(f"  After {boundary_days} days: {after_days} days × {rate_after_5_years}/{year_days} = {rate_after_5_years * after_days / year_days:.2f} days")
    
    breakdown_lines.append(f"  Total days earned: {days_earned:.2f} days")
    breakdown_lines.append(f"\nDaily wage: {basic_salary} / {month_days} = {daily_wage:.2f}")
    breakdown_lines.append(f"Gratuity before cap: {days_earned:.2f} × {daily_wage:.2f} = {uncapped_amount:.2f}")
    
    # Apply cap if total_monthly_wage provided
    cap_applied = False
    warning = None
    
    if total_monthly_wage is not None:
        cap = 24 * total_monthly_wage
        if amount > cap:
            amount = cap
            cap_applied = True
            breakdown_lines.append(f"\nCap applied: 24 × {total_monthly_wage} = {cap:.2f}")
            breakdown_lines.append(f"Final amount: {amount:.2f}")
        else:
            breakdown_lines.append(f"\nNo cap applied (amount {amount:.2f} < cap {cap:.2f})")
    else:
        warning = "Cap not checked: total_monthly_wage not provided"
        breakdown_lines.append(f"\nWarning: {warning}")
    
    breakdown = "\n".join(breakdown_lines)
    
    # Round final amount to 2 decimals
    amount = round(amount, 2)
    
    return GratuityResult(
        amount=amount,
        days_earned=days_earned,
        daily_wage=daily_wage,
        basic_salary_used=basic_salary,
        citation="Federal Decree-Law No. 33 of 2021, Article 51",
        breakdown=breakdown,
        percentage_applied=percentage_applied,
        cap_applied=cap_applied,
        warning=warning
    )
