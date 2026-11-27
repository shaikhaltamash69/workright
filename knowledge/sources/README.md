# Legal Sources for WorkRight

## Required Official Documents

Place official legal documents in this folder for verification of `../rules.yaml`.

### Priority Documents

1. **UAE Federal Decree-Law No. 33 of 2021** (Labour Law)
   - Full English translation
   - Official source: UAE Official Gazette or MOHRE website
   - Needed for: Gratuity (Article 51), contracts, working hours, leave

2. **Cabinet Resolution No. 340 of 2026** (WPS)
   - Wage Protection System regulations
   - Payment deadlines and penalties
   - Needed for: Wage delay detection

3. **Executive Regulations for Federal Decree-Law No. 33 of 2021**
   - Implementation details
   - Clarifications on ambiguous law points

### Where to Obtain

- **UAE Official Gazette**: Primary source for all federal laws
- **MOHRE Website**: https://mohre.gov.ae
  - Employment Contracts section
  - Labour Relations resources
  - FAQs and guides
- **UAE Portal**: https://u.ae
  - Search: "Federal Decree-Law 33 of 2021"
- **MOHRE Helpline**: 80060 (can direct to official documents)

### Verification Checklist

For each rule in `rules.yaml` that needs verification:

#### Gratuity (Article 51)
- [ ] 21 days per year for years 1-5: **Article/Page**: _____
- [ ] 30 days per year after year 5: **Article/Page**: _____
- [ ] Resignation gratuity percentages: **Article/Page**: _____
- [ ] 2021 law grants gratuity on resignation: **Confirmed**: Yes/No
- [ ] Maximum cap (if any): **Article/Page**: _____

#### WPS (Resolution 340/2026)
- [ ] Payment deadline (1st of month): **Article/Page**: _____
- [ ] Grace period or immediate escalation: **Article/Page**: _____
- [ ] Worker complaint threshold: **Article/Page**: _____

#### Working Hours
- [ ] Standard hours per day: **Article/Page**: _____
- [ ] Standard hours per week: **Article/Page**: _____
- [ ] Overtime rates: **Article/Page**: _____
- [ ] Ramadan reduction: **Article/Page**: _____

#### Leave (Article 29?)
- [ ] Annual leave entitlement: **Article/Page**: _____
- [ ] Leave calculation for <6 months: **Article/Page**: _____
- [ ] Public holidays paid: **Article/Page**: _____

#### Probation
- [ ] Maximum probation period: **Article/Page**: _____
- [ ] Can it be extended: **Article/Page**: _____
- [ ] Notice during probation: **Article/Page**: _____

### After Verification

1. Update `../rules.yaml` with correct values
2. Add exact article numbers and page references
3. Change `verification_status` to `VERIFIED`
4. Update `last_updated` date
5. Document any ambiguities or edge cases found

### Notes

- Use only **official English translations** or verified Arabic-to-English translations
- If a value differs from common secondary sources, document why
- For ambiguous clauses, note the ambiguity and use the most worker-favorable interpretation
- Keep copies of verification notes for competition judges
