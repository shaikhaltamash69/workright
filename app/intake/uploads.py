"""Upload intake orchestration; retain only redacted text in the returned result."""
import os
from pathlib import Path
from typing import Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field

from app.intake.ocr import OcrEngine, extract_document
from app.intake.redact import needs_review, normalise_digits, redact


class IntakeResult(BaseModel):
    redacted_text: str
    redaction_counts: Dict[str, int] = Field(default_factory=dict)
    source: Literal["text_layer", "ocr", "mixed"]
    mean_confidence: Optional[float] = None
    warnings: List[str] = Field(default_factory=list)


def _auto_delete_enabled() -> bool:
    value = os.environ.get("AUTO_DELETE_UPLOADS", "true").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _best_effort_delete(path: Union[str, Path]) -> None:
    """Attempt to overwrite and unlink an upload without hiding intake errors."""
    upload = Path(path)
    if upload.is_symlink():
        try:
            upload.unlink(missing_ok=True)
        except OSError:
            pass
        return
    try:
        if upload.is_file():
            size = upload.stat().st_size
            with upload.open("r+b") as stream:
                block = bytes(min(1024 * 1024, max(size, 1)))
                remaining = size
                while remaining:
                    count = min(remaining, len(block))
                    stream.write(block[:count])
                    remaining -= count
                stream.flush()
                os.fsync(stream.fileno())
    except OSError:
        pass
    try:
        upload.unlink(missing_ok=True)
    except OSError:
        pass


def process_upload(path: Union[str, Path], *, engine: Optional[OcrEngine] = None) -> IntakeResult:
    """Extract, normalize, redact, and (by default) delete an uploaded document."""
    delete_after = _auto_delete_enabled()
    try:
        extracted = extract_document(path, engine=engine)
        source_text = normalise_digits("\n\n".join(extracted.pages))
        redaction = redact(source_text)
        warnings = list(extracted.warnings)
        warnings.extend(needs_review(redaction.text))
        return IntakeResult(
            redacted_text=redaction.text,
            redaction_counts=redaction.counts,
            source=extracted.source,
            mean_confidence=extracted.mean_confidence,
            warnings=warnings,
        )
    finally:
        if delete_after:
            _best_effort_delete(path)
