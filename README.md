# WorkRight

AI-powered assistant helping UAE migrant workers understand employment contracts and claim their legal dues.

## Purpose

WorkRight helps workers in the UAE:
- Understand employment contracts in their language
- Calculate end-of-service gratuity accurately
- Check for wage delays and WPS violations
- Generate complaint documentation for MOHRE

## Important Disclaimer

**WorkRight provides information, not legal advice.** All outputs are for educational purposes. For official guidance, contact:
- MOHRE Helpline: 80060
- Ministry website: mohre.gov.ae

## Project Status

**Stage:** Initial development for Dubai Chamber AI Hackathon
**Timeline:** December 2026 - January 2027

## Architecture

```
Contract/Payslip Upload → OCR → Privacy Redaction → 
LLM Field Extraction → Rules Engine → Report Generation → 
Voice Output (multilingual)
```

## Key Design Principles

1. **Deterministic rules engine** - All legal calculations in tested Python code
2. **Privacy first** - Local OCR, automatic redaction, no data retention
3. **Citation required** - Every legal claim cites a specific article/source
4. **Prompt-injection safe** - Contract text treated as data only
5. **Information, not advice** - Clear disclaimers on all outputs

## Scope (MVP)

Four core functions:
- Contract consistency check
- Final settlement (gratuity) calculation
- Wage delay detection
- Complaint pack generation

Out of scope (router to appropriate authority):
- Domestic workers (special regulations)
- Free zone employment
- Visa/immigration issues

## Tech Stack

- **Backend:** Python 3.11, FastAPI, Pydantic
- **OCR:** PaddleOCR or Tesseract (local processing)
- **LLM:** API-based (swappable provider)
- **Voice:** Whisper (STT), cloud TTS
- **Frontend:** Plain HTML/CSS/JS (mobile-friendly)
- **Testing:** pytest with comprehensive rules coverage

## Development Setup

```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies (once requirements.txt exists)
pip install -r requirements.txt

# Run tests
pytest

# Start development server
python -m app.main
```

## Repository Structure

```
workright/
├── .kiro/
│   └── steering/AGENTS.md    # Agent development rules
├── knowledge/                 # UAE Labour Law sources + rules.yaml
├── app/
│   ├── rules/                # Deterministic legal calculations
│   ├── intake/               # OCR, redaction, extraction
│   ├── agent/                # LLM tools and prompts
│   ├── voice/                # Speech-to-text and text-to-speech
│   ├── complaint/            # Complaint pack generation
│   └── main.py               # FastAPI application
├── tests/                    # Unit and integration tests
├── eval/                     # Test contracts + expected outputs
└── web/                      # Frontend UI
```

## Legal Knowledge Base

All legal rules are based on:
- UAE Federal Decree-Law No. 33 of 2021 (Labour Law)
- Executive Regulations
- MOHRE official guidance
- WPS regulations

**Status:** Knowledge base collection in progress. All calculations will include source citations.

## Development Roadmap

See `.kiro/steering/AGENTS.md` for detailed build order and task breakdown.

## Contributing

This is a competition submission project. Development follows strict originality requirements - no code copying from existing repositories.

## License

TBD - Competition submission
