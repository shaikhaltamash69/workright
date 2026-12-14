# WorkRight Development Progress Tracker

**Status**: Active development

## Completed

- Project structure and environment setup.
- Legal knowledge base with cited rules from the available official documents.
- Deterministic gratuity, wage delay, and contract checks with synthetic tests.
- Local PDF text reading, image/PDF OCR adapter, PII redaction, upload cleanup, and redacted-only smoke script.
- Coordinate-aware MOHRE form detection, independently aligned bilingual rows, party-block masking, NFKC text normalization, and conservative LLM safety gate with synthetic tests.
- Article 4 extraction keeps only text attached to numbered items 1-4, filters printed boilerplate, and shows an empty-state message. Vertically overlapping English lines are reconstructed separately.
- FastAPI pipeline and browser demo: local upload/redaction, redacted-only TTL sessions, safe extraction and confirmation, deterministic contract/gratuity/wage-delay endpoints, and a synthetic sample path.
- English worker message catalog for all contract finding and passed-check IDs, with labels and restricted next steps; findings are ordered issue, warning, then info.
- PDF information pack endpoint and browser download flow. The PDF uses a bundled Noto Sans Arabic font with its SIL Open Font License, shapes Arabic text, prints sourced citations and deadlines, labels worker answers as unverified, and streams optional identity fields without saving them.
- Hindi and Urdu worker-message drafts for all finding IDs, labels and next steps. Every draft is marked `reviewed: false`; the UI and translated PDF display a machine-translation notice. Citations remain English. The PDF bundles Noto Sans Arabic and Noto Sans Devanagari with their licenses.
- Results language selection updates finding text and disclaimer. Browser speech playback selects only locally installed voices (en-IN, hi-IN, ur-PK); an unavailable-voice note is shown. Six static Hindi/Urdu demo MP3s are available for the synthetic sample, generated only by the explicit build-time gTTS script.
- YAML validation for duplicate keys and cited source articles.
- Synthetic test suite covers the Node-tested browser payload builder, API confirmation with browser-style string values, content-free 422 responses, worker-message coverage, PDF sections and identity privacy, sample findings, cleanup, expiry, calculator wrappers, safe-intake gating, prompt-injection delimiting, and Article 4 filtering. See the latest local test run for the current count.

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

- [x] Pipeline orchestration and FastAPI JSON/multipart endpoints.
- [x] In-memory redacted sessions with TTL cleanup and a bundled synthetic contract.
- [ ] Agent loop with tool calling.
- [x] Worker-facing finding messages and streamed complaint information pack PDF (the app does not file complaints).
- [ ] Terminal-based flow testing.

## Phase 4: User Interface

- [x] Mobile-friendly browser UI for upload, redacted preview, confirmation, findings, gratuity, and wage delay.
- [x] Camera-capable image upload input.
- [x] English/Hindi/Urdu results messages, labels, next steps, passed-check labels, and disclaimer switch. Hindi/Urdu worker-message translations are machine drafts and are not native-speaker reviewed.

## Phase 5: Voice Interface

- [ ] Speech-to-text.
- [x] Finding text-to-speech using locally installed browser voices; static offline audio for the synthetic Hindi/Urdu sample.
- [ ] Native-speaker review of translations and audio text.
- [ ] Speech-to-text and full voice interaction.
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
- The Groq client uses strict JSON Schema with the configured supported model. Unit tests use a fake client, and one live extraction of the redacted part-time specimen was completed after the transport schema fix. The browser confirmation UI now requires explicit answers, accepts blank and numeric string fields safely, and reports validation errors without echoing submitted values.
- After splitting transport into nullable amount/provided-by-employer fields, a live Groq request returned probation 6, annual leave 30, weekly rest 2, notice 30, term 24 months, total/basic/housing 3500/1650/825, and employer-provided transport. Other allowances and working hours were null. The MOHRE Emirate-as-address flag is an interpretation for presence only; the form has no separate employer-address field.
- The API/browser demo uses in-memory sessions; they expire after 30 minutes and are lost when the process restarts. Groq extraction requires `GROQ_API_KEY`. The camera capture and responsive layout still need testing on an actual phone.
- Optional identity fields for the information pack are request-only and are not added to the session or sent to an AI model. The PDF text layout has automated extraction tests; review the generated PDF in a browser or reader before external use.
- Hindi/Urdu message text is machine-generated and must be read and corrected by a native speaker before being presented as reviewed. The build-time audio generator sends only fixed synthetic sample sentences to Google's gTTS service; it is never called by a request handler.

## Sources

The legal checks use the three source documents listed in `AGENTS.md` and their extracted text under `knowledge/sources/text/`.
