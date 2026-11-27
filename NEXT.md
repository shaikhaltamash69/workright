# 🎯 What To Do Right Now

## ⚡ 2-Minute Task: Add Your Groq API Key

1. **Open this file in Notepad:**
   ```
   c:\Users\Admin\Desktop\workright\.env
   ```

2. **Find line 4:**
   ```
   GROQ_API_KEY=your-groq-api-key-here
   ```

3. **Replace with your actual key:**
   - Go to: https://console.groq.com/keys
   - Copy your key (starts with `gsk_`)
   - Paste it in the .env file
   - Save

4. **Test it works:**
   ```powershell
   cd c:\Users\Admin\Desktop\workright
   .\venv\Scripts\Activate.ps1
   python test_groq_setup.py
   ```

   Should see: `✅ All systems ready!`

---

## 🔀 Choose Your Path

### Path A: Spec-Driven (Recommended for Competition)

**Why**: Judges want to see clear requirements and architecture. The spec shows you've thought through the design.

**Next prompt for Kiro:**
```
Read .kiro/steering/AGENTS.md and review the WorkRight project structure.

Create a complete Kiro spec:

1. requirements.md
   User stories for 4 MVP features:
   - contract_check: Upload offer + contract + payslip, detect inconsistencies
   - gratuity: Calculate end-of-service gratuity with article citations
   - wage_delay: Check WPS payment timeline, detect violations
   - complaint_pack: Generate MOHRE filing documents

2. design.md
   Architecture: Upload → OCR → Redact PII → LLM Extract → Rules Engine → Report
   Key principles: privacy-first, deterministic rules, citation-required

3. tasks.md
   Break into 10 tasks following the build order in GETTING_STARTED.md

Don't code yet. Create spec files in .kiro/ for my review.
```

**Time**: 10 min to generate, 10 min to review

---

### Path B: Dive Into Coding (Faster Prototype)

**Why**: You understand the domain well, want to see working code ASAP.

**Next prompt for Kiro:**
```
I want to start with the gratuity calculation engine (Task 1).

Based on knowledge/rules.yaml, create:
1. app/rules/gratuity.py - Main calculation logic
2. tests/test_gratuity.py - Comprehensive tests

Requirements:
- Read rules from YAML (don't hardcode)
- Handle partial years (proration)
- Handle resignation before 5 years (percentage reductions)
- Return structured result with: amount, breakdown, citations
- Write tests FIRST with at least 5 scenarios

Show me the test cases before implementation.
```

**Time**: Agent writes in 5-10 min, you review/test

---

## 📂 Project Status

```
✅ Structure created
✅ Agent rules configured
✅ Python environment ready
✅ Groq configured (needs your key)
⬜ Legal rules verified (do this ASAP)
⬜ Spec or first code
```

## 📖 Documentation Map

| File | Purpose | Read When |
|------|---------|-----------|
| **NEXT.md** (this file) | What to do right now | Now |
| **SETUP_COMPLETE.md** | Environment setup guide | Just completed ✅ |
| **QUICK_START.md** | 30-min overview | Before starting |
| **GETTING_STARTED.md** | Full development guide | For detailed workflow |
| **TODAY.md** | Day 1 checklist | Track progress |
| **.kiro/steering/AGENTS.md** | Agent behavior rules | Before asking agent to code |
| **knowledge/rules.yaml** | Legal rules (UNVERIFIED) | Before coding rules |

## ⚠️ Before You Code Legal Rules

The `knowledge/rules.yaml` file has TODOs. You MUST verify these against official UAE Labour Law:

**Critical questions:**
- Gratuity: 21 days for years 1-5, 30 days after? (Article 51)
- Resignation: What percentages for 2-3 years, 3-5 years?
- Probation: 3 months or 6 months?
- Gratuity cap: Is there a maximum (e.g., 2 years' salary)?

**Where to find answers:**
- UAE Federal Decree-Law No. 33 of 2021 (official text)
- MOHRE website: https://mohre.gov.ae
- Contact MOHRE: 80060

Don't trust secondary sources (blogs, random websites) for legal numbers.

## 🎓 Learning Resources

If you're new to any tech:

- **FastAPI**: https://fastapi.tiangolo.com/tutorial/
- **Pydantic**: https://docs.pydantic.dev/
- **Pytest**: https://docs.pytest.org/
- **Groq**: https://console.groq.com/docs/quickstart

## 💬 Working with Kiro

**Good prompts:**
- "Show me test cases first"
- "Explain this design decision"
- "This failed tests, here's the error: [paste error]"

**Less good:**
- "Make it work" (too vague)
- "Add all features" (scope creep)
- Accepting code without testing it yourself

Remember: **You're the architect, Kiro is the typist.**

## ⏱️ Time Estimate

If you have 2 weeks (Dec 19 - Jan 2):

| Phase | Days | Hours | What |
|-------|------|-------|------|
| Week 1 | 1-7 | 30-35h | Rules engine + OCR + LLM extraction |
| Week 2 | 8-13 | 20-25h | Web UI + Voice + Testing |
| Final | 14 | 4-6h | Demo video + submission |

**Total**: ~55-65 hours = 4-5 hours/day

## 🚀 Once Your API Key is Added

You're 100% ready to build. Pick Path A or Path B above and start!

**Your Groq limits are perfect for MVP:**
- 30 LLM requests/min = plenty for testing
- 20 Whisper requests/min = ~20 voice queries/min
- Tokens: 6K/min for LLM = ~100 contract analyses/hour

---

## 🆘 Stuck?

1. Check `SETUP_COMPLETE.md` troubleshooting section
2. Run `pytest -v` to see what's failing
3. Read the error message carefully
4. Try a simpler version first

---

**Current status**: Environment ready, waiting for your Groq API key ⚡

**Next**: Add key → test → choose path → build! 🚀
