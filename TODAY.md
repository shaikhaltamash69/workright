# Today's Action Items (30 Minutes)

**Date**: Day 1
**Goal**: Registration + Setup + Spec

---

## ✅ DONE: Project Structure
- [x] Repository created: `c:\Users\Admin\Desktop\workright`
- [x] Agent rules configured (`.kiro/steering/AGENTS.md`)
- [x] Legal knowledge base template (`knowledge/rules.yaml`)
- [x] Python package structure
- [x] Documentation written
- [x] Initial commit made

---

## ⏳ TO DO: Competition Admin (10 minutes)

### 1. Register on Portal
- [ ] Go to Dubai Chamber AI Hackathon registration page
- [ ] Fill in:
  - Category: **Student**
  - UAE Company: **No**
  - Stage: **Idea only**
  - Description: *"AI assistant helping UAE migrant workers understand employment contracts, calculate gratuity, detect wage delays, and file MOHRE complaints"*
- [ ] Submit registration
- [ ] Save confirmation email

### 2. Email Organizers
- [ ] Send to: **createaiagents@dubaichamber.com**
- [ ] Subject: "WorkRight - Deadline and Requirements Inquiry"
- [ ] Body (copy from `QUICK_START.md`)
- [ ] Ask:
  1. Exact deadline (news says December, portal says January)
  2. Can description be edited later?
  3. Final submission format?

---

## ⏳ TO DO: Development Setup (10 minutes)

### 3. Create Python Environment
```powershell
cd c:\Users\Admin\Desktop\workright
python -m venv venv
venv\Scripts\activate
pip install --upgrade pip
pip install fastapi uvicorn pyyaml pydantic pytest pytest-cov python-dotenv
```

**Check it worked:**
```powershell
pytest --version
python -c "import yaml; print('OK')"
```

### 4. Configure API Keys
```powershell
cp .env.example .env
# Edit .env in Notepad and add ONE of:
#   OPENAI_API_KEY=sk-...
#   ANTHROPIC_API_KEY=sk-ant-...
```

### 5. Push to GitHub
```powershell
# Option A: GitHub CLI
gh repo create workright --public --source=. --remote=origin --push

# Option B: Manual
# 1. Create repo on github.com
# 2. Then run:
git remote add origin https://github.com/YOUR_USERNAME/workright.git
git push -u origin main
```

---

## ⏳ TO DO: Generate Spec (10 minutes)

### 6. Create Requirements, Design, and Tasks in Kiro

**Paste this into Kiro:**

```
Read .kiro/steering/AGENTS.md and review the project structure in c:\Users\Admin\Desktop\workright.

Create a complete Kiro spec for WorkRight with:

1. requirements.md
   - User story: Migrant worker needs to calculate end-of-service gratuity
   - User story: Worker needs to check if wages are delayed (WPS violation)
   - User story: Worker uploads offer letter + contract + payslip to find inconsistencies
   - User story: Worker generates a complaint pack for MOHRE filing
   - For each: acceptance criteria, edge cases, out-of-scope items

2. design.md
   - Architecture: Upload → OCR (local) → Redaction (PII removal) → LLM Extraction (structured) → Rules Engine (Python) → Report → Voice/Text output
   - Privacy: redact passport, ID, phone BEFORE LLM sees text
   - Rules: gratuity, wage_delay, contract_check are deterministic Python functions, NOT LLM decisions
   - Citations: every legal statement must cite article from knowledge/rules.yaml
   - Tech stack: FastAPI, Pydantic schemas, PaddleOCR/Tesseract, pytest, plain HTML/JS frontend

3. tasks.md
   - Task 1: Gratuity engine (app/rules/gratuity.py + tests)
   - Task 2: Wage delay detection (app/rules/wage_delay.py + tests)
   - Task 3: Contract consistency checks (app/rules/contract_checks.py + tests)
   - Task 4: OCR pipeline + redaction (app/intake/)
   - Task 5: LLM field extraction (app/agent/)
   - Task 6: Agent loop integration
   - Task 7: Complaint pack generator (app/complaint/)
   - Task 8: Web UI + mobile upload (web/)
   - Task 9: Voice interface Hindi/Urdu (app/voice/)
   - Task 10: Evaluation suite (eval/)

Don't write code yet. Create the spec files in .kiro/ so I can review them.
```

**After Kiro generates the spec:**
- [ ] Read `requirements.md` - does it match the 4 MVP jobs?
- [ ] Read `design.md` - is privacy enforced? Are rules deterministic?
- [ ] Read `tasks.md` - is the order correct (rules → intake → agent → UI)?

If yes:
```powershell
git add .kiro/
git commit -m "Add project specification (requirements, design, tasks)"
git push
```

---

## 🔴 CRITICAL: Legal Research (Start Today, Finish Tomorrow)

**You cannot code accurate rules without official sources.**

### Find These Documents:
- [ ] UAE Federal Decree-Law No. 33 of 2021 (English full text)
- [ ] Executive Regulations for Labour Law
- [ ] Cabinet Resolution on WPS (number TBD)
- [ ] MOHRE standard employment contract template

### Where to Look:
1. **UAE Official Gazette**: Search for "Federal Decree-Law 33 2021"
2. **u.ae (UAE Portal)**: Government information portal
3. **mohre.gov.ae**: Ministry website, Employment Contracts section
4. **Dubai Courts (dc.gov.ae)**: Labor law information

### As You Read:
Open `knowledge/rules.yaml` and verify each TODO:
- Gratuity: 21 days vs 30 days (Article 51)
- Resignation gratuity: percentages for 2-3 years, 3-5 years
- Probation period: 3 months or 6 months?
- WPS payment deadline: 10th of month?
- Gratuity cap: is there a 2-year salary maximum?

**Update citations and mark verified.**

---

## End of Day 1 Checklist

- [ ] Registered for hackathon
- [ ] Emailed organizers
- [ ] Python environment working
- [ ] GitHub repo pushed
- [ ] Kiro spec generated and reviewed
- [ ] Started legal research (found at least 1 official source)

**If all done**: Celebrate! You're ahead of schedule.

**Tomorrow (Day 2)**:
- Finish verifying legal rules in `knowledge/rules.yaml`
- Implement Task 1: Gratuity calculation engine
- Test it with hand-calculated examples
- Commit and push

---

## Notes / Questions

[Space for your notes as you work through these steps]

---

## Time Tracking

| Task | Planned | Actual | Notes |
|------|---------|--------|-------|
| Registration | 5 min | | |
| Email | 2 min | | |
| Python setup | 10 min | | |
| GitHub push | 3 min | | |
| Kiro spec | 10 min | | |
| **Total** | **30 min** | | |

Actual time will vary. If something takes longer, that's normal. Keep going.
