"""Upload intake orchestration; retain only redacted text in the returned result."""
import os
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field

from app.intake.ocr import OcrEngine, extract_document
from app.intake.redact import needs_review, normalise_text, redact
from app.intake.layout import (
    detect_template, derive_flags, extract_additional_terms_text, mask_party_block,
    read_words, rebuild_bilingual_lines,
)


class IntakeResult(BaseModel):
    redacted_text: str
    redaction_counts: Dict[str, int] = Field(default_factory=dict)
    source: Literal["text_layer", "ocr", "mixed"]
    mean_confidence: Optional[float] = None
    warnings: List[str] = Field(default_factory=list)
    layout: Literal["mohre_form", "generic"] = "generic"
    safe_for_llm: bool = False
    derived_flags: Dict[str, Any] = Field(default_factory=dict)
    additional_terms_text: Optional[str] = None
    identity_block_removed: bool = False
    words_removed_count: int = 0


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
        words = read_words(path, ocr_lines=extracted.ocr_lines, page_sizes=extracted.page_sizes, engine=engine)
        template = detect_template(words)
        flags = derive_flags(words) if template else {}
        warnings = list(extracted.warnings)
        layout_safe = False
        additional_terms_text = None
        identity_block_removed = False
        words_removed_count = 0
        if template == "mohre_form":
            masked = mask_party_block(words)
            source_text = "\n".join(rebuild_bilingual_lines(masked.words))
            additional_terms_text = extract_additional_terms_text(masked.words)
            layout_safe = masked.safe_for_llm
            identity_block_removed = masked.identity_block_removed
            words_removed_count = masked.words_removed_count
            warnings.extend(masked.warnings)
        else:
            source_text = "\n\n".join(extracted.pages)
            warnings.append("Generic document layout: confirm the redacted preview before sharing with an LLM.")
        source_text = normalise_text(source_text)
        layout_name = "mohre_form" if template else "generic"
        redaction = redact(source_text, layout=layout_name)
        if additional_terms_text:
            additional_terms_text = redact(normalise_text(additional_terms_text), layout=layout_name).text
        warnings.extend(needs_review(redaction.text))
        if template == "mohre_form" and needs_review(redaction.text):
            layout_safe = False
        return IntakeResult(
            redacted_text=redaction.text,
            redaction_counts=redaction.counts,
            source=extracted.source,
            mean_confidence=extracted.mean_confidence,
            warnings=warnings,
            layout="mohre_form" if template else "generic",
            safe_for_llm=layout_safe,
            derived_flags=flags,
            additional_terms_text=additional_terms_text,
            identity_block_removed=identity_block_removed,
            words_removed_count=words_removed_count,
        )
    finally:
        if delete_after:
            _best_effort_delete(path)
