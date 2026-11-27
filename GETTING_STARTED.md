# Getting Started with WorkRight Development

## Immediate Actions (Day 1)

### 1. Competition Registration
- [ ] Register at the Dubai Chamber AI Hackathon portal
- [ ] Fill in: Student status, no UAE company, Idea stage
- [ ] Note: Portal says January, news says December - register NOW

### 2. Email MOHRE/Chamber
Send to: **createaiagents@dubaichamber.com**

```
Subject: WorkRight - Registration Deadline and Requirements Clarification

Dear Dubai Chamber AI Hackathon Team,

I am registering for the AI Agents Hackathon with a project called WorkRight 
(AI assistant for migrant worker labor rights in the UAE).

Could you please clarify:
1. What is the exact registration and submission deadline?
2. Can the project stage and description be edited after initial registration?
3. Are there specific requirements for the final submission format?

Thank you,
[Your Name]
[Your Contact]
```

### 3. Initialize Git Repository

```bash
cd c:\Users\Admin\Desktop\workright
git init
git add .
git commit -m "Initial project structure"

# Create GitHub repo (via GitHub website or gh CLI)
gh repo create workright --public --source=. --remote=origin
git push -u origin main
```

### 4. Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
pytest --version
python -c "import fastapi; print('FastAPI installed')"
```

### 5. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your API keys
# For now, you can use OpenAI or Anthropic for LLM
# TTS can be added later (not critical for MVP)
```

## Legal Research (Days 1-3)

### Critical: Collect Official Sources

You MUST verify every legal rule before coding calculations. The `knowledge/rules.yaml` file is currently **UNVERIFIED**.

#### Where to Find UAE Labour Law

1. **UAE Official Gazette** (ar-ae.facebook.com/TheOfficialGazette.UAE)
2. **UAE Government Portal**: https://u.ae
   - Search: "Federal Decree-Law 33 of 2021"
3. **MOHRE Website**: https://mohre.gov.ae
   - Employment Contracts section
   - FAQs and guides
4. **Dubai Courts**: https://www.dc.gov.ae
   - Labor court information

#### Documents to Obtain

- [ ] UAE Federal Decree-Law No. 33 of 2021 (full text, English)
- [ ] Executive Regulations for Labour Law
- [ ] Cabinet Resolution on Wage Protection System (WPS)
- [ ] MOHRE standard employment contract template
- [ ] MOHRE gratuity calculation guide (if available)

#### Questions to Answer

Review `knowledge/README.md` for the full list. Priority questions:

1. **Gratuity calculation**: Exact formula, caps, resignation reductions
2. **Probation period**: 3 or 6 months? Variations by worker type?
3. **WPS delay threshold**: What constitutes a violation?
4. **Complaint filing**: Deadlines, required documents

#### How to Verify

For each rule in `rules.yaml`:
1. Find the article in the official law text
2. Update the citation with the exact article number
3. Confirm the values (days, percentages, thresholds)
4. Mark the rule as verified in your notes

Once ALL rules are verified:
```yaml
verification_status: "VERIFIED"
last_updated: "2024-12-XX"
```

## Development Workflow (Kiro + Agent)

### Your Role: Architect and Verifier

- **You decide**: structure, legal rules, priorities
- **Agent writes**: code following `AGENTS.md` rules
- **You test**: every feature before moving on

### How to Work with the Agent

#### 1. Start with the Spec (Don't Code Yet)

**Prompt for Kiro:**
```
Read .kiro/steering/AGENTS.md and the knowledge base structure.

Create a Kiro spec for WorkRight:
- requirements.md: User stories for the 4 MVP jobs (contract_check, gratuity, wage_delay, complaint_pack) with clear acceptance criteria
- design.md: Architecture diagram showing the flow from upload → OCR → redaction → LLM extraction → rules engine → report → voice output
- tasks.md: Break down the build order from GETTING_STARTED.md into individual tasks

Don't write code yet. I need to review the spec first.
```

**Review the spec carefully:**
- Does it follow the non-negotiable design rules?
- Are the legal rules deterministic (in Python, not LLM)?
- Is privacy enforced (redaction before LLM)?
- Are citations required for every legal output?

#### 2. Implement ONE Task at a Time

**Example first task prompt:**
```
Implement Task 1: Gratuity calculation engine

Requirements:
- Read rules from knowledge/rules.yaml (don't hardcode)
- Function signature: calculate_gratuity(start_date, end_date, basic_salary, termination_reason) -> GratuityResult
- GratuityResult includes: amount, calculation_breakdown, citations, warnings
- Handle partial years (proration)
- Handle resignation before 5 years (percentage reductions)
- Write tests FIRST with worked examples

Create:
1. app/rules/gratuity.py
2. tests/test_gratuity.py

Show me the test cases before writing the implementation.
```

**After agent delivers:**
```bash
# Run tests
pytest tests/test_gratuity.py -v

# If it passes, commit
git add app/rules/gratuity.py tests/test_gratuity.py
git commit -m "Add gratuity calculation engine with tests"
```

#### 3. Test Each Module Yourself

Don't just trust the tests. Run manual checks:

```python
# Example: test gratuity with a real scenario
from app.rules.gratuity import calculate_gratuity
from datetime import date

result = calculate_gratuity(
    start_date=date(2020, 1, 1),
    end_date=date(2024, 6, 15),
    basic_salary=5000,
    termination_reason="resignation"
)

print(result.amount)  # Should match your hand calculation
print(result.breakdown)  # Should show step-by-step
print(result.citations)  # Should reference Article 51
```

If something is wrong, ask the agent to fix it. If it fails twice, explain the issue and ask for a different approach.

#### 4. Build Order (10 Steps)

| # | Task | Done When | Estimated Time |
|---|------|-----------|----------------|
| 1 | Gratuity calculation engine | Tests pass with 5+ scenarios | 4-6 hours |
| 2 | Wage delay detection | Tests pass with WPS timeline | 2-3 hours |
| 3 | Contract consistency checks | Flags known errors in test contracts | 4-6 hours |
| 4 | OCR + privacy redaction | 5 sample contracts redacted correctly | 6-8 hours |
| 5 | LLM field extraction | Extracts fields into Pydantic schema | 4-6 hours |
| 6 | Agent loop with tools | Full flow works in terminal | 6-8 hours |
| 7 | Complaint pack generator | PDF/text with facts, citations | 3-4 hours |
| 8 | Web UI + mobile upload | Works on your phone | 8-10 hours |
| 9 | Voice (Hindi/Urdu) | STT + TTS working | 6-8 hours |
| 10 | Evaluation + metrics | Accuracy table on test set | 4-6 hours |

**Total: 47-65 hours** (adjust based on your pace)

If you have 2 weeks (14 days), budget ~4-5 hours/day.

## Testing Strategy

### Unit Tests (Fast)

```bash
# Test rules engine only (no LLM, no OCR)
pytest tests/test_gratuity.py tests/test_wage_delay.py -v
```

### Integration Tests (Slower)

```bash
# Test full flow with sample contracts
pytest tests/integration/ -v --cov
```

### Manual Testing Checklist

For each feature:
- [ ] Run with valid input (should work)
- [ ] Run with invalid input (should fail gracefully)
- [ ] Run with edge cases (partial years, exactly 5 years, etc.)
- [ ] Check citations are present
- [ ] Check redaction worked (no PII in output)

## Common Issues and Solutions

### PaddleOCR Installation Issues

If PaddleOCR fails to install on Windows:
```bash
# Alternative 1: Use Tesseract
pip uninstall paddleocr paddlepaddle
pip install pytesseract
# Download Tesseract installer from GitHub

# Alternative 2: Use cloud OCR API
# AWS Textract, Google Vision, Azure Computer Vision
```

### LLM API Errors

```python
# Always handle API errors gracefully
try:
    response = llm.call(prompt)
except Exception as e:
    return {"error": "LLM unavailable", "fallback": "contact MOHRE 80060"}
```

### Git Merge Conflicts

```bash
# If you edit files while agent is working, conflicts may occur
# Keep it simple: finish one task before starting another
```

## What NOT to Do

### 1. Don't Invent Legal Rules
If a rule isn't in the official sources, leave a TODO and ask me. NEVER make up percentages or thresholds.

### 2. Don't Let the LLM Decide Law
The LLM explains and translates. The rules engine calculates. If you catch the agent putting legal logic in the LLM prompt instead of Python code, stop and correct it.

### 3. Don't Skip Tests
Every rules function must have tests. If the agent delivers code without tests, ask it to write them.

### 4. Don't Add Features Beyond MVP
The 4 jobs (contract_check, gratuity, wage_delay, complaint_pack) are enough. Resist adding "just one more thing."

### 5. Don't Commit Sensitive Data
Never commit real contracts, real personal information, or API keys. Check `.gitignore` before committing.

## Daily Checklist

### Morning
- [ ] Review yesterday's commits: `git log --oneline -5`
- [ ] Run full test suite: `pytest`
- [ ] Check which task is next in `tasks.md`

### During Development
- [ ] Activate venv: `venv\Scripts\activate`
- [ ] One task at a time
- [ ] Test before committing
- [ ] Clear commit messages

### Evening
- [ ] Push to GitHub: `git push`
- [ ] Update `tasks.md` with progress
- [ ] Note any blockers or questions for tomorrow

## Week 1 Milestones

- **Day 1-2**: Structure, legal research, gratuity engine
- **Day 3-4**: Wage delay, contract checks
- **Day 5-7**: OCR, redaction, LLM extraction

By end of Week 1, you should have:
- Verified legal rules in `knowledge/rules.yaml`
- Working rules engine (gratuity + wage delay + contract checks)
- OCR pipeline that redacts PII

## Week 2 Milestones

- **Day 8-9**: Agent loop, full flow in terminal
- **Day 10-11**: Web UI, mobile upload
- **Day 12-13**: Voice interface, evaluation
- **Day 14**: Demo video, submission

By end of Week 2:
- Working web app
- Voice interface (at least Hindi)
- Test results showing accuracy
- Demo video and pitch deck

## Resources

### Learning Resources
- FastAPI tutorial: https://fastapi.tiangolo.com/tutorial/
- Pydantic docs: https://docs.pydantic.dev/
- Pytest guide: https://docs.pytest.org/

### UAE Labor Law Resources
- MOHRE website: https://mohre.gov.ae
- UAE government portal: https://u.ae
- MOHRE helpline: 80060

### Competition Info
- Email: createaiagents@dubaichamber.com
- Keep checking for deadline announcements

## Need Help?

If stuck for more than 2 hours on something:
1. Try a different approach
2. Ask the agent to explain its reasoning
3. Search for similar examples (but don't copy code)
4. Simplify: can you solve a smaller version of the problem?

Remember: The goal is to learn and build something useful, not to build it perfectly. Focus on making the 4 core jobs work well.

## Next Steps

1. ✅ Project structure created
2. ⬜ Register for competition
3. ⬜ Email Dubai Chamber
4. ⬜ Set up Python environment
5. ⬜ Collect official legal sources
6. ⬜ Ask Kiro to generate the spec (requirements, design, tasks)
7. ⬜ Start Task 1: Gratuity engine

**Ready to generate the spec?** Use the prompt from section "Development Workflow → Start with the Spec" above.
