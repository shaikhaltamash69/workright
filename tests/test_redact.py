import json

from app.intake.redact import RedactionResult, needs_review, normalise_digits, redact


def test_redacts_each_supported_pii_type_with_numbered_placeholders():
    sample = (
        "Emirates ID: 784-2020-1234567-1\n"
        "Passport No: AB1234567\n"
        "Phone: +971 50 123 4567\n"
        "Email: worker@example.test\n"
        "IBAN: AE070331234567890123456\n"
        "Labour Card No: 123456789012\n"
        "Date of Birth: 1990-01-02\n"
        "Name: Synthetic Worker"
    )
    result = redact(sample)
    assert isinstance(result, RedactionResult)
    for placeholder in (
        "[EMIRATES_ID_1]", "[PASSPORT_1]", "[PHONE_1]", "[EMAIL_1]",
        "[IBAN_1]", "[LABOUR_CARD_1]", "[DOB_1]", "[NAME_1]",
    ):
        assert placeholder in result.text
    assert all(result.counts[kind] == 1 for kind in (
        "EMIRATES_ID", "PASSPORT", "PHONE", "EMAIL", "IBAN", "LABOUR_CARD", "DOB", "NAME"
    ))


def test_normalises_arabic_indic_and_persian_digits_before_redaction():
    assert normalise_digits("٠١٢٣٤٥٦٧٨٩ ۰۱۲۳۴۵۶۷۸۹") == "0123456789 0123456789"
    result = redact("Emirates ID: ٧٨٤-٢٠٢٠-١٢٣٤٥٦٧-١")
    assert "[EMIRATES_ID_1]" in result.text


def test_redacts_hyphenated_and_spaced_emirates_ids():
    result = redact("784-2020-1234567-1 / 784 2020 1234567 1")
    assert result.text == "[EMIRATES_ID_1] / [EMIRATES_ID_1]"


def test_redacts_domestic_and_international_uae_phone_formats():
    result = redact("Mobile 0501234567; Alt 00971 50 123 4567")
    assert "[PHONE_1]" in result.text
    assert "[PHONE_2]" in result.text


def test_redacts_labeled_job_offer_reference():
    result = redact("Based on Job Offer No B0000000AE dated 2022-01-23 || B0000000AE")
    assert "Job Offer No [REFERENCE_1]" in result.text
    assert "B0000000AE" not in result.text
    assert result.text.count("[REFERENCE_1]") == 2


def test_same_value_gets_same_placeholder_everywhere():
    result = redact("Email: same@example.test\nContact: same@example.test")
    assert result.text.count("[EMAIL_1]") == 2
    assert result.counts["EMAIL"] == 2


def test_name_value_on_next_line_and_following_phone_are_both_redacted():
    result = redact("Name:\nSynthetic Worker Phone: 050 123 4567")
    assert "[NAME_1]" in result.text
    assert "[PHONE_1]" in result.text
    assert "Synthetic Worker" not in result.text
    assert "050 123 4567" not in result.text


def test_00971_phone_number_is_redacted():
    result = redact("Call 00971 50 123 4567")
    assert "[PHONE_1]" in result.text


def test_redacts_luhn_valid_card_but_not_random_sixteen_digit_number():
    result = redact("Card: 4111 1111 1111 1111\nRandom: 4111111111111112")
    assert "[CARD_1]" in result.text
    assert "4111111111111112" in result.text
    assert result.counts.get("CARD") == 1


def test_unlabelled_salary_dates_and_article_numbers_are_preserved():
    text = "Monthly salary 3500, basic 1650. Article 51. Effective date 2026-06-01."
    assert redact(text).text == text


def test_mojibake_arabic_passport_label_is_supported():
    result = redact("Ø±Ù‚Ù… Ø§Ù„Ø¬ÙˆØ§Ø²: AB1234567")
    assert "[PASSPORT_1]" in result.text


def test_arabic_labels_are_supported_and_labels_are_anchored():
    result = redact("رقم الجواز: AB1234567\nتاريخ الميلاد: 1990-01-02\nالاسم: عامل تجريبي")
    assert "[PASSPORT_1]" in result.text
    assert "[DOB_1]" in result.text
    assert "[NAME_1]" in result.text
    assert "Synthetic User" in redact("Surname: Synthetic User").text


def test_name_value_stops_before_following_salary_field():
    result = redact("Name: Synthetic Worker Salary: 3500")
    assert "[NAME_1]" in result.text
    assert "Salary: 3500" in result.text


def test_mohre_detached_party_values_and_unlabelled_pii_are_redacted():
    text = (
        "2.Name\n"
        "Nationality Date of Birth\n"
        "Passport number Telephone number\n"
        "Synthetic Name Example\n"
        "Example Trading LLC\n"
        "AB1234567 971551234567\n"
        "Pakistan 1988-02-22\n"
        "Salary 3500 Basic 1650 Article 51 Date 2026-06-01"
    )
    result = redact(text)
    for private_value in ("AB1234567", "971551234567", "1988-02-22"):
        assert private_value not in result.text
    assert "3500" in result.text
    assert "1650" in result.text
    assert "Article 51" in result.text
    assert "2026-06-01" in result.text
    assert "Nationality Date of Birth" in result.text


def test_name_label_does_not_consume_a_row_of_other_labels():
    result = redact("2.Name\nNationality Date of Birth\nPassport number Telephone number")
    assert "Nationality Date of Birth" in result.text
    assert "Passport number Telephone number" in result.text
    assert "[NAME_1]" not in result.text


def test_result_repr_and_serialization_exclude_original_mapping_values():
    original = "worker@example.test"
    result = redact(f"Email: {original}")
    assert original not in repr(result)
    assert original not in json.dumps(result.model_dump())
    assert original not in result.model_dump_json()
    assert result.mapping
    assert "mapping" not in result.model_dump()


def test_names_without_labels_are_left_for_review_not_redacted():
    text = "Amina Synthetic"
    result = redact(text)
    assert result.text == text
    assert needs_review(result.text)


def test_needs_review_flags_long_digit_runs():
    assert any("digit" in warning.lower() for warning in needs_review("Ref: 1234567890123456"))


def test_mohre_mode_keeps_old_contract_dates_and_zero_date_placeholders():
    text = "Start date 2005-01-01; ending 00/00/0000"
    assert redact(text, layout="mohre_form").text == text
    assert "[DOB_1]" in redact(text).text


def test_mohre_name_redaction_requires_row_start_label():
    sentence = "The employee's total period of service is calculated here."
    assert redact(sentence, layout="mohre_form").text == sentence
    assert "[NAME_1]" in redact("Employee: Synthetic Worker", layout="mohre_form").text
