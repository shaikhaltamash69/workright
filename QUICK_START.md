# WorkRight - Quick Start (30 Minutes)

## Right Now (5 minutes)

### 1. Register for the Hackathon
Go to the Dubai Chamber AI Hackathon portal and register with:
- **Category**: Student
- **UAE Company**: No
- **Stage**: Idea only

### 2. Send This Email
To: **createaiagents@dubaichamber.com**

```
Subject: WorkRight Submission - Deadline Inquiry

I'm registering for the AI Agents Hackathon with WorkRight 
(AI assistant for UAE migrant worker labor rights).

Questions:
1. Exact registration and submission deadline?
2. Can stage/description be edited after registration?
3. Final submission format requirements?

Thanks,
[Your name and contact]
```

## Set Up Development (15 minutes)

### 1. Create Virtual Environment
```powershell
cd c:\Users\Admin\Desktop\workright
python -m venv venv
venv\Scripts\activate
pip install --upgrade pip
```

### 2. Install Core Dependencies (Minimal First)
```powershell
# Start with just these for Day 1
pip install fastapi uvicorn pyyaml pydantic pytest pytest-cov
```

### 3. Configure Environment
```powershell
cp .env.example .env
# Edit .env and add your OpenAI or Anthropic API key
```

### 4. Test Setup
```powershell
pytest --version
python -c "import yaml; print('YAML OK')"
python -c "from pydantic import BaseModel; print('Pydantic OK')"
```

### 5. Push to GitHub
```powershell
# Create repo on GitHub first (via web or gh CLI)
git add .
git commit -m "Initial WorkRight project structure"
git branch -M main
git remote add origin https://github.com/yourusername/workright.git
git push -u origin main
```

## Generate the Spec (10 minutes)

### In Kiro, paste this prompt:

```
Read .kiro/steering/AGENTS.md and review the project structure.

Create a complete Kiro spec for WorkRight:

1. requirements.md: User stories for the 4 MVP jobs with acceptance criteria:
   - contract_check: Worker uploads offer + contract + payslip, system flags inconsistencies
   - gratuity: Worker enters employment dates and salary, system calculates EOSG
   - wage_delay: Worker enters payment history, system checks WPS violations
   - complaint_pack: System generates MOHRE filing documents

2. design.md: Technical architecture showing:
   - Upload → OCR → Redaction (remove PII) → LLM Extraction → Rules Engine → Report
   - Privacy-first design (local OCR, no data retention)
   - Deterministic rules in Python (not LLM decisions)
   - Citation requirement for all legal statements

3. tasks.md: Break down into tasks following this order:
   Task 1: Gratuity calculation engine + tests
   Task 2: Wage delay detection + tests  
   Task 3: Contract consistency checks + tests
   Task 4: OCR + redaction pipeline
   Task 5: LLM field extraction
   Task 6: Agent loop integration
   Task 7: Complaint pack generator
   Task 8: Web UI + mobile upload
   Task 9: Voice interface (Hindi/Urdu)
   Task 10: Evaluation suite

Don't write code yet. I need to review the spec first.
```

## Today's Goal

By end of Day 1, you should have:
- ✅ Registered for competition
- ✅ Emailed organizers
- ✅ Development environment ready
- ✅ Spec reviewed and approved
- ⬜ Started collecting UAE Labour Law sources

## Critical: Legal Research Starts Now

While the agent can write code, YOU must verify the law. See `knowledge/README.md` for sources to find.

**Do NOT code legal rules until you have the official documents.**

## Tomorrow (Day 2)

Once you have the Labour Law text:
1. Verify gratuity rules in `knowledge/rules.yaml`
2. Ask agent: "Implement Task 1: gratuity calculation engine"
3. Test it yourself with hand-calculated examples
4. Commit if correct

## Questions?

- Project structure: See `README.md`
- Development workflow: See `GETTING_STARTED.md`
- Legal verification: See `knowledge/README.md`
- Agent rules: See `.kiro/steering/AGENTS.md`

**Next step: Generate the spec (prompt above) ↑**
