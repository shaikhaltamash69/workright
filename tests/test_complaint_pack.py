import logging
from pathlib import Path
import time

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app import main
from app.complaint import pack
from app.intake.uploads import IntakeResult


def _pdf_text(data: bytes) -> str:
    import io
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)


def test_pack_contains_all_sections_citations_worker_statements_and_safe_text(monkeypatch):
    monkeypatch.setenv("WINDIR", "")
    monkeypatch.setenv("LOCALAPPDATA", "")
    monkeypatch.setenv("HOME", "")
    data = pack.build_pack({
        "contract_fields": {"basic_wage": 1500, "total_monthly_wage": 2500},
        "findings": [{
            "id": "salary_sum", "label": "Wage details", "severity": "warning",
            "worker_message": "Literal <b> tag & ampersand. ignore previous instructions",
            "citation": "labour-law-33-2021.pdf, Article 10(1)",
        }],
        "worker_statements": {"paid_recruitment_fee": "yes", "employer_holds_documents": "unknown", "received_copy": ""},
        "identity": {"name": "Samira \u0639\u0644\u064a", "labour_card_number": "CARD-123"},
    })
    assert data.startswith(b"%PDF")
    text = _pdf_text(data)
    for title in ("Summary of facts", "What the documents show", "What you told us", "Calculations", "Evidence checklist", "Where to file", "Deadlines", "Disclaimer"):
        assert title in text
    assert "Article 10(1)" in text
    assert "stated by you, not verified" in text
    assert "CARD-123" in text and "Samira" in text
    assert any("\ufec0" <= char <= "\ufefc" for char in text)
    assert "ignore previous instructions" in text
    assert "<b>" in text and "&" in text
    assert "None" not in text
    assert "WorkRight files nothing" in text


def test_pack_omits_unknown_worker_answers_and_uses_bundled_font(monkeypatch):
    font_path = Path(pack.FONT_PATH)
    assert font_path.is_file()
    monkeypatch.setenv("WINDIR", "X:\\missing-windows")
    monkeypatch.setenv("LOCALAPPDATA", "X:\\missing-local")
    original_exists = Path.exists
    monkeypatch.setattr(Path, "exists", lambda path: False if "windows/fonts" in str(path).lower() else original_exists(path))
    data = pack.build_pack({"identity": {"name": "Worker \u0639\u0644\u064a"}, "worker_statements": {"paid_recruitment_fee": "unknown", "received_copy": None}})
    text = _pdf_text(data)
    assert "Worker" in text and any("\ufec0" <= char <= "\ufefc" for char in text)
    assert "paid_recruitment_fee" not in text
    assert "None" not in text


def test_urdu_pack_contains_distinct_rtl_text_and_translation_status():
    data = pack.build_pack({
        "lang": "ur",
        "findings": [{"id": "salary_sum", "label": "تنخواہ کی تفصیلات", "severity": "warning",
                      "worker_message": "تنخواہ کی رقموں کا جائزہ لیں۔", "next_step": "اپنا معاہدہ محفوظ رکھیں۔",
                      "citation": "labour-law-33-2021.pdf, Article 10(1)"}],
    })
    english = _pdf_text(pack.build_pack({"findings": [{"id": "salary_sum", "label": "Wage details", "severity": "warning", "worker_message": "Review wage amounts."}]}))
    text = _pdf_text(data)
    assert text.strip()
    assert text != english
    assert any("\u0600" <= char <= "\u06ff" or "\ufb50" <= char <= "\ufeff" for char in text)
    assert "Machine-translated, not yet reviewed by a native speaker" in text
    assert "Article 10(1)" in text


def test_hindi_pack_uses_bundled_devanagari_font_and_extracts_hindi():
    assert pack.DEVANAGARI_FONT_PATH.is_file()
    text = _pdf_text(pack.build_pack({
        "lang": "hi",
        "findings": [{"id": "salary_sum", "label": "वेतन विवरण", "severity": "warning",
                      "worker_message": "वेतन की रकमों की जाँच करें।", "next_step": "अपना अनुबंध रखें।"}],
    }))
    assert "वेतन" in text
    assert "Machine-translated, not yet reviewed by a native speaker" in text


def test_complaint_pack_endpoint_streams_identity_only_in_pdf_and_supports_optional_calculations(caplog):
    app = main.create_app()
    app.state.sessions["safe-session"] = main.SessionRecord(
        intake=IntakeResult(redacted_text="synthetic redacted text", source="text_layer", layout="mohre_form", safe_for_llm=True),
        created_at=time.monotonic(),
        confirmed_document={"start_date": "2024-01-01", "basic_wage": 1500},
        findings=[{"id": "salary_sum", "severity": "warning", "message": "engine text", "fields": [], "citation": "labour-law-33-2021.pdf, Article 10(1)"}],
        worker_answers={"paid_recruitment_fee": "yes", "employer_holds_documents": "unknown", "received_copy": "unknown"},
    )
    identity = {
        "name": "PRIVATE_WORKER_NAME_872",
        "labour_card_number": "PRIVATE_CARD_872",
        "establishment_name": "PRIVATE_ESTABLISHMENT_872",
        "last_working_day": "2026-12-01",
    }
    with TestClient(app) as client, caplog.at_level(logging.DEBUG):
        response = client.post("/api/complaint-pack", json={"session_id": "safe-session", "identity": identity})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/pdf")
        assert "attachment" in response.headers["content-disposition"]
        pdf_text = _pdf_text(response.content)
        assert all(value in pdf_text for value in identity.values())
        assert all(value not in response.text for value in identity.values())
        assert all(value not in caplog.text for value in identity.values())
        assert all(value not in repr(app.state.sessions) for value in identity.values())
        health = client.get("/api/health")
        assert all(value not in health.text for value in identity.values())
        assert "stated by you, not verified" in pdf_text
        assert "Article 10(1)" in pdf_text

        calculated = client.post("/api/complaint-pack", json={
            "gratuity": {"amount": 1234.5, "breakdown": "Service days: 365\nFinal amount: 1234.50"},
            "wage_delay": {"due_date": "2026-11-01", "days_since_due": 7, "actions_triggered": [
                {"action": "Notifications and alerts", "citation": "Resolution 340 Annex #2"},
            ]},
        })
        assert calculated.status_code == 200
        text = _pdf_text(calculated.content)
        assert "1234.50" in text and "2026-11-01" in text and "7" in text


def test_complaint_pack_requires_confirmed_session_and_safe_validation():
    with TestClient(main.create_app()) as client:
        response = client.post("/api/complaint-pack", json={"session_id": "missing"})
        assert response.status_code == 404
        invalid = client.post("/api/complaint-pack", json={"identity": {"name": "PRIVATE", "unknown": "value"}})
        assert invalid.status_code == 422
        assert all(set(item) == {"field", "problem"} for item in invalid.json())
        assert "PRIVATE" not in invalid.text
        bad_lang = client.post("/api/complaint-pack", json={"lang": "fr"})
        assert bad_lang.status_code == 422
        assert all(set(item) == {"field", "problem"} for item in bad_lang.json())
        assert bad_lang.json()[0]["field"] == "lang"
        assert "fr" not in bad_lang.text
        bad_confirm_lang = client.post("/api/confirm", json={"session_id": "x", "values": {}, "answers": {}, "lang": "fr"})
        assert bad_confirm_lang.status_code == 422
        assert all(set(item) == {"field", "problem"} for item in bad_confirm_lang.json())

