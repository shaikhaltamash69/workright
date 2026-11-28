"""
Tests for wage delay check engine.

All expected behaviors based on Resolution 340 Annex timeline.
"""
import pytest
from datetime import date, timedelta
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
    
    def test_non_excluded_status_not_covered(self):
        """
        Status code not in wps_exclusions.status_codes should not trigger not_covered_by_wps.
        
        Test that only the documented exclusion codes are recognized.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=30,
            worker_status={'on_holiday'}  # Not in exclusion list
        )
        
        # Should be delayed, not excluded
        assert result.status == "delayed"
        assert len(result.actions_triggered) > 0
    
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
    
    def test_paid_in_full_20_days_late(self):
        """
        Paid in full 20 days late -> status "paid_late", actions listed per employer size.
        
        Payment was complete but late, so show which actions would have applied.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 25),
            paid_date=date(2024, 11, 21),  # 20 days late
            amount_due=5000,
            amount_received=5000,
            employer_workers=30
        )
        
        assert result.status == "paid_late"
        assert result.days_since_due == 20
        
        # Should have day 2, 5, 16 actions listed
        days = [action.day for action in result.actions_triggered]
        assert 2 in days
        assert 5 in days
        assert 16 in days
        
        # Should mention worker can still raise the delay
        assert any("late" in step.lower() and "raise" in step.lower() for step in result.next_steps)
    
    def test_partial_late_payment_has_actions(self):
        """
        Partial payment (1000 of 5000) paid late on Nov 10, checked Dec 1.
        
        Status "delayed", days=30, actions for days 2,5,16,21 (since < 50 workers).
        Before fix this returned empty actions_triggered.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 12, 1),
            paid_date=date(2024, 11, 10),  # Partial payment 10 days late
            amount_due=5000,
            amount_received=1000,
            employer_workers=30
        )
        
        assert result.status == "delayed"
        assert result.days_since_due == 30  # Dec 1 - Nov 1 = 30 days
        
        # Actions should be calculated for days_since_due (30 days)
        days = [action.day for action in result.actions_triggered]
        assert 2 in days
        assert 5 in days
        assert 16 in days
        assert 21 in days
        
        # Should have warning about day counting
        assert any("days counted" in w.lower() for w in result.warnings)
    
    def test_partial_payment_late(self):
        """
        Partial payment late -> "delayed" plus the days-counted warning.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 25),
            paid_date=date(2024, 11, 15),  # Late
            amount_due=5000,
            amount_received=3000,  # Partial
            employer_workers=30
        )
        
        assert result.status == "delayed"
        assert any("days counted" in w.lower() and "unpaid balance" in w.lower() for w in result.warnings)
    
    def test_paid_date_none_but_amount_covers(self):
        """
        paid_date None but amount_received == amount_due -> warning present.
        """
        result = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 10),
            paid_date=None,
            amount_due=5000,
            amount_received=5000,
            employer_workers=30
        )
        
        assert result.status == "paid_with_lawful_deductions"
        assert any("paid_date is missing" in w for w in result.warnings)
    
    def test_prosecution_requires_2_month_flag(self):
        """
        60 workers, 22 days, repeat_violation_within_6_months=True but 
        repeat_violation_within_2_months=False -> no prosecution action.
        
        With the 2-month flag True -> prosecution action present exactly once.
        """
        # Without 2-month flag
        result1 = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 22),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=60,
            repeat_violation_within_6_months=True,
            repeat_violation_within_2_months=False
        )
        
        prosecution_actions = [a for a in result1.actions_triggered if "prosecution" in a.action.lower()]
        assert len(prosecution_actions) == 0
        
        # With 2-month flag
        result2 = check_wage_delay(
            wage_month_end=date(2024, 10, 31),
            as_of_date=date(2024, 11, 22),
            paid_date=None,
            amount_due=5000,
            amount_received=0,
            employer_workers=60,
            repeat_violation_within_6_months=True,
            repeat_violation_within_2_months=True
        )
        
        prosecution_actions = [a for a in result2.actions_triggered if "prosecution" in a.action.lower()]
        assert len(prosecution_actions) == 1
    
    def test_actions_never_duplicated(self):
        """
        An action never appears twice in actions_triggered.
        
        Loop over several scenarios to ensure no duplicates.
        """
        scenarios = [
            # Various employer sizes and day counts
            (30, 10, False, False),
            (60, 22, True, True),
            (10, 25, False, False),
            (100, 30, True, True),
        ]
        
        for workers, days, repeat_6mo, repeat_2mo in scenarios:
            result = check_wage_delay(
                wage_month_end=date(2024, 10, 31),
                as_of_date=date(2024, 10, 31) + timedelta(days=days+1),
                paid_date=None,
                amount_due=5000,
                amount_received=0,
                employer_workers=workers,
                repeat_violation_within_6_months=repeat_6mo,
                repeat_violation_within_2_months=repeat_2mo
            )
            
            # Check no duplicates by comparing length
            actions_str = [f"{a.day}:{a.action}" for a in result.actions_triggered]
            assert len(actions_str) == len(set(actions_str)), f"Duplicate actions found for scenario: workers={workers}, days={days}"
    
    def test_no_hardcoded_legal_numbers(self):
        """
        Test that no hardcoded legal numbers appear in source code.
        
        Read wage_delay.py and gratuity.py and assert forbidden strings don't appear.
        """
        import re
        from pathlib import Path
        
        # Read both source files
        wage_delay_path = Path(__file__).parent.parent / "app" / "rules" / "wage_delay.py"
        gratuity_path = Path(__file__).parent.parent / "app" / "rules" / "gratuity.py"
        
        with open(wage_delay_path, 'r', encoding='utf-8') as f:
            wage_delay_content = f.read()
        
        with open(gratuity_path, 'r', encoding='utf-8') as f:
            gratuity_content = f.read()
        
        # Forbidden strings
        forbidden = ["0.50", "600590000", "Annex #"]
        
        for forbidden_str in forbidden:
            # For "Annex #", check with regex to catch any number
            if forbidden_str == "Annex #":
                pattern = r'Annex #\d+'
                assert not re.search(pattern, wage_delay_content), f"Found hardcoded '{forbidden_str}' pattern in wage_delay.py"
                assert not re.search(pattern, gratuity_content), f"Found hardcoded '{forbidden_str}' pattern in gratuity.py"
            else:
                assert forbidden_str not in wage_delay_content, f"Found hardcoded '{forbidden_str}' in wage_delay.py"
                assert forbidden_str not in gratuity_content, f"Found hardcoded '{forbidden_str}' in gratuity.py"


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
    
    def test_employer_workers_omitted_raises_error(self):
        """employer_workers omitted -> TypeError."""
        with pytest.raises(TypeError):
            check_wage_delay(
                wage_month_end=date(2024, 10, 31),
                as_of_date=date(2024, 11, 10),
                paid_date=None,
                amount_due=5000,
                amount_received=0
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
