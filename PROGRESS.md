# WorkRight Development Progress Tracker

**Status**: Active development

## Completed

- Project structure and environment setup.
- Legal knowledge base with cited rules from the available official documents.
- Deterministic gratuity, wage delay, and contract checks with synthetic tests.
- YAML validation for duplicate keys and cited source articles.
- Synthetic test suite: 95 tests pass.

## Phase 2: Document Processing

- [ ] OCR pipeline (PaddleOCR or Tesseract).
- [ ] Local PII redaction for passports, Emirates ID, labour cards, and phone numbers.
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

## Sources

The legal checks use the three source documents listed in `AGENTS.md` and their extracted text under `knowledge/sources/text/`.
