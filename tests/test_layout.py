import socket

import pytest
from reportlab.pdfgen import canvas

from app.intake.layout import (
    Word, detect_template, derive_flags, english_column, extract_additional_terms_text,
    mask_party_block, rebuild_bilingual_lines, rebuild_lines, restore_text_layer_token,
)
from app.intake.redact import normalise_text
from app.intake.uploads import process_upload


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked_socket(*args, **kwargs):
        raise AssertionError("network access is forbidden in layout tests")

    monkeypatch.setattr(socket, "socket", blocked_socket)


def _make_form(path, *, include_top_anchor=True, include_bottom_anchor=True, template=True):
    page_width, page_height = 600, 800
    pdf = canvas.Canvas(str(path), pagesize=(page_width, page_height))
    pdf.setFont("Helvetica", 11)
    if template:
        pdf.drawString(40, 760, "MINISTRY OF HUMAN RESOURCES")
        pdf.drawString(40, 740, "JOB OFFER WORK STYLE Part-time")
        pdf.drawString(40, 720, "TRANSACTION 87654321 PERMIT 99887766 PERMIT TYPE")
        pdf.drawString(40, 700, "Working days and hours")
    if include_top_anchor:
        pdf.drawString(40, 675, "It is on")
    pdf.drawString(40, 650, "2.Name")
    pdf.drawString(40, 630, "Nationality Date of Birth Qualification")
    pdf.drawString(40, 610, "Passport number Telephone number")
    pdf.drawString(40, 590, "Synthetic Name Example")
    pdf.drawString(40, 570, "Example Trading LLC")
    pdf.drawString(40, 550, "AB1234567 971551234567")
    pdf.drawString(40, 530, "Pakistan 1988-02-22")
    pdf.drawString(40, 510, "Bachelor of Arts")
    pdf.drawString(40, 490, "Date of Birth 1990/01/01")
    pdf.drawString(40, 470, "Emirate / City")
    pdf.drawString(40, 450, "Dubai")
    pdf.drawString(360, 590, "ARABIC_PRIVATE_NAME")
    pdf.drawString(360, 550, "RIGHT_COLUMN_PRIVATE_PASSPORT")
    if include_bottom_anchor:
        pdf.drawString(40, 420, "Article (1)")
    pdf.drawString(40, 390, "Probation period of")
    pdf.drawString(230, 390, "6 months")
    pdf.drawString(40, 360, "Monthly salary 3500 Basic 1650 Housing 825")
    pdf.drawString(360, 330, "ARABIC_COLUMN_KEEP")
    pdf.save()


def test_layout_pipeline_masks_party_block_and_keeps_english_contract_terms(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_DELETE_UPLOADS", "true")
    upload = tmp_path / "synthetic_mohre_offer.pdf"
    _make_form(upload)

    result = process_upload(upload)

    assert result.layout == "mohre_form"
    assert result.safe_for_llm is True
    assert result.derived_flags == {
        "work_pattern": "part-time",
        "doc_type": "offer",
        "nationality_present": True,
        "date_of_birth_present": True,
        "passport_present": True,
        "qualification_present": True,
        "worker_name_present": True,
        "employer_name_present": False,
        "employer_address_present": True,
    }
    for private_value in (
        "Synthetic Name Example", "Example Trading LLC", "AB1234567",
        "971551234567", "1988-02-22", "Bachelor of Arts", "87654321", "99887766",
        "ARABIC_PRIVATE_NAME", "RIGHT_COLUMN_PRIVATE_PASSPORT",
    ):
        assert private_value not in result.redacted_text
    for retained in ("Article (1)", "Probation period of 6 months", "3500", "1650", "825"):
        assert retained in result.redacted_text
    assert not upload.exists()
    assert "ARABIC_COLUMN_KEEP" in result.redacted_text
    assert "Synthetic Name Example" not in repr(result)
    assert "Synthetic Name Example" not in result.model_dump_json()


def test_missing_article_anchor_is_unsafe_and_warns(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_DELETE_UPLOADS", "false")
    upload = tmp_path / "missing_article.pdf"
    _make_form(upload, include_bottom_anchor=False)
    result = process_upload(upload)
    assert result.layout == "mohre_form"
    assert result.safe_for_llm is False
    assert any("Article (1)" in warning for warning in result.warnings)


def test_missing_top_anchor_is_unsafe_and_warns(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_DELETE_UPLOADS", "false")
    upload = tmp_path / "missing_top.pdf"
    _make_form(upload, include_top_anchor=False)
    result = process_upload(upload)
    assert result.safe_for_llm is False
    assert any("It is on" in warning for warning in result.warnings)


def test_generic_document_is_never_marked_safe(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_DELETE_UPLOADS", "false")
    upload = tmp_path / "generic.pdf"
    _make_form(upload, template=False, include_top_anchor=False, include_bottom_anchor=False)
    result = process_upload(upload)
    assert result.layout == "generic"
    assert result.safe_for_llm is False
    assert result.warnings


def test_template_detection_and_derived_flags_do_not_retain_party_values():
    words = [
        Word("MINISTRY", 10, 0, 60, 10, 1, 600),
        Word("OF", 62, 0, 80, 10, 1, 600),
        Word("HUMAN", 82, 0, 130, 10, 1, 600),
        Word("RESOURCES", 132, 0, 220, 10, 1, 600),
        Word("WORK", 10, 20, 45, 30, 1, 600),
        Word("STYLE", 47, 20, 80, 30, 1, 600),
        Word("Part-time", 100, 20, 150, 30, 1, 600),
        Word("Article", 10, 40, 45, 50, 1, 600),
        Word("(1)", 47, 40, 60, 50, 1, 600),
        Word("JOB", 10, 60, 35, 70, 1, 600),
        Word("OFFER", 37, 60, 75, 70, 1, 600),
        Word("It", 10, 80, 18, 90, 1, 600),
        Word("is", 20, 80, 30, 90, 1, 600),
        Word("on", 32, 80, 45, 90, 1, 600),
        Word("Passport", 10, 100, 55, 110, 1, 600),
        Word("AB1234567", 10, 120, 70, 130, 1, 600),
        Word("Article", 10, 140, 45, 150, 1, 600),
        Word("(1)", 47, 140, 60, 150, 1, 600),
    ]
    assert detect_template(words) == "mohre_form"
    flags = derive_flags(words)
    assert flags == {
        "work_pattern": "part-time",
        "doc_type": "offer",
        "nationality_present": False,
        "date_of_birth_present": False,
        "passport_present": True,
        "qualification_present": False,
        "worker_name_present": False,
        "employer_name_present": False,
        "employer_address_present": False,
    }
    assert "AB1234567" not in repr(flags)
    assert "AB1234567" not in str(flags)


def test_template_detection_accepts_official_form_title_when_masthead_is_missing():
    words = [
        Word("EMPLOYMENT", 10, 0, 80, 10, 1, 600),
        Word("CONTRACT", 82, 0, 140, 10, 1, 600),
        Word("WORK", 10, 20, 45, 30, 1, 600),
        Word("STYLE", 47, 20, 80, 30, 1, 600),
        Word("PERMIT", 10, 40, 50, 50, 1, 600),
        Word("TYPE", 52, 40, 80, 50, 1, 600),
    ]
    assert detect_template(words) == "mohre_form"


def test_presence_flags_only_expose_boolean_party_field_presence():
    words = [
        Word("It", 10, 0, 18, 10, 1, 600), Word("is", 20, 0, 30, 10, 1, 600), Word("on", 32, 0, 45, 10, 1, 600),
        Word("Employer", 10, 20, 60, 30, 1, 600), Word("Name", 62, 20, 90, 30, 1, 600), Word("Private", 100, 20, 140, 30, 1, 600),
        Word("Employer", 10, 40, 60, 50, 1, 600), Word("Address", 62, 40, 100, 50, 1, 600), Word("Private", 110, 40, 150, 50, 1, 600),
        Word("Article", 10, 60, 45, 70, 1, 600), Word("(1)", 47, 60, 60, 70, 1, 600),
    ]
    flags = derive_flags(words)
    assert flags["employer_name_present"] is True
    assert flags["employer_address_present"] is True
    assert "Private" not in str(flags)


def test_visual_order_mojibake_arabic_letters_are_reordered_by_letter_pair():
    assert restore_text_layer_token("\u00d8\u00b6\u00d8\u00b1\u00d8\u00b9") == "\u00d8\u00b9\u00d8\u00b1\u00d8\u00b6"
    assert restore_text_layer_token("\u00d8\u00b1\u00d9\u2021\u00d8\u00b4\u00d8\u00a3") == "\u00d8\u00a3\u00d8\u00b4\u00d9\u2021\u00d8\u00b1"
    assert restore_text_layer_token("6") == "6"
    assert restore_text_layer_token("6\u00d8\u00b1\u00d9\u2021\u00d8\u00b4\u00d8\u00a3ABC") == "6\u00d8\u00a3\u00d8\u00b4\u00d9\u2021\u00d8\u00b1ABC"
    assert restore_text_layer_token("PART\u00ef\u00bf\u00bdTIME") == "PART-TIME"
    visual_presentation_form = "\ufef2\ufe8b\ufeb0\ufea0\ufedf\u0627"
    assert normalise_text(restore_text_layer_token(visual_presentation_form)) == "\u0627\u0644\u062c\u0632\u0626\u064a"


def test_extract_additional_terms_returns_literal_article_four_only():
    words = [
        Word("Article", 10, 10, 45, 20, 1, 600), Word("(4)", 47, 10, 60, 20, 1, 600), Word("Additional", 70, 10, 130, 20, 1, 600), Word("Terms", 135, 10, 165, 20, 1, 600),
        Word("1.", 10, 30, 18, 40, 1, 600), Word("No", 20, 30, 35, 40, 1, 600), Word("deductions", 37, 30, 100, 40, 1, 600), Word("without", 102, 30, 145, 40, 1, 600), Word("notice", 147, 30, 185, 40, 1, 600),
        Word("Article", 10, 50, 45, 60, 1, 600), Word("(5)", 47, 50, 60, 60, 1, 600), Word("Declarations", 70, 50, 140, 60, 1, 600),
    ]
    assert extract_additional_terms_text(words) == "No deductions without notice"


def test_extract_additional_terms_ignores_printed_standard_sentence():
    words = [
        Word("Article", 10, 10, 45, 20, 1, 600), Word("(4)", 47, 10, 60, 20, 1, 600), Word("Additional", 70, 10, 130, 20, 1, 600), Word("Terms", 135, 10, 165, 20, 1, 600),
        Word("1.", 10, 30, 18, 40, 1, 600),
        Word("Any", 10, 45, 35, 55, 1, 600), Word("condition", 37, 45, 90, 55, 1, 600), Word("that", 92, 45, 120, 55, 1, 600), Word("violates", 122, 45, 170, 55, 1, 600), Word("the", 172, 45, 195, 55, 1, 600), Word("law", 197, 45, 220, 55, 1, 600),
        Word("Article", 10, 70, 45, 80, 1, 600), Word("(5)", 47, 70, 60, 80, 1, 600),
    ]
    assert extract_additional_terms_text(words) is None


def test_rebuild_lines_separates_overlapping_english_lines_by_baseline(tmp_path):
    from app.intake.layout import read_words

    path = tmp_path / "overlapping_boilerplate.pdf"
    pdf = canvas.Canvas(str(path), pagesize=(600, 800))
    pdf.setFont("Helvetica", 11)
    pdf.drawString(40, 500, "Any condition that violates the provisions of Decree-Law No. 33 of 2021 concerning regulation of labour relations")
    pdf.drawString(40, 493, "The executive regulations and decisions in force in respect thereof shall be null and void.")
    pdf.save()
    lines = rebuild_lines(read_words(path))
    assert "Any condition that violates the provisions of Decree-Law No. 33 of 2021 concerning regulation of labour relations" in lines
    assert "The executive regulations and decisions in force in respect thereof shall be null and void." in lines


def test_mask_party_block_fails_closed_when_anchor_is_missing():
    words = [Word("Synthetic", 10, 10, 60, 20, 1, 600), Word("Article", 10, 30, 50, 40, 1, 600), Word("(1)", 52, 30, 65, 40, 1, 600)]
    result = mask_party_block(words)
    assert result.safe_for_llm is False
    assert result.words == words
    assert result.warnings


def test_english_column_splits_by_page_midpoint_and_rebuilds_lines():
    words = [
        Word("Probation", 40, 10, 90, 20, 1, 600),
        Word("6", 120, 10, 126, 20, 1, 600),
        Word("months", 128, 10, 165, 20, 1, 600),
        Word("اسم", 360, 10, 390, 20, 1, 600),
    ]
    english, arabic = english_column(words)
    assert [word.text for word in english] == ["Probation", "6", "months"]
    assert [word.text for word in arabic] == ["اسم"]
    assert rebuild_lines(english) == ["Probation 6 months"]


def test_bilingual_row_keeps_right_only_value_after_english_label():
    words = [
        Word("Probation period", 30, 10, 150, 15, 1, 600),
        Word("6 months", 430, 14, 520, 19, 1, 600),
    ]
    assert rebuild_bilingual_lines(words) == ["Probation period || 6 months"]


def test_bilingual_right_column_words_are_ordered_right_to_left():
    words = [
        Word("LEFT", 20, 10, 50, 20, 1, 600),
        Word("RIGHT", 470, 10, 520, 20, 1, 600),
        Word("LEFTMOST", 390, 10, 450, 20, 1, 600),
    ]
    assert rebuild_bilingual_lines(words) == ["LEFT || RIGHT LEFTMOST"]


def test_clause_numbers_align_columns_when_right_baseline_is_closer_to_next_row():
    words = [
        Word("2.", 20, 10, 30, 15, 1, 600),
        Word("Probation", 35, 10, 100, 15, 1, 600),
        Word("3.", 20, 20, 30, 25, 1, 600),
        Word("Annual leave", 35, 20, 115, 25, 1, 600),
        Word(".2", 560, 16, 575, 21, 1, 600),
        Word("6 months", 410, 16, 500, 21, 1, 600),
        Word(".3", 560, 26, 575, 31, 1, 600),
        Word("30 days", 410, 26, 500, 31, 1, 600),
    ]
    rows = rebuild_bilingual_lines(words)
    assert any("2. Probation || .2 6 months" == row for row in rows)
    assert any("3. Annual leave || .3 30 days" == row for row in rows)


def test_nfkc_normalises_arabic_presentation_forms_before_redaction():
    assert normalise_text("ﻳﻌﻤﻞ") == "يعمل"


def test_smoke_script_rejects_output_outside_eval_real(tmp_path, monkeypatch):
    from scripts.intake_smoke import main

    source = tmp_path / "input.pdf"
    source.write_bytes(b"placeholder")
    outside = tmp_path / "redacted.txt"
    monkeypatch.setattr(
        "sys.argv",
        ["intake_smoke.py", str(source), "--out", str(outside)],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
