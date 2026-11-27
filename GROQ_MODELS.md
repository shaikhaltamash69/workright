# Groq Models Available on Your Account

## ✅ Current Configuration

Based on your Groq account limits, WorkRight is configured to use:

### For LLM (Contract Analysis, Field Extraction, Translation)
- **Model**: `openai/gpt-oss-120b`
- **Parameters**: 120 billion (large, capable model)
- **Your Limits**: 30 requests/min, 1K requests/day, 8K tokens/min, 200K tokens/day
- **Use Cases**: 
  - Extract fields from contracts (names, dates, salaries)
  - Explain legal terms in simple language
  - Translate Arabic/English to Hindi/Urdu
  - Generate structured JSON from unstructured text

### For Speech-to-Text (Voice Input)
- **Model**: `whisper-large-v3-turbo`
- **Your Limits**: 20 requests/min, 2K requests/day, 7.2K audio seconds/hour
- **Use Cases**:
  - Worker speaks in Hindi, Urdu, Arabic, or English
  - Converts to text for processing
  - Fast turbo version for real-time use

### For Text-to-Speech (Voice Output)
- **Provider**: Google TTS (gTTS) - FREE
- **Languages**: Hindi (hi), Urdu (ur), Arabic (ar), English (en), and 100+ more
- **Use Cases**:
  - Read calculation results back to worker
  - Speak legal explanations in worker's language
  - No API key needed, unlimited use

## 📊 Why These Models Work Well

### openai/gpt-oss-120b
- **Size**: 120B parameters = very capable for understanding complex contracts
- **Context**: Handles long documents (employment contracts are typically 1-3 pages)
- **Structured output**: Good at generating JSON, following schemas
- **Speed**: Via Groq's inference engine (fast responses)

### Your Limits Analysis
```
30 requests/min = 1 request every 2 seconds
1K requests/day = enough for 100-200 test users per day
8K tokens/min = ~10 contract analyses per minute
```

**Conclusion**: Perfect for MVP development and demo. Each contract check uses ~1-2 requests.

## 🔄 Alternative Models (If Needed)

If you hit rate limits or need different capabilities:

### Available on Your Account:
1. **openai/gpt-oss-20b** (20B params)
   - Smaller, faster, same limits
   - Good for simpler tasks (field extraction)

2. **qwen/qwen3.8-27b** (27B params)
   - Chinese-origin model, multilingual
   - Same limits as gpt-oss-120b

3. **allam-2-7b** (7B params)
   - Arabic-focused model
   - Could be useful for Arabic contract understanding
   - Higher limits: 6K tokens/min

### Models NOT Available (Don't Use These)
- ❌ llama-3.3-70b-versatile (not in your account)
- ❌ llama-3.1-70b-versatile (not in your account)
- ❌ mixtral-8x7b-32768 (not in your account)

## 🧪 Testing Different Models

If you want to compare models, run:
```python
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

test_models = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b", 
    "qwen/qwen3.8-27b",
    "allam-2-7b"
]

test_prompt = """
Extract the following fields from this contract snippet:
"Employee: Ahmed Khan, Salary: AED 5000, Start Date: 1 Jan 2020"

Return JSON with: name, salary, start_date
"""

for model in test_models:
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": test_prompt}],
        max_tokens=100
    )
    print(f"\n{model}:")
    print(response.choices[0].message.content)
```

## 💡 Recommendations

**For WorkRight, stick with `openai/gpt-oss-120b`:**
- ✅ Largest model available to you
- ✅ Best at structured extraction
- ✅ Good multilingual support
- ✅ Your limits (30 req/min, 8K tokens/min) are sufficient

**When to use alternatives:**
- Use `allam-2-7b` if contract is in Arabic and gpt-oss-120b struggles
- Use `qwen3.8-27b` if you need better Asian language support
- Use `openai/gpt-oss-20b` for simpler tasks to conserve tokens

## 🔧 Changing Models

To switch models, edit `.env`:
```
LLM_MODEL=openai/gpt-oss-20b  # or any model from your account
```

Then restart your app. No code changes needed if you use `os.getenv("LLM_MODEL")`.

## 📈 Rate Limit Strategy

Your limits are generous for MVP. If you approach them:

1. **Cache results** - Don't re-analyze the same contract twice
2. **Batch operations** - Process multiple fields in one request
3. **Use smaller models** for simple tasks (20b for field extraction, 120b for complex reasoning)
4. **Local first** - Do OCR and redaction locally, only send text to LLM

## ✅ Current Status

- API Key: ✅ Working
- LLM Model: ✅ openai/gpt-oss-120b configured
- Whisper STT: ✅ whisper-large-v3-turbo available
- TTS: ✅ gTTS (free, unlimited)

**You're ready to build! 🚀**
