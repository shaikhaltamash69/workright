# Prompt 2 for Kiro - Implement Gratuity Calculation

**Use this after reviewing and approving Prompt 1's changes:**

---

Implement app/rules/gratuity.py to pass tests/test_gratuity.py. Load all values from knowledge/rules.yaml.
Return GratuityResult (amount, days_earned, daily_wage, basic_salary_used, citation, breakdown, cap_applied, warning).
If a cap is needed but total monthly wage is not provided, return a warning and do not guess.
Run pytest and show the output.

---

**After implementation, run:**
```bash
pytest tests/test_gratuity.py -v
```

**All tests should pass.**
