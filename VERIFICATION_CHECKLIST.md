# Manual Verification Checklist

Before trusting the extracted rules, manually verify these critical values in the PDFs:

## Open These Files

1. `knowledge/sources/labour-law-33-2021.pdf`
2. `knowledge/sources/exec-regs-cabinet-1-2022.pdf`  
3. `knowledge/sources/wps-ministerial-resolution-340-2026.pdf`

## Verify Each Item

### Gratuity (Federal Decree-Law 33/2021)

- [ ] **Article 51, Clause 3**: 21 days per year (first 5 years), 30 days per year (after 5 years)
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 51, Clause 2**: Minimum 1 year continuous service required
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 51, Clause 6**: Cap = 2 years' wage
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 67**: Year = 365 days, Month = 30 days
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 51, Clause 5**: Use last basic wage
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 51, Clause 2**: No "resignation before 2 years" exclusion
  - Confirmed: Yes / No
  - Notes: _____________________________

### WPS (Ministerial Resolution 340/2026)

- [ ] **Article 1, Clause 1**: Payment due on 1st of following month
  - Page: _____
  - Exact text: _____________________________

- [ ] **Annex, Day 16**: Auto registration for 25+ workers
  - Page: _____
  - Exact text: _____________________________

- [ ] **Annex, Day 21**: Executive instrument for <50 workers
  - Page: _____
  - Exact text: _____________________________

### Disputes (Federal Decree-Law 33/2021)

- [ ] **Article 54, Clause 9**: 2-year statute of limitations
  - Page: _____
  - Exact text: _____________________________

- [ ] **Article 54, Clause 2**: MOHRE decides up to AED 50,000
  - Page: _____
  - Exact text: _____________________________

## After Verification

Once all items above are checked:

1. Update `knowledge/rules.yaml`:
   - Change `status: null` → `status: verified` for confirmed values
   - Add exact page references
   - Add any notes about interpretation

2. Mark in rules.yaml:
   ```yaml
   verification_status: "PARTIALLY_VERIFIED"
   verified_by: "your_name"
   verified_date: "2026-12-19"
   ```

3. Commit with message:
   ```
   Verify critical legal values against source PDFs
   
   Manually checked:
   - Gratuity: Art 51 (21/30 days, 1yr min, 2yr cap)
   - WPS: Res 340 Art 1 (1st of month)
   - Disputes: Art 54 (2yr limit)
   
   All values match official sources.
   ```

## Notes

- If a value does NOT match what Kiro extracted, the official PDF is correct
- Document any ambiguities or unclear clauses
- For interpretations (like "wage" including allowances), cite Article 1 definitions
