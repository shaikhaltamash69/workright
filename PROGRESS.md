# WorkRight Development Progress Tracker

**Status**: Active development

## Completed

- Project structure and environment setup.
- Legal knowledge base with cited rules from the available official documents.
- Deterministic gratuity, wage delay, and contract checks with synthetic tests.
- Local PDF text reading, image/PDF OCR adapter, PII redaction, upload cleanup, and redacted-only smoke script.
- Coordinate-aware MOHRE form detection, independently aligned bilingual rows, party-block masking, NFKC text normalization, and conservative LLM safety gate with synthetic tests.
- YAML validation for duplicate keys and cited source articles.
- Synthetic test suite: 167 passed, including Groq strict-schema request construction, safe-intake gating, prompt-injection delimiting, worker-answer handling, and confirmation-gated rules checks.

## Phase 2: Document Processing

- [x] Local OCR pipeline adapter and PDF text layer reading.
- [x] PII redaction for supported identifiers, contact details, dates, and labeled names.
- [x] Coordinate-aware MOHRE party-block masking; both columns retained on aligned rows, with generic and unanchored forms unsafe for LLM handoff.
- [x] NFKC normalization before redaction and guarded full-redacted-output smoke option under `eval/real/`.
- [x] Upload cleanup after success or error; redacted-only smoke script.
- [x] Strict nullable Pydantic contract extraction schema; Groq is called only for safe redacted intake results.
- [x] Confirmation preview for key numbers; deterministic contract checks require confirmed documents.
- [x] Integration flow: image/PDF to local OCR to redaction to safe extraction and confirmation-gated rules.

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
- Both local specimens were processed to full redacted outputs under ignored `eval/real/`. The part-time contract exposes probation, leave, weekly rest, salary, notice, and term values on paired bilingual rows. The full-time offer also shows the two-year term in its Arabic clause 1 row, alongside probation, leave, weekly rest, salary, and notice. Known identifier patterns, long digit sequences, and name-like lines did not remain in the reviewed output. Free-text or OCR-misread names remain a limitation and need human review.
- The Groq client uses strict JSON Schema with the configured supported model. Unit tests use a fake client. One requested live extraction attempt against the redacted part-time specimen failed at network connection (`APIConnectionError`), before receiving a model response; live field accuracy remains unverified. A worker confirmation UI has not been built.

## Sources

The legal checks use the three source documents listed in `AGENTS.md` and their extracted text under `knowledge/sources/text/`.
