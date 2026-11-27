# Prompt 1 for Kiro - Knowledge Base Extraction and Verification

**Copy this entire prompt and paste into Kiro:**

---

Read .kiro/steering/AGENTS.md. Task: knowledge base only, no feature code.

Only legal sources allowed (knowledge/sources/): labour-law-33-2021.pdf (Decree-Law 33/2021, amended),
exec-regs-cabinet-1-2022.pdf, wps-ministerial-resolution-340-2026.pdf.

1. Extract each PDF to knowledge/sources/text/<name>.txt using pypdf, with page markers. Never edit the PDFs.
2. Rewrite knowledge/rules.yaml. Every rule has: value, source_file, article, clause, status
   (verified | interpretation | null). Take values ONLY from the extracted text, never from memory.
   If not found: null + TODO.
3. Apply these corrections:
   GRATUITY (Law Art 51, Art 67)
   - Art 67: year = 365 days, month = 30 days. daily wage = basic/30.
   - days_earned = 21 x service_days/365 (first 5 years) + 30 x service_days/365 beyond 5 years (proportional, Art 51(3)).
   - Eligible only with >= 365 days continuous service (51(2)). Unpaid absence days excluded (51(4)). Use last basic wage (51(5)).
   - Cap: total <= two years' wage (51(6)). "Wage" in Art 1 includes allowances, so cap = 24 x total monthly wage.
     status: interpretation.
   - Resignation = same gratuity, no reduction. No forfeiture on dismissal (Art 39(1)(g); 51(2) has no exception).
     Remove every "Article 120" reference (the law has 74 articles).
   - Allowed deductions from gratuity: Exec Regs Art 29 list, 3-month window.
   - Unused annual leave paid in cash on basic salary (Law Art 29(9), Exec Regs Art 19(2)).
   - Part-time/sharing: Exec Regs Art 30 formula. Temporary or under 1 year: none. Out of MVP scope, route.
   WAGES (Resolution 340 is a MINISTERIAL resolution, not Cabinet)
   - Due on the 1st of the following month (Art 1(1)). The 85% rule (Art 2) is employer compliance only
     and does not reduce the worker's right to full wage.
   - Annex timeline with its conditions: day 2 warnings; day 5 permit suspension; day 11 fine + Third Category only
     for repeat within 6 months; day 16 auto dispute registration only for 25+ workers; day 21 executive instrument
     for under 50 workers; prosecution referral only for repeat, 50+ workers. Fine amounts: null (Cabinet Res 21/2020 not in sources).
     Art 6 procedural guide: null.
   DISPUTES
   - Art 54(9): no claim after 2 years from end of the work relationship. Art 54(2): MOHRE decides claims up to AED 50,000.
     Exec Regs Art 31(2) says 14 days to refer to court; mark conflict, law prevails, status verify.
   - Art 53: pay within 14 days of contract end. Art 45(1): leave without notice requires notifying MOHRE 14 working days before.
   CONTRACT
   - Mandatory fields from Exec Regs Art 10(1). Probation max 6 months, once per employer, 14 days written notice (Art 9).
   - Notice 30-90 days (Art 43). No 3-year contract cap (Art 8(3) amended). Checks: no recruitment fees (Art 6(4)),
     no withheld documents (Art 13(2)), Arabic prevails (Art 66), two copies (Art 8(1)), salary components must sum to total.
   - Overtime: max 2h/day, 144h per 3 weeks, +25%, +50% between 10pm-4am (Art 19). Leave: 30 days/year,
     2 days/month for 6-12 months service (Art 29).
   - Routing: Art 3(2) excludes government employees, armed forces/police/security, domestic workers.
   - DELETE invented values: 60-day complaint threshold, 14-day MOHRE response target, friday_rest, under_6_months leave.
4. Update knowledge/README.md and sources/README.md: list the 3 files, say what is still missing.
5. Fix tests/test_gratuity.py:
   - Build dates with timedelta(days=365*n) so years are exact. Keep examples: basic 7000/3y = 14700, 10000/3y = 21000.
   - Partial-year expected value from the formula above (e.g. 1277 days, basic 8000 = 19,592).
   - Delete test_termination_for_cause_no_gratuity; replace with: dismissal still pays gratuity.
   - Resignation: >=1y full, <1y zero. Add a cap test (24 x total wage). Keep one test where a null rule raises RuleNotVerifiedError.

Show me the diff before committing. Do not implement gratuity.py yet.

---

**After Kiro shows you the diff, review it and approve if correct.**
