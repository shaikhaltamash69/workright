"""FastAPI entry point for the WorkRight prototype."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import tempfile
import time
from typing import Any, Literal, Optional, Set
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agent.confirmation import (
    ANSWER_FIELD_NAMES,
    normalize_confirmation_payload,
    safe_validation_problems,
)
from app.agent.extraction import (
    ConfirmationRequiredError,
    ConfirmationValues,
    ContractExtractionPreview,
    ExtractionError,
    UnsafeDocumentError,
    WorkerAnswers,
)
from app.intake.uploads import IntakeResult
from app.pipeline import confirm_and_check, extract_document_fields, intake_document
from app.worker_messages import attach_findings, label_for
from app.complaint.pack import build_pack
from app.rules.exceptions import InvalidInputError, RuleNotVerifiedError
from app.rules.gratuity import calculate_gratuity
from app.rules.wage_delay import check_wage_delay


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_MULTIPART_OVERHEAD_BYTES = 64 * 1024
SESSION_TTL_SECONDS = 30 * 60
COMPLAINT_PACK_RATE_LIMIT = 5
COMPLAINT_PACK_RATE_WINDOW_SECONDS = 60
SAMPLE_PATH = Path(__file__).resolve().parents[1] / "eval" / "synthetic" / "sample_mohre_redacted.txt"
WEB_PATH = Path(__file__).resolve().parents[1] / "web"
ALLOWED_TYPES = {
    ".pdf": {"application/pdf"},
    ".png": {"image/png"},
    ".jpg": {"image/jpeg", "image/jpg"},
    ".jpeg": {"image/jpeg", "image/jpg"},
}
DISCLAIMER = "Information, not legal advice. Contact MOHRE: mohre.gov.ae"


@dataclass
class SessionRecord:
    """Only redacted intake text and derived/extracted values live in a session."""
    intake: IntakeResult
    created_at: float
    preview: Optional[ContractExtractionPreview] = None
    confirmed_document: Optional[dict[str, Any]] = None
    findings: Optional[list[dict[str, Any]]] = None
    worker_answers: Optional[dict[str, Any]] = None


class ExtractRequest(BaseModel):
    session_id: Optional[str] = None
    confirm_redacted_preview: bool = False
    sample: bool = False


class ConfirmRequest(BaseModel):
    session_id: str
    values: dict[str, Any]
    answers: dict[str, Any]
    lang: Literal["en", "hi", "ur"] = "en"


class GratuityRequest(BaseModel):
    start_date: date
    end_date: date
    basic_salary: float = Field(gt=0)
    termination_reason: str
    total_monthly_wage: Optional[float] = Field(default=None, gt=0)
    unpaid_absence_days: int = Field(default=0, ge=0)


class WageDelayRequest(BaseModel):
    wage_month_end: date
    as_of_date: date
    paid_date: Optional[date] = None
    amount_due: float = Field(gt=0)
    amount_received: float = Field(ge=0)
    lawful_deductions: float = Field(default=0, ge=0)
    employer_workers: int = Field(ge=0)
    sector: Optional[str] = None
    unpaid_workers_same_owner: Optional[int] = Field(default=None, ge=0)
    repeat_violation_within_6_months: bool = False
    repeat_violation_within_2_months: bool = False
    worker_status: Set[str] = Field(default_factory=set)


class ComplaintIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Optional[str] = Field(default=None, max_length=160)
    labour_card_number: Optional[str] = Field(default=None, max_length=100)
    establishment_name: Optional[str] = Field(default=None, max_length=200)
    last_working_day: Optional[str] = Field(default=None, max_length=40)


class ComplaintPackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: Optional[str] = None
    gratuity: Optional[dict[str, Any]] = None
    wage_delay: Optional[dict[str, Any]] = None
    identity: Optional[ComplaintIdentity] = None
    lang: Literal["en", "hi", "ur"] = "en"


def _sample_intake() -> IntakeResult:
    try:
        text = SAMPLE_PATH.read_text(encoding="utf-8")
    except OSError:
        raise HTTPException(status_code=503, detail="The synthetic sample is unavailable.") from None
    return IntakeResult(
        redacted_text=text,
        source="text_layer",
        layout="mohre_form",
        safe_for_llm=True,
        derived_flags={"doc_type": "contract", "work_pattern": "full-time"},
        warnings=[],
            identity_block_removed=False,
            words_removed_count=0,
    )


def _purge_expired(sessions: dict[str, SessionRecord], now: Optional[float] = None) -> None:
    current = time.monotonic() if now is None else now
    expired = [key for key, value in sessions.items() if current - value.created_at > SESSION_TTL_SECONDS]
    for key in expired:
        sessions.pop(key, None)


def create_app(*, llm_client: Any = None) -> FastAPI:
    app = FastAPI(title="WorkRight", docs_url=None, redoc_url=None)
    app.state.sessions = {}
    app.state.pack_requests = {}
    app.state.llm_client = llm_client

    @app.exception_handler(RequestValidationError)
    async def safe_request_validation(request, exc):
        if request.url.path in {"/api/confirm", "/api/complaint-pack"}:
            return JSONResponse(status_code=422, content=safe_validation_problems(exc.errors()))
        return await request_validation_exception_handler(request, exc)

    @app.middleware("http")
    async def reject_oversize_intake(request, call_next):
        if request.url.path == "/api/intake":
            length = request.headers.get("content-length")
            try:
                too_large = length is not None and int(length) > MAX_UPLOAD_BYTES + MAX_MULTIPART_OVERHEAD_BYTES
            except ValueError:
                too_large = True
            if too_large:
                limit_mb = MAX_UPLOAD_BYTES / (1024 * 1024)
                return JSONResponse(status_code=413, content={"detail": f"Upload exceeds the {limit_mb:g} MB size limit."})
        return await call_next(request)

    def session_for(session_id: str) -> SessionRecord:
        _purge_expired(app.state.sessions)
        record = app.state.sessions.get(session_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Session not found or expired. Upload the document again.")
        return record

    @app.get("/api/health")
    def health():
        _purge_expired(app.state.sessions)
        return {"status": "ok"}

    @app.get("/api/sample")
    def sample():
        intake = _sample_intake()
        return {
            "sample": True,
            "layout": intake.layout,
            "safe_for_llm": intake.safe_for_llm,
            "redacted_preview": intake.redacted_text,
            "redaction_counts": intake.redaction_counts,
            "identity_block_removed": intake.identity_block_removed,
            "words_removed_count": intake.words_removed_count,
            "warnings": intake.warnings,
        }

    @app.post("/api/intake")
    async def intake(file: UploadFile = File(...)):
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in ALLOWED_TYPES or file.content_type not in ALLOWED_TYPES[suffix]:
            await file.close()
            raise HTTPException(status_code=415, detail="Upload a PDF, PNG, or JPEG with a matching file type.")
        temporary_path = None
        try:
            data = await file.read(MAX_UPLOAD_BYTES + 1)
            if len(data) > MAX_UPLOAD_BYTES:
                limit_mb = MAX_UPLOAD_BYTES / (1024 * 1024)
                raise HTTPException(status_code=413, detail=f"Upload exceeds the {limit_mb:g} MB size limit.")
            with tempfile.NamedTemporaryFile(prefix="workright-api-", suffix=suffix, delete=False) as stream:
                temporary_path = Path(stream.name)
                stream.write(data)
            try:
                result = intake_document(temporary_path)
            except Exception:
                raise HTTPException(status_code=422, detail="Could not process this PDF or image. Check that it is readable and try again.") from None
            _purge_expired(app.state.sessions)
            session_id = uuid4().hex
            app.state.sessions[session_id] = SessionRecord(intake=result, created_at=time.monotonic())
            return {
                "session_id": session_id,
                "layout": result.layout,
                "safe_for_llm": result.safe_for_llm,
                "warnings": result.warnings,
                "redaction_counts": result.redaction_counts,
                "identity_block_removed": result.identity_block_removed,
                "words_removed_count": result.words_removed_count,
                "redacted_preview": result.redacted_text,
            }
        finally:
            await file.close()
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    @app.post("/api/extract")
    def extract(request: ExtractRequest):
        _purge_expired(app.state.sessions)
        if request.sample:
            session_id = uuid4().hex
            record = SessionRecord(intake=_sample_intake(), created_at=time.monotonic())
            app.state.sessions[session_id] = record
        else:
            if not request.session_id:
                raise HTTPException(status_code=422, detail="Provide a session_id or set sample=true.")
            session_id = request.session_id
            record = session_for(session_id)
        if not record.intake.safe_for_llm and not request.confirm_redacted_preview:
            raise HTTPException(status_code=409, detail="Review the redacted preview and confirm it before extraction.")
        intake_for_extraction = record.intake
        if request.confirm_redacted_preview and not intake_for_extraction.safe_for_llm:
            intake_for_extraction = intake_for_extraction.model_copy(update={"safe_for_llm": True})
        try:
            _, preview = extract_document_fields(intake_for_extraction, client=app.state.llm_client)
        except (ExtractionError, UnsafeDocumentError):
            raise HTTPException(status_code=502, detail="Field extraction could not be completed. Check the LLM configuration and try again.") from None
        except Exception:
            raise HTTPException(status_code=422, detail="The extracted fields could not be prepared for confirmation.") from None
        record.preview = preview
        return {
            "session_id": session_id,
            "fields_to_confirm": [item.model_dump(mode="json") for item in preview.fields_to_confirm],
            "worker_questions": [item.model_dump(mode="json") for item in preview.worker_questions],
            "additional_terms_text": preview.additional_terms_text,
            "deduction_clauses": [item.model_dump(mode="json") for item in preview.deduction_clauses] if preview.deduction_clauses else None,
            "warnings": preview.warnings,
        }

    @app.post("/api/confirm")
    def confirm(request: ConfirmRequest):
        record = session_for(request.session_id)
        if record.preview is None:
            raise HTTPException(status_code=409, detail="Extract fields and review the confirmation form first.")
        try:
            values_without_answer_fields = {
                key: value for key, value in request.values.items()
                if key not in ANSWER_FIELD_NAMES
            }
            normalized_values = normalize_confirmation_payload(values_without_answer_fields)
            values = ConfirmationValues.model_validate(normalized_values)
            answers = WorkerAnswers.model_validate(request.answers)
        except ValidationError as exc:
            return JSONResponse(status_code=422, content=safe_validation_problems(exc.errors()))
        try:
            confirmed, result = confirm_and_check(record.preview, values.model_dump(), answers.model_dump())
        except ConfirmationRequiredError:
            return JSONResponse(status_code=422, content=[{
                "field": "confirmation", "problem": "Confirm every displayed value and answer all worker questions.",
            }])
        except Exception:
            return JSONResponse(status_code=422, content=[{
                "field": "request", "problem": "The confirmation could not be processed. Check the form and try again.",
            }])
        priority = {"issue": 0, "warning": 1, "info": 2}
        findings = sorted(result.findings, key=lambda item: priority.get(item.severity, 3))
        record.confirmed_document = confirmed.document.model_dump(mode="json")
        record.findings = [item.model_dump(mode="json") for item in findings]
        record.worker_answers = answers.model_dump(mode="json")
        worker_findings = attach_findings(record.findings, request.lang)
        return {
            "findings": worker_findings,
            "passed_checks": [label_for(check_id, request.lang) for check_id in result.passed_checks],
            "not_verifiable_summary": next((item for item in worker_findings if item["id"] == "could_not_verify_details"), None),
            "disclaimer": DISCLAIMER if request.lang == "en" else ("जानकारी है, कानूनी सलाह नहीं। MOHRE से संपर्क करें: mohre.gov.ae" if request.lang == "hi" else "یہ معلومات ہیں، قانونی مشورہ نہیں۔ MOHRE سے رابطہ کریں: mohre.gov.ae"),
            "translation_reviewed": request.lang == "en",
        }

    @app.post("/api/complaint-pack")
    def complaint_pack(request: ComplaintPackRequest, http_request: Request):
        now = time.monotonic()
        client_key = http_request.client.host if http_request.client else "unknown"
        recent = [stamp for stamp in app.state.pack_requests.get(client_key, []) if now - stamp < COMPLAINT_PACK_RATE_WINDOW_SECONDS]
        if len(recent) >= COMPLAINT_PACK_RATE_LIMIT:
            return JSONResponse(status_code=429, content={"detail": "Please wait before downloading another information pack."})
        recent.append(now)
        app.state.pack_requests[client_key] = recent
        contract_fields: dict[str, Any] = {}
        findings: list[dict[str, Any]] = []
        worker_statements: dict[str, Any] = {}
        if request.session_id:
            record = session_for(request.session_id)
            if record.confirmed_document is None or record.findings is None:
                return JSONResponse(status_code=409, content={"detail": "Confirm the contract details before downloading the information pack."})
            contract_fields = record.confirmed_document
            findings = attach_findings(record.findings, request.lang)
            worker_statements = record.worker_answers or {}
        identity = request.identity.model_dump(exclude_none=True) if request.identity else {}
        # Identity goes directly to PDF construction and nowhere in session state,
        # log output, response JSON, or model requests.
        try:
            pdf_bytes = build_pack({
                "contract_fields": contract_fields,
                "findings": findings,
                "gratuity": request.gratuity,
                "wage_delay": request.wage_delay,
                "worker_statements": worker_statements,
                "identity": identity,
                "lang": request.lang,
            })
        except Exception:
            return JSONResponse(status_code=422, content=[{
                "field": "request", "problem": "The information pack could not be prepared. Check the supplied details and try again.",
            }])
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="workright-information-pack.pdf"'},
        )

    @app.post("/api/gratuity")
    def gratuity(request: GratuityRequest):
        try:
            result = calculate_gratuity(**request.model_dump())
            return result.model_dump(mode="json")
        except (InvalidInputError, RuleNotVerifiedError):
            raise HTTPException(status_code=422, detail="Check the dates, salary, and rules configuration, then try again.") from None

    @app.post("/api/wage-delay")
    def wage_delay(request: WageDelayRequest):
        try:
            result = check_wage_delay(**request.model_dump())
            return result.model_dump(mode="json")
        except (InvalidInputError, RuleNotVerifiedError):
            raise HTTPException(status_code=422, detail="Check the wage dates, amounts, worker count, and rules configuration, then try again.") from None

    WEB_PATH.mkdir(exist_ok=True)
    app.mount("/static", StaticFiles(directory=WEB_PATH), name="static")

    @app.get("/")
    def index():
        return FileResponse(WEB_PATH / "index.html")

    return app


app = create_app()
