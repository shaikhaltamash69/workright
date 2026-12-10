"""Run local intake against a temporary copy and show only redacted output."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.intake.uploads import process_upload


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test local OCR and redaction on a copy of a document.")
    parser.add_argument("path", type=Path, help="Input document (the script processes a temporary copy)")
    args = parser.parse_args()
    if not args.path.is_file():
        parser.error("input path must be an existing file")

    try:
        with tempfile.TemporaryDirectory(prefix="workright-intake-") as directory:
            copied_path = Path(directory) / ("upload" + args.path.suffix.lower())
            shutil.copy2(args.path, copied_path)
            result = process_upload(copied_path)
        print(f"Layout: {result.layout}")
        print(f"Safe for LLM: {result.safe_for_llm}")
        print(f"Derived flags: {result.derived_flags}")
        print(f"Redaction counts: {result.redaction_counts}")
        print(f"Source: {result.source}")
        print(f"Mean OCR confidence: {result.mean_confidence}")
        if result.warnings:
            print(f"Warnings: {result.warnings}")
        print("Redacted text preview (first 500 characters):")
        print(result.redacted_text[:500])
        return 0
    except Exception as exc:
        # Do not print exception messages: parsers may include content excerpts.
        print(f"Document processing failed ({type(exc).__name__}).")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
