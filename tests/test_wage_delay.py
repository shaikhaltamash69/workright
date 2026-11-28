"""
Tests for wage delay check engine.

All expected behaviors based on Resolution 340 Annex timeline.
"""
import pytest
from datetime import date
from app.rules.wage_delay import check_wage_delay, WageDelayResult
from app.rules.exceptions import InvalidInputError


class TestWageDelayTimeline:
    """Test wage delay timeline and action triggers."""
    
    def test_day_4_only_day_2_triggered(self):
        """
        Due Nov 1, as_of Nov 4, unpaid, 30 workers -> only day 2 triggered.
        
        Days since due: 3 (Nov 2, 3, 4)
        Only day 2 should trigger (warnings).
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 4),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=30
        )
        
        assert result.status == "delayed"
        assert result.due_date == date(2024, 11, 1)
        assert result.days_since_due == 3
        assert len(result.actions_triggered) == 1
        assert result.actions_triggered[0].day == 2
        assert "Notifications" in result.actions_triggered[0].action
    
    def test_day_17_multiple_actions_no_repeat(self):
        """
        As_of Nov 17, 30 workers -> days 2, 5, 16 triggered; day 11 not (no repeat).
        
        Days since due: 16
        Days 2, 5, 16 should trigger.
        Day 11 should NOT trigger (requires repeat).
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 17),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=30
        )
        
        assert result.status == "delayed"
        assert result.days_since_due == 16
        assert len(result.actions_triggered) == 3
        
        days = [action.day for action in result.actions_triggered]
        assert 2 in days
        assert 5 in days
        assert 16 in days
        assert 11 not in days  # No repeat violation
    
    def test_day_22_includes_executive_instrument(self):
        """
        As_of Nov 22, 40 workers -> includes day 21 executive instrument.
        
        Days since due: 21
        Should include executive instrument (< 50 workers).
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 22),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=40
        )
        
        assert result.status == "delayed"
        assert result.days_since_due == 21
        
        # Check day 21 triggered
        day_21_actions = [a for a in result.actions_triggered if a.day == 21]
        assert len(day_21_actions) > 0
        assert "Executive instrument" in day_21_actions[0].action
    
    def test_day_22_small_employer_no_day_16(self):
        """
        As_of Nov 22, 10 workers -> days 2, 5, 21 but not 16, with file-a-complaint note.
        
        Small employer (< 25 workers) doesn't get automatic dispute registration.
        Should have warning about filing complaint.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 22),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=10
        )
        
        assert result.status == "delayed"
        assert result.days_since_due == 21
        
        # Day 16 should not be in triggered actions
        days = [action.day for action in result.actions_triggered]
        assert 16 not in days
        
        # Should have warning about manual complaint filing
        assert any("file a complaint" in w.lower() for w in result.warnings)
    
    def test_85_percent_with_lawful_deductions(self):
        """
        Received 90%, lawful deductions explain the gap -> paid_with_lawful_deductions.
        
        Due: 5000, Received: 4500 (90%), Lawful deductions: 500
        Should be treated as paid with lawful deductions.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=4500,
            lawful_deductions=500,
            employer_workers=30
        )
        
        assert result.status == "paid_with_lawful_deductions"
        assert len(result.actions_triggered) == 0
        assert "right to claim any balance" in " ".join(result.next_steps)
    
    def test_80_percent_is_delayed(self):
        """
        Received 80% -> delayed.
        
        Due: 5000, Received: 4000 (80%)
        Below 85% threshold, should be delayed.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=4000,
            employer_workers=30
        )
        
        assert result.status == "delayed"
        assert result.days_since_due == 9
    
    def test_absconding_report_not_covered(self):
        """
        Absconding report -> not_covered_by_wps.
        
        Worker with absconding report is excluded from WPS.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=30,
            worker_status={'absconding_report'}
        )
        
        assert result.status == "not_covered_by_wps"
        assert len(result.actions_triggered) == 0
        assert any("excluded" in step.lower() for step in result.next_steps)
    
    def test_paid_on_due_date(self):
        """
        Paid on Nov 1 -> not delayed.
        
        Payment on due date is on time.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=date(2024, 11, 1),
            amount_due=5000,
            amount_received=5000,
            employer_workers=30
        )
        
        assert result.status == "paid_on_time"
        assert result.days_since_due == 0
        assert len(result.actions_triggered) == 0
    
    def test_deductions_over_50_percent_warning(self):
        """
        Deductions > 50% -> warning.
        
        Lawful deductions exceeding 50% cap should trigger warning.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=4300,  # 86%
            lawful_deductions=2600,  # 52% (over cap)
            employer_workers=30
        )
        
        # Should still be paid_with_lawful_deductions but with warning
        assert result.status == "paid_with_lawful_deductions"
        assert any("50% cap" in w for w in result.warnings)


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_as_of_before_month_end_raises_error(self):
        """as_of_date before wage_month_end should raise error."""
        with pytest.raises(InvalidInputError):
            check_wage_delay(
                wage_month_end=date(2024, 10, 31),
                as_of_date=date(2024, 10, 15),
                paid_date=None,
                amount_due=5000,
                amount_received=0,
                employer_workers=30
            )
    
    def test_negative_amount_due_raises_error(self):
        """Negative amount_due should raise error."""
        with pytest.raises(InvalidInputError):
            check_wage_delay(
                wage_month_end=date(2024, 10, 31),
                as_of_date=date(2024, 11, 10),
                paid_date=None,
                amount_due=-5000,
                amount_received=0,
                employer_workers=30
            )
    
    def test_negative_amount_received_raises_error(self):
        """Negative amount_received should raise error."""
        with pytest.raises(InvalidInputError):
            check_wage_delay(
                wage_month_end=date(2024, 10, 31),
                as_of_date=date(2024, 11, 10),
                paid_date=None,
                amount_due=5000,
                amount_received=-100,
                employer_workers=30
            )


class TestResultStructure:
    """Test that WageDelayResult contains all required fields."""
    
    def test_result_has_required_fields(self):
        """Verify WageDelayResult structure matches requirements."""
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=30
        )
        
        # Required fields
        assert hasattr(result, 'status')
        assert hasattr(result, 'due_date')
        assert hasattr(result, 'days_since_due')
        assert hasattr(result, 'actions_triggered')
        assert hasattr(result, 'next_steps')
        assert hasattr(result, 'warnings')
        assert hasattr(result, 'disclaimer')
        assert hasattr(result, 'citations')
        
        # Check types
        assert isinstance(result.status, str)
        assert isinstance(result.due_date, date)
        assert isinstance(result.days_since_due, int)
        assert isinstance(result.actions_triggered, list)
        assert isinstance(result.next_steps, list)
        assert isinstance(result.warnings, list)
        assert isinstance(result.disclaimer, str)
        assert isinstance(result.citations, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
