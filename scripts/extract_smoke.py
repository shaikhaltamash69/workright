"""Run a redacted contract through local intake and a safe extraction preview."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.extraction import (
    ContractDocumentExtraction,
    ExtractionError,
    build_confirmation_preview,
    extract_contract_fields,
)
from app.intake.uploads import process_upload


class StubGroqClient:
    """Offline client returning nulls for every model-owned field."""

    def __init__(self):
        content = json.dumps({name: None for name in ContractDocumentExtraction.model_fields})
        message = type("Message", (), {"content": content, "refusal": None})()
        choice = type("Choice", (), {"message": message})()
        self._response = type("Response", (), {"choices": [choice]})()
        self.chat = self
        self.completions = self

    def create(self, **_request):
        return self._response


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Smoke-test safe contract field extraction.")
    parser.add_argument("path", type=Path, help="Input PDF; processed on a temporary copy")
    parser.add_argument("--live", action="store_true", help="Explicitly send redacted text to Groq")
    parser.add_argument("--debug", action="store_true", help="On validation failure, show safe field/type diagnostics only")
    args = parser.parse_args()
    if not args.path.is_file():
        parser.error("input path must be an existing file")
    if args.live:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        if not os.getenv("GROQ_API_KEY"):
            parser.error("--live requires GROQ_API_KEY")

    try:
        with tempfile.TemporaryDirectory(prefix="workright-extract-") as directory:
            copied = Path(directory) / ("upload" + args.path.suffix.lower())
            shutil.copy2(args.path, copied)
            intake = process_upload(copied)
        if intake.safe_for_llm is not True:
            parser.error("Document intake is not safe_for_llm; extraction stopped")
        client = None if args.live else StubGroqClient()
        document = extract_contract_fields(intake, client=client)
        preview = build_confirmation_preview(document)
        print(f"Layout: {intake.layout}")
        print(f"Safe for LLM: {intake.safe_for_llm}")
        print("Extracted field values:")
        print(json.dumps(document.model_dump(mode="json"), ensure_ascii=False, indent=2))
        print("Worker confirmation preview:")
        print(json.dumps(preview.model_dump(mode="json"), ensure_ascii=False, indent=2))
        return 0
    except SystemExit:
        raise
    except ExtractionError as exc:
        # ExtractionError contains only a sanitized provider category/status.
        print(f"Extraction smoke failed: {exc}")
        if args.debug:
            for detail in exc.validation_details:
                print(f"Validation field: {detail['field']}; expected: {detail['expected_type']}; received type: {detail['received_type']}")
        return 1
    except Exception as exc:
        # Do not show exception messages, prompts, provider payloads, or document excerpts.
        print(f"Extraction smoke failed ({type(exc).__name__}).")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
