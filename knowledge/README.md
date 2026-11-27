# WorkRight Knowledge Base

## Purpose

This directory contains the legal rules and primary sources that power WorkRight's deterministic rules engine.

## ⚠️ CRITICAL: Verification Required

**STATUS: UNVERIFIED DRAFT**

All values in `rules.yaml` are placeholders based on secondary sources. Before using WorkRight:

1. Obtain the official text of **UAE Federal Decree-Law No. 33 of 2021** (Labour Law)
2. Obtain the **Executive Regulations** for the Labour Law
3. Obtain the **Cabinet Resolution** on the Wage Protection System (WPS)
4. Verify EVERY article number, percentage, day count, and threshold
5. Update `rules.yaml` with correct citations

## Required Sources

### Primary Sources (must have)
- [ ] UAE Federal Decree-Law No. 33 of 2021 (English translation)
- [ ] Executive Regulations (English translation)
- [ ] WPS Cabinet Resolution (number and date TBD)
- [ ] MOHRE Ministerial Decisions on implementation

### Official Resources
- MOHRE website: https://mohre.gov.ae
- MOHRE helpline: 80060
- UAE Labor Law portal: https://u.ae (search for labor law)

### Where to Find Them
1. **UAE Official Gazette** - Published laws and regulations
2. **MOHRE website** - Employment contracts section, guides
3. **Dubai Courts** - Labor court information
4. **UAE Portal (u.ae)** - Consolidated government information

## Structure of rules.yaml

```yaml
version: "X.Y.Z"
last_updated: "YYYY-MM-DD"
verification_status: "VERIFIED" | "UNVERIFIED"

[rule_category]:
  citation: "Article X, [Law Name]"
  [rules...]
```

Every rule must include:
- Exact article number
- Source law/regulation name
- Verification date

## How to Use in Code

```python
import yaml

with open('knowledge/rules.yaml', 'r', encoding='utf-8') as f:
    rules = yaml.safe_load(f)

# Always check verification status
if rules['verification_status'] != 'VERIFIED':
    raise Exception("Cannot use unverified rules in production")

# Access rules with citations
gratuity_rules = rules['gratuity']
citation = gratuity_rules['citation']
days_per_year = gratuity_rules['calculation']['years_1_to_5']['days_per_year']
```

## Testing Strategy

For each rule:
1. Create worked examples from official MOHRE guidance
2. Write unit tests with known inputs and expected outputs
3. Document any edge cases or ambiguities
4. Flag TODOs for rules that need clarification

## Important Legal Questions to Resolve

1. **Gratuity cap**: Is there a maximum (e.g., 2 years' salary)? Which article?
2. **Probation period**: 3 months or 6 months? Does it vary by worker category?
3. **Resignation gratuity**: Exact percentages for 2-3 years, 3-5 years? Article number?
4. **Overtime rates**: Are night hours 10pm-4am? Different rate for Fridays?
5. **Complaint deadlines**: Statute of limitations for filing labor disputes?
6. **WPS delay threshold**: What constitutes a violation? 1 day late, or grace period?

## Sample Contracts

Add sanitized (anonymized) sample contracts to `eval/` for testing:
- Standard limited contract
- Unlimited contract
- Contract with inconsistencies (for testing detection)
- MOHRE official employment offer template

Do NOT commit real contracts with personal information.

## Languages

All official sources must be in Arabic (authoritative) or official English translations.

For worker-facing translations (Hindi, Urdu, Bengali, etc.), the LLM translates from verified English text.

## Updates

When rules.yaml is updated:
1. Increment version number (semantic versioning)
2. Update `last_updated` date
3. Document changes in git commit message
4. Re-run full test suite
5. Update affected code/tests

## Contact for Official Guidance

- **MOHRE Call Center**: 80060 (Arabic, English)
- **MOHRE Website**: mohre.gov.ae
- **Email**: For competition: createaiagents@dubaichamber.com
