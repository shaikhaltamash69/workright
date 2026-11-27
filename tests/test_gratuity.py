"""
Tests for gratuity calculation engine.

All expected values are worked examples that should match the implementation.
"""
import pytest
from datetime import date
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
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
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
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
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
        
        Example: 3 years and 6 months (3.5 years), basic 8000.
        
        Calculation:
        - Full years 1-3: 3 × 21 = 63 days
        - Partial year (6 months = 182 days): (21 / 365) × 182 = 10.47 days
        - Total days: 63 + 10.47 = 73.47 days
        - Daily wage: 8000 / 30 = 266.67
        - Gratuity: 73.47 × 266.67 = 19,593.41 ≈ 19,593
        """
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 7, 1),  # 3 years, 6 months
            basic_salary=8000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == pytest.approx(19593, abs=5)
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
        result = calculate_gratuity(
            start_date=date(2021, 1, 1),
            end_date=date(2026, 1, 1),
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
        result = calculate_gratuity(
            start_date=date(2019, 1, 1),
            end_date=date(2026, 1, 1),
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
        result = calculate_gratuity(
            start_date=date(2026, 1, 1),
            end_date=date(2026, 11, 1),  # 10 months
            basic_salary=8000,
            termination_reason="employer_termination"
        )
        
        assert result.amount == 0
        assert result.days_earned == 0
        assert "minimum 1 year" in result.warning.lower() or "less than 1 year" in result.warning.lower()


class TestResignationGratuity:
    """
    Test resignation gratuity calculation.
    
    NOTE: rules.yaml currently has null values for resignation percentages.
    These tests will raise RuleNotVerifiedError until values are verified.
    """
    
    def test_resignation_before_1_year_raises_error(self):
        """Resignation < 1 year should raise RuleNotVerifiedError (percentage is null)."""
        with pytest.raises(RuleNotVerifiedError) as exc_info:
            calculate_gratuity(
                start_date=date(2026, 1, 1),
                end_date=date(2026, 10, 1),
                basic_salary=5000,
                termination_reason="resignation"
            )
        
        assert "resignation_gratuity" in str(exc_info.value).lower()
    
    def test_resignation_1_to_5_years_raises_error(self):
        """Resignation 1-5 years should raise RuleNotVerifiedError (percentage is null)."""
        with pytest.raises(RuleNotVerifiedError) as exc_info:
            calculate_gratuity(
                start_date=date(2023, 1, 1),
                end_date=date(2026, 1, 1),
                basic_salary=7000,
                termination_reason="resignation"
            )
        
        assert "resignation_gratuity" in str(exc_info.value).lower()
    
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
        result = calculate_gratuity(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 1, 1),
            basic_salary=5000,
            termination_reason="resignation"
        )
        
        assert result.amount == pytest.approx(22500, abs=1)
        assert result.days_earned == 135
        assert result.percentage_applied == 100


class TestTerminationForCause:
    """Test that termination for cause (Article 120) results in no gratuity."""
    
    def test_termination_for_cause_no_gratuity(self):
        """Worker terminated for serious misconduct gets no gratuity."""
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
            basic_salary=8000,
            termination_reason="termination_for_cause"
        )
        
        assert result.amount == 0
        assert result.days_earned == 0
        assert "cause" in result.warning.lower() or "misconduct" in result.warning.lower()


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
    
    def test_unverified_cap_does_not_raise_error_if_not_applicable(self):
        """
        If total_cap_years is null, it should not raise an error
        unless the cap would actually apply.
        
        For now, since cap application logic isn't clear,
        we accept null cap and don't apply any cap.
        """
        result = calculate_gratuity(
            start_date=date(2010, 1, 1),
            end_date=date(2026, 1, 1),  # 16 years
            basic_salary=10000,
            termination_reason="employer_termination"
        )
        
        # Should complete without error
        assert result.amount > 0
        # Note: If cap was verified and applicable, amount would be capped


class TestResultStructure:
    """Test that GratuityResult contains all required fields."""
    
    def test_result_has_required_fields(self):
        """Verify GratuityResult structure matches requirements."""
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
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
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        assert "Article 51" in result.citation or "article 51" in result.citation.lower()
    
    def test_breakdown_explains_calculation(self):
        """Breakdown should explain the calculation steps."""
        result = calculate_gratuity(
            start_date=date(2023, 1, 1),
            end_date=date(2026, 1, 1),
            basic_salary=7000,
            termination_reason="employer_termination"
        )
        
        breakdown_lower = result.breakdown.lower()
        assert "days" in breakdown_lower
        assert "7000" in result.breakdown or "salary" in breakdown_lower
