# ✅ Python Environment Setup Complete!

## What's Been Done

1. ✅ Virtual environment created: `venv/`
2. ✅ Dependencies installed:
   - FastAPI + Uvicorn (web framework)
   - Groq (LLM + Whisper STT)
   - gTTS (Google Text-to-Speech, free)
   - Pydantic (data validation)
   - PyYAML (rules parsing)
   - pytest (testing)

3. ✅ `.env` file created (needs your API key)

## 🔑 Add Your Groq API Key (2 minutes)

### Step 1: Open the .env file
```
c:\Users\Admin\Desktop\workright\.env
```

### Step 2: Find this line:
```
GROQ_API_KEY=your-groq-api-key-here
```

### Step 3: Replace with your actual key:
```
GROQ_API_KEY=gsk_your_actual_groq_key_here
```

### Step 4: Save the file

**Where to find your Groq API key:**
- Go to: https://console.groq.com/keys
- Copy your existing key, or create a new one

## 🧪 Test Your Setup

After adding your API key, run:

```powershell
cd c:\Users\Admin\Desktop\workright
.\venv\Scripts\Activate.ps1
python test_groq_setup.py
```

**Expected output:**
```
✓ GROQ_API_KEY found
🧪 Testing Groq API connection...
✓ Groq API working! Response: Hello from WorkRight!
✅ All systems ready!
```

If you see errors, the script will tell you how to fix them.

## 📋 Groq Model Configuration

Based on your Groq limits, WorkRight is configured to use:

### For LLM (Contract Analysis, Field Extraction)
- **Model**: `llama-3.3-70b-versatile`
- **Limits**: 30 req/min, ~6K tokens/min
- **Use case**: Extract fields from contracts, explain legal terms, translate

### For Speech-to-Text (Voice Input)
- **Model**: `whisper-large-v3-turbo`
- **Limits**: 20 req/min, 2K req/day, 7.2K audio seconds/hour
- **Use case**: Worker speaks in Hindi/Urdu, converts to text

### For Text-to-Speech (Voice Output)
- **Provider**: Google TTS (gTTS) - FREE
- **Languages**: Hindi, Urdu, Arabic, English, and more
- **Use case**: Read results back to worker in their language

**Note**: These limits are perfect for MVP development and testing. Each test user interaction will use 1-2 LLM requests and optionally 1 STT + 1 TTS request.

## 🎯 Next Steps

### Option A: Generate the Kiro Spec First (Recommended)
```
Open Kiro and paste this prompt:

Read .kiro/steering/AGENTS.md and the project structure.

Create a Kiro spec for WorkRight:
- requirements.md: 4 user stories (contract_check, gratuity, wage_delay, complaint_pack)
- design.md: Architecture (OCR → redact → LLM → rules → report)
- tasks.md: 10 implementation tasks

Don't write code yet. Create spec files in .kiro/ for review.
```

### Option B: Start Coding Right Away
If you want to jump straight in:

```powershell
# Ask Kiro to implement Task 1
"Implement the gratuity calculation engine based on knowledge/rules.yaml.
Create app/rules/gratuity.py and tests/test_gratuity.py.
Show me test cases first before implementation."
```

## 📚 Quick Reference

### Activate Environment (Always do this first)
```powershell
cd c:\Users\Admin\Desktop\workright
.\venv\Scripts\Activate.ps1
```

You'll see `(venv)` in your prompt when activated.

### Run Tests
```powershell
pytest
pytest -v  # verbose
pytest tests/test_gratuity.py  # specific test
```

### Start Development Server (later, when FastAPI app is ready)
```powershell
uvicorn app.main:app --reload
```

### Deactivate Environment (when done working)
```powershell
deactivate
```

## 🚨 Important: .env Security

The `.env` file contains your API key and is in `.gitignore` (won't be committed to Git).

**Never:**
- Commit `.env` to GitHub
- Share your API key publicly
- Hardcode API keys in Python files

**Always:**
- Use `.env.example` as a template (without real keys)
- Keep your `.env` file local only

## 📊 Development Workflow

```
Day 1 (Today):
├─ ✅ Python setup
├─ ⬜ Add Groq API key
├─ ⬜ Run test_groq_setup.py
├─ ⬜ Generate Kiro spec
└─ ⬜ Review and approve spec

Day 2:
├─ Verify legal rules in knowledge/rules.yaml
├─ Implement Task 1: Gratuity engine
└─ Test with hand calculations

Day 3-7:
├─ Wage delay detection
├─ Contract checks
├─ OCR + redaction
└─ LLM extraction

Day 8-14:
├─ Agent loop
├─ Web UI
├─ Voice interface
└─ Evaluation
```

## 🔍 Troubleshooting

### "GROQ_API_KEY not found"
- Make sure you saved the `.env` file after editing
- Check you're in the correct directory: `c:\Users\Admin\Desktop\workright`
- API key should start with `gsk_`

### "Module not found" error
- Make sure venv is activated (you should see `(venv)` in prompt)
- Run: `pip list` to see installed packages

### Groq API error "Invalid API key"
- Double-check you copied the full key from https://console.groq.com/keys
- Make sure there are no spaces before/after the key in `.env`

### Rate limit errors
- Your limits: 30 req/min for LLM, 20 req/min for Whisper
- During testing, this is plenty
- If you hit limits, wait 60 seconds

## 💡 Tips

1. **Keep the venv activated** while working (saves typing)
2. **Commit often** - after each working task
3. **Test everything** - don't trust code without running it
4. **Read the rules** - `.kiro/steering/AGENTS.md` guides the agent

## ✅ Checklist

- [ ] Added Groq API key to `.env`
- [ ] Ran `test_groq_setup.py` successfully
- [ ] Decided: spec first or code first?
- [ ] Ready to build!

**Once your API key is working, you're ready to start building WorkRight! 🚀**
