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
    parser.add_argument("--out", type=Path, help="Write full redacted text under eval/real/ only")
    args = parser.parse_args()
    if not args.path.is_file():
        parser.error("input path must be an existing file")

    output_path = None
    if args.out is not None:
        repo_root = Path(__file__).resolve().parents[1]
        allowed_root = (repo_root / "eval" / "real").resolve()
        output_path = args.out if args.out.is_absolute() else repo_root / args.out
        output_path = output_path.resolve()
        try:
            output_path.relative_to(allowed_root)
        except ValueError:
            parser.error("--out must be inside eval/real/")
        if output_path == allowed_root:
            parser.error("--out must name a file inside eval/real/")
        if output_path == args.path.resolve():
            parser.error("--out cannot overwrite the input document")

    try:
        with tempfile.TemporaryDirectory(prefix="workright-intake-") as directory:
            copied_path = Path(directory) / ("upload" + args.path.suffix.lower())
            shutil.copy2(args.path, copied_path)
            result = process_upload(copied_path)
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(result.redacted_text, encoding="utf-8")
            print(f"Redacted text written to: {output_path}")
        print(f"Layout: {result.layout}")
        print(f"Safe for LLM: {result.safe_for_llm}")
        print(f"Derived flags: {result.derived_flags}")
        print(f"Warnings: {result.warnings}")
        if output_path is None:
            print(f"Redaction counts: {result.redaction_counts}")
            print(f"Source: {result.source}")
            print(f"Mean OCR confidence: {result.mean_confidence}")
            print("Redacted text preview (first 500 characters):")
            print(result.redacted_text[:500])
        return 0
    except Exception as exc:
        # Do not print exception messages: parsers may include content excerpts.
        print(f"Document processing failed ({type(exc).__name__}).")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
