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

## Run

With the virtual environment active and dependencies installed, start the local web demo:

```powershell
uvicorn app.main:app --reload
```

Set `GROQ_API_KEY` in your local environment before using contract field extraction. Do not add API keys or real contracts to Git.

## Demo audio

The Hindi and Urdu sample MP3 files in `web/audio/` are generated at build time with `python scripts/generate_demo_audio.py`. Running this script contacts Google's gTTS service and sends only the fixed, synthetic sample sentences in the script. It does not send worker, contract, or user supplied text. gTTS is not called while the application handles requests.

Hindi and Urdu worker-message drafts are marked `reviewed: false` until a native speaker reviews them. The results screen and translated PDF display a machine-translation notice. Do not mark a translation reviewed unless a native speaker has checked it.

## Local setup: OCR on Windows

PDF text and OCR image processing run locally. Install the PDF readers and NumPy from `requirements.txt`; Paddle packages are installed separately because the correct PaddlePaddle build depends on the local NVIDIA driver.

This machine reports Python 3.12 and CUDA 13.2 in `nvidia-smi`. The current PaddlePaddle Windows installation guide lists GPU wheels through CUDA 12.9 and supports Python 3.12; it does not list a CUDA 13.2 wheel. Use the CUDA 12.9 wheel index with the installed NVIDIA driver, then install PaddleOCR:

```powershell
python -m pip install paddlepaddle-gpu==3.2.2 -i https://www.paddlepaddle.org.cn/packages/stable/cu129/
python -m pip install paddleocr
```

Verify GPU availability with:

```powershell
python -c "import paddle; print(paddle.__version__, paddle.is_compiled_with_cuda(), paddle.device.cuda.device_count())"
```

PaddleOCR's model weights may need to be downloaded once during local setup. OCR inference itself uses local models; document text and images are not sent to an OCR service.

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
