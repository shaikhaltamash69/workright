# WorkRight Knowledge Base

## Purpose

This directory contains verified legal rules extracted from official UAE government sources.

## ⚠️ VERIFICATION STATUS

**STATUS: EXTRACTED FROM SOURCE**

All values in `rules.yaml` are now extracted from the official legal documents in `knowledge/sources/`.

Values marked with `status: verified` have been extracted directly from the source PDFs.
Values marked with `status: interpretation` are reasonable interpretations based on definitions in the law.
Values marked with `status: null` are not yet found in available sources.

## Official Sources Available

### In This Repository

1. **labour-law-33-2021.pdf** - UAE Federal Decree-Law No. 33 of 2021 (Labour Law)
   - Full English translation
   - Covers: Gratuity (Art 51), Working Hours (Art 19), Leave (Art 29), Disputes (Art 54)
   - Time calculations (Art 67): Year = 365 days, Month = 30 days

2. **exec-regs-cabinet-1-2022.pdf** - Executive Regulations (Cabinet Resolution No. 1 of 2022)
   - Implementation details for the Labour Law
   - Covers: Contract requirements (Art 10), Probation (Art 9), Gratuity deductions (Art 29)

3. **wps-ministerial-resolution-340-2026.pdf** - Ministerial Resolution No. 340 of 2026
   - Wage Protection System regulations
   - Payment deadline: 1st of each month (Art 1)
   - Delay consequences timeline (Annex)

### Extracted Text Files

All PDFs have been extracted to `knowledge/sources/text/` with page markers for verification.

### Still Missing

- **Cabinet Resolution No. 21 of 2020** - WPS fine amounts (referenced in Resolution 340)
- **Federal Decree-Law No. 20 of 2023** - Amendments to Law 33/2021 (to confirm current version)
- **MOHRE Consolidated Labour Law** - If available, would show all amendments integrated
- **WPS Procedural Guide** - Article 6 of Resolution 340 references this

## Verification Process

### Completed

✅ Article 51 (Gratuity): 21 days first 5 years, 30 days after, 1 year minimum, 2-year cap
✅ Article 67 (Time): 365 days/year, 30 days/month
✅ Article 54 (Disputes): 2-year statute of limitations
✅ Resolution 340 Article 1: Payment due on 1st of month
✅ Annex timeline: Day 16 (25+ workers), Day 21 (<50 workers)

### Needs Manual Review

- Cross-check Article 51 interpretations (resignation = full gratuity, no Article 120)
- Verify cap calculation (wage = basic + allowances from Art 1)
- Review Exec Regs Article 29 for complete deduction list
- Extract complete Article 10(1) mandatory contract fields

## How to Use

1. `rules.yaml` loads values into the application
2. Each value includes: source_file, article, clause, status
3. Functions should raise `RuleNotVerifiedError` if status is `null`
4. Citations in output should reference the article numbers

## Updates

When official sources are obtained:
1. Add PDF to `knowledge/sources/`
2. Run `scripts/extract_pdfs.py` to extract text
3. Update `rules.yaml` with verified values
4. Change `verification_status` in rules.yaml
5. Update this README

---

**Last Updated**: 2026-12-19  
**Sources**: 3 official documents  
**Missing**: 4 supplementary documents
