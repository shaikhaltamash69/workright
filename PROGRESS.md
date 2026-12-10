# WorkRight Development Progress Tracker

**Status**: Active development

## Completed

- Project structure and environment setup.
- Legal knowledge base with cited rules from the available official documents.
- Deterministic gratuity, wage delay, and contract checks with synthetic tests.
- Local PDF text reading, image/PDF OCR adapter, PII redaction, upload cleanup, and redacted-only smoke script.
- Coordinate-aware MOHRE form detection, party-block masking, English-column extraction, and conservative LLM safety gate with synthetic PDF tests.
- YAML validation for duplicate keys and cited source articles.
- Synthetic test suite: 142 passed, including layout-aware intake regressions and the installed PaddleOCR adapter check.

## Phase 2: Document Processing

- [x] Local OCR pipeline adapter and PDF text layer reading.
- [x] PII redaction for supported identifiers, contact details, dates, and labeled names.
- [x] Coordinate-aware MOHRE party-block masking; generic and unanchored forms remain unsafe for LLM handoff.
- [x] Upload cleanup after success or error; redacted-only smoke script.
- [ ] Field extraction with Pydantic schemas.
- [ ] Integration flow: image to OCR to redaction to extraction.

## Phase 3: Agent and Integration

- [ ] Agent loop with tool calling.
- [ ] Complaint pack generator.
- [ ] Terminal-based flow testing.

## Phase 4: User Interface

- [ ] Mobile-friendly web UI.
- [ ] Camera upload from phone.
- [ ] Multi-language support.

## Phase 5: Voice Interface

- [ ] Speech-to-text.
- [ ] Text-to-speech.
- [ ] Voice interaction flow.

## Phase 6: Evaluation and Demo

- [ ] Synthetic/anonymized evaluation set.
- [ ] Accuracy metrics and limitations documented.
- [ ] Demo video and pitch deck.

## Current verification limits

- `contracts.notice_period.max_days` is sourced as 90 days from Article 43; the checker reports periods above this limit.
- Deduction caps expressed as a time-based amount cannot be checked from percentage-only input.
- The available extracted sources do not state a job-offer comparison rule. Offer-to-contract differences are uncited interpretation warnings.
- Free zone rules are not covered by the available sources and are routed without a legal conclusion.
- PaddlePaddle GPU inference was exercised with English and Arabic models on a generated synthetic image; no worker document was used for this check.
- Both local MOHRE specimens are detected as forms and pass the current redaction safety gate; audit output did not expose long-number, phone, or email patterns. The extracted specimen text did not preserve the expected probation-duration phrase or two-year term as searchable English text, so verify these fields visually before relying on extraction.

## Sources

The legal checks use the three source documents listed in `AGENTS.md` and their extracted text under `knowledge/sources/text/`.
