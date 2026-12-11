"""Thin orchestration for the existing WorkRight intake, extraction, and rules modules."""
from pathlib import Path
from typing import Any, Union

from app.agent.extraction import (
    ContractExtractionPreview,
    ConfirmedContractDocument,
    build_confirmation_preview,
    check_confirmed_documents,
    confirm_extracted_fields,
    extract_contract_fields,
)
from app.intake.uploads import IntakeResult, process_upload
from app.rules.contract_check import ContractCheckResult, ContractDocument


def intake_document(path: Union[str, Path]) -> IntakeResult:
    """Run local text/OCR extraction and redaction on an upload."""
    return process_upload(path)


def extract_document_fields(
    intake: IntakeResult, *, client: Any = None
) -> tuple[ContractDocument, ContractExtractionPreview]:
    """Extract a safe intake result and prepare the existing worker preview."""
    document = extract_contract_fields(intake, client=client)
    return document, build_confirmation_preview(document)


def confirm_and_check(
    preview: ContractExtractionPreview,
    values: dict,
    answers: dict,
) -> tuple[ConfirmedContractDocument, ContractCheckResult]:
    """Apply worker confirmations, then invoke only the deterministic checker."""
    confirmed = confirm_extracted_fields(preview, values, answers)
    result = check_confirmed_documents(contract=confirmed)
    return confirmed, result
