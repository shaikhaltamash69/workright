"""
Tests for gratuity calculation engine.

All expected values are worked examples that should match the implementation.
"""
import pytest
from datetime import date, timedelta
from app.rules.gratuity import calculate_gratuity, GratuityResult
from app.rules.exceptions import RuleNotVerifiedError, InvalidInputError


class TestGratuityCalculation:
    """Test gratuity calculation logic against worked examples."""
    
    def test_basic_3_years_7000_salary(self):
        """
        Worked example 1: Basic 7000, 3 years service, employer termination.
        
        Calculation:
        - Years 1-3: 3 years × 21 days/year = 63 days
        - Daily wage: 7000 / 30 = 233.33
        - Gratuity: 63 × 233.33 = 14,699.79 ≈ 14,700
        """
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # Exactly 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        assert isinstance(result, GratuityResult)
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.days_earned == 63
        assert result.daily_wage == pytest.approx(233.33, abs=0.01)
        assert "Article 51" in result.citation
        assert result.basic_salary_used == 7000
    
    def test_basic_3_years_10000_salary(self):
        """
        Worked example 2: Basic 10000, 3 years service, employer termination.
        
        Calculation:
        - Years 1-3: 3 years × 21 days/year = 63 days
        - Daily wage: 10000 / 30 = 333.33
        - Gratuity: 63 × 333.33 = 20,999.79 ≈ 21,000
        """
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # Exactly 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=10000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(21000, abs=1)
        assert result.days_earned == 63
        assert result.daily_wage == pytest.approx(333.33, abs=0.01)
        assert result.basic_salary_used == 10000
    
    def test_partial_year_calculation(self):
        """
        Test partial year proration.
        
        Example: 1277 days (3.5 years), basic 8000.
        
        Calculation:
        - Full years: 1277 / 365 = 3.5 years
        - Full years 1-3: 3 × 21 = 63 days
        - Partial year (1277 - 1095 = 182 days): (21 / 365) × 182 = 10.47 days
        - Total days: 63 + 10.47 = 73.47 days
        - Daily wage: 8000 / 30 = 266.67
        - Gratuity: 73.47 × 266.67 = 19,592.41 ≈ 19,592
        """
        start = date(2023, 1, 1)
        end = start + timedelta(days=1277)  # 1277 days = 3.5 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=8000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(19592, abs=5)
        assert result.days_earned == pytest.approx(73.47, abs=0.1)
        assert result.daily_wage == pytest.approx(266.67, abs=0.01)
    
    def test_exactly_5_year_boundary(self):
        """
        Test boundary at exactly 5 years.
        
        Example: Exactly 5 years, basic 6000.
        
        Calculation:
        - Years 1-5: 5 × 21 = 105 days
        - Daily wage: 6000 / 30 = 200
        - Gratuity: 105 × 200 = 21,000
        """
        start = date(2021, 1, 1)
        end = start + timedelta(days=365*5)  # Exactly 5 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=6000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 21000
        assert result.days_earned == 105
        assert result.daily_wage == 200
    
    def test_over_5_years_uses_30_days_rate(self):
        """
        Test that years after 5 use 30 days/year rate.
        
        Example: 7 years, basic 5000.
        
        Calculation:
        - Years 1-5: 5 × 21 = 105 days
        - Years 6-7: 2 × 30 = 60 days
        - Total: 165 days
        - Daily wage: 5000 / 30 = 166.67
        - Gratuity: 165 × 166.67 = 27,500.55 ≈ 27,501
        """
        start = date(2019, 1, 1)
        end = start + timedelta(days=365*7)  # Exactly 7 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=5000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(27501, abs=1)
        assert result.days_earned == 165
        assert result.daily_wage == pytest.approx(166.67, abs=0.01)
    
    def test_less_than_1_year_no_gratuity(self):
        """
        Test that service < 1 year earns no gratuity.
        
        Example: 10 months service, basic 8000.
        """
        start = date(2026, 1, 1)
        end = start + timedelta(days=304)  # ~10 months
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=8000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 0
        assert result.days_earned == 0
        assert "minimum 1 year" in result.warning.lower() or "less than 1 year" in result.warning.lower()
    
    def test_unpaid_absence_days(self):
        """
        Test unpaid absence adjustment: 4 years with 365 unpaid days = 3 years service.
        
        Example: 4 years employment, 365 unpaid days, basic 7000.
        
        Calculation:
        - Service days: 4×365 - 365 = 1095 days = 3 years
        - Years 1-3: 3 × 21 = 63 days
        - Daily wage: 7000 / 30 = 233.33
        - Gratuity: 63 × 233.33 = 14,699.79 ≈ 14,700
        
        This should match a worker with exactly 3 years service.
        """
        start = date(2022, 1, 1)
        end = start + timedelta(days=365*4)  # 4 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            unpaid_absence_days=365,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.days_earned == 63
    
    def test_cap_applied_30_years(self):
        """
        Test gratuity cap at 2 years total wage (24 months).
        
        Example: 30 years (365*30 days), basic 10000, total_monthly_wage 10000.
        
        Calculation without cap:
        - Years 1-5: 5 × 21 = 105 days
        - Years 6-30: 25 × 30 = 750 days
        - Total: 855 days
        - Daily wage: 10000 / 30 = 333.33
        - Uncapped: 855 × 333.33 = 284,997.15 ≈ 285,000
        
        Cap:
        - 2 years total wage = 24 × 10000 = 240,000
        - Capped amount: min(285,000, 240,000) = 240,000
        """
        start = date(1996, 1, 1)
        end = start + timedelta(days=365*30)  # Exactly 30 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=10000,
            total_monthly_wage=10000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 240000
        assert result.cap_applied is True
    
    def test_cap_not_applied_no_total_wage(self):
        """
        Same inputs without total_monthly_wage -> warning present, amount uncapped (285000).
        
        Example: 30 years (365*30 days), basic 10000, NO total_monthly_wage.
        """
        start = date(1996, 1, 1)
        end = start + timedelta(days=365*30)  # Exactly 30 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=10000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(285000, abs=100)
        assert result.warning is not None
        assert len(result.warning) > 0


class TestResignationGratuity:
    """Test resignation gratuity calculation."""
    
    def test_resignation_under_1_year(self):
        """
        Resignation < 1 year -> amount 0 with warning.
        
        Example: 10 months service, basic 5000, resignation.
        """
        start = date(2026, 1, 1)
        end = date(2026, 10, 1)  # ~9 months
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=5000,
            termination_reason="resignation"
        )
        
        assert result.amount == 0
        assert result.warning is not None
        assert len(result.warning) > 0
    
    def test_resignation_3_years_same_as_termination(self):
        """
        Resignation 3 years, basic 7000 -> same amount as employer termination (14700).
        
        Calculation:
        - Years 1-3: 3 years × 21 days/year = 63 days
        - Daily wage: 7000 / 30 = 233.33
        - Gratuity: 63 × 233.33 = 14,699.79 ≈ 14,700
        """
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # Exactly 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="resignation"
        )
        
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.days_earned == 63
        assert result.daily_wage == pytest.approx(233.33, abs=0.01)
    
    def test_resignation_after_5_years_full_gratuity(self):
        """
        Resignation after 5 years gets 100% gratuity (this is verified in rules.yaml).
        
        Example: 6 years, basic 5000, resignation.
        
        Calculation (same as employer termination after 5 years):
        - Years 1-5: 5 × 21 = 105 days
        - Year 6: 1 × 30 = 30 days
        - Total: 135 days
        - Daily wage: 5000 / 30 = 166.67
        - Gratuity: 135 × 166.67 × 100% = 22,500.45 ≈ 22,500
        """
        start = date(2020, 1, 1)
        end = start + timedelta(days=365*6)  # Exactly 6 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=5000,
            termination_reason="resignation"
        )
        
        assert result.amount == pytest.approx(22500, abs=1)
        assert result.days_earned == 135
        assert result.percentage_applied == 100


class TestDismissal:
    """Test that dismissal (employer termination) still pays gratuity."""
    
    def test_dismissal_pays_gratuity(self):
        """
        Worker dismissed by employer (not for cause) receives full gratuity.
        Article 51 does not distinguish between voluntary termination by employer
        and dismissal - both are employer termination and earn gratuity.
        """
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=8000,
            termination_reason="employer_termination"
        )
        
        # Should receive full gratuity
        assert result.amount > 0
        assert result.days_earned == 63  # 3 years × 21 days
        assert result.amount == pytest.approx(16800, abs=1)  # 63 × (8000/30)


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_end_date_before_start_date_raises_error(self):
        """Invalid date range should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2026, 1, 1),
                end_date=date(2025, 1, 1),
                basic_salary=5000,
                termination_reason="employer_termination"
            )
    
    def test_negative_salary_raises_error(self):
        """Negative salary should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=-5000,
                termination_reason="employer_termination"
            )
    
    def test_zero_salary_raises_error(self):
        """Zero salary should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=0,
                termination_reason="employer_termination"
            )
    
    def test_invalid_termination_reason_raises_error(self):
        """Unknown termination reason should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=5000,
                termination_reason="invalid_reason"
            )
    
    def test_negative_unpaid_absence_raises_error(self):
        """Negative unpaid_absence_days should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=7000,
                unpaid_absence_days=-10,
                termination_reason="employer_termination"
            )
    
    def test_unpaid_absence_exceeds_employment_raises_error(self):
        """unpaid_absence_days exceeding total employment days should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=7000,
                unpaid_absence_days=2000,  # More than 3 years
                termination_reason="employer_termination"
            )
    
    def test_total_wage_less_than_basic_raises_error(self):
        """total_monthly_wage less than basic_salary should raise InvalidInputError."""
        with pytest.raises(InvalidInputError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=7000,
                total_monthly_wage=5000,  # Less than basic
                termination_reason="employer_termination"
            )
    
    def test_dismissal_termination_reason(self):
        """Test that 'dismissal' is accepted as a termination reason."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="dismissal"
        )
        
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.percentage_applied == 100
    
    def test_contract_expiry_termination_reason(self):
        """Test that 'contract_expiry' is accepted as a termination reason."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="contract_expiry"
        )
        
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.percentage_applied == 100
    
    def test_mutual_agreement_termination_reason(self):
        """Test that 'mutual_agreement' is accepted as a termination reason."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="mutual_agreement"
        )
        
        assert result.amount == pytest.approx(14700, abs=1)
        assert result.percentage_applied == 100
    
    def test_under_1_year_percentage_is_zero(self):
        """Service < 1 year should return percentage_applied=0."""
        start = date(2026, 1, 1)
        end = start + timedelta(days=300)
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 0
        assert result.percentage_applied == 0
    
    def test_near_threshold_warning(self):
        """Service within 7 days of minimum should include specific warning."""
        start = date(2026, 1, 1)
        end = start + timedelta(days=360)  # 5 days short
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 0
        assert "5 days short of 1 year" in result.warning
        assert "confirm the last working day" in result.warning
    
    def test_unverified_rule_raises_error(self, monkeypatch):
        """
        Test that using an unverified rule raises RuleNotVerifiedError.
        
        Use monkeypatch to set a needed rule to None.
        """
        # Mock load_rules to return a dict with rate_first_5_years set to None
        def mock_load_rules():
            return {
                'gratuity': {
                    'time_calculation': {
                        'year_days': 365,
                        'month_days': 30
                    },
                    'eligibility': {
                        'minimum_service_days': 365
                    },
                    'eligibility_warning': {
                        'near_threshold_days': 7
                    },
                    'calculation': {
                        'rate_first_5_years': None,  # Unverified rule
                        'rate_after_5_years': 30,
                        'boundary_days': 1825
                    }
                }
            }
        
        # Patch the load_rules function in the common module (now used by gratuity)
        monkeypatch.setattr('app.rules.common.load_rules', mock_load_rules)
        
        with pytest.raises(RuleNotVerifiedError):
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=7000,
                termination_reason="employer_termination"
            )


class TestResultStructure:
    """Test that GratuityResult contains all required fields."""
    
    def test_result_has_required_fields(self):
        """Verify GratuityResult structure matches requirements."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        # Required fields from spec
        assert hasattr(result, 'amount')
        assert hasattr(result, 'days_earned')
        assert hasattr(result, 'basic_salary_used')
        assert hasattr(result, 'citation')
        
        # Additional useful fields
        assert hasattr(result, 'daily_wage')
        assert hasattr(result, 'breakdown')
        
        # Check types
        assert isinstance(result.amount, (int, float))
        assert isinstance(result.days_earned, (int, float))
        assert isinstance(result.basic_salary_used, (int, float))
        assert isinstance(result.citation, str)
        assert isinstance(result.breakdown, str)
    
    def test_citation_includes_article_51(self):
        """Citation must reference Article 51."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        assert "Article 51" in result.citation or "article 51" in result.citation.lower()
    
    def test_breakdown_explains_calculation(self):
        """Breakdown should explain the calculation steps."""
        start = date(2023, 1, 1)
        end = start + timedelta(days=365*3)  # 3 years
        
        result = calculate_gratuity(
            start_date=start,
            end_date=end,
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        breakdown_lower = result.breakdown.lower()
        assert "days" in breakdown_lower
        assert "7000" in result.breakdown or "salary" in breakdown_lower
