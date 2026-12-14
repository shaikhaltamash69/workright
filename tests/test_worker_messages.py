import ast
import re
from pathlib import Path

from app.worker_messages import attach_worker_message, load_worker_messages


ROOT = Path(__file__).resolve().parents[1]


def _engine_ids(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.id if isinstance(node.func, ast.Name) else ""
        if name in {"_record", "_missing"} and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
            found.add(str(node.args[1].value))
        if name == "Finding":
            found.update(str(keyword.value.value) for keyword in node.keywords if keyword.arg == "id" and isinstance(keyword.value, ast.Constant))
        if name == "append" and isinstance(node.func, ast.Attribute) and node.func.attr == "append" and len(node.args) == 1 and isinstance(node.args[0], ast.Constant):
            found.add(str(node.args[0].value))
    catalog_ids = set(load_worker_messages())
    found.update(str(node.value) for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in catalog_ids)
    return found


def test_every_contract_finding_and_passed_check_has_message_and_label():
    emitted = _engine_ids(ROOT / "app/rules/contract_check.py") | _engine_ids(ROOT / "app/rules/wage_delay.py")
    catalog = load_worker_messages()
    assert emitted <= catalog.keys()
    for check_id in emitted:
        entry = catalog[check_id]
        assert entry["label"]
        attached = attach_worker_message({"id": check_id, "severity": "info", "citation": "source citation"})
        assert attached["worker_message"] == entry["message"]
        assert attached["next_step"] == entry["next_step"]
        assert attached["label"] == entry["label"]
    assert "could_not_verify_details" in emitted
    assert catalog["basic_share"]["label"] == "Basic wage share"
    assert catalog["notice_balance"]["label"] == "Notice period fairness"


def test_answer_messages_use_worker_attribution_and_never_accuse():
    for check_id in ("recruitment_fee", "held_documents"):
        message = load_worker_messages()[check_id]["message"]
        assert message.startswith("You told us")
        assert "not verified" in message


def test_every_message_has_hindi_urdu_drafts_with_numbers_and_articles_preserved():
    english = load_worker_messages("en")
    number_pattern = re.compile(r"\b(?:Article\s+)?\d+(?:\.\d+)?(?:\(\d+\))*|\b\d+\b", re.I)
    assert number_pattern.findall("Article 6(4) applies for 14 days") == ["Article 6(4)", "14"]
    assert number_pattern.findall("Article 6(4) लागू, 14 दिन") == ["Article 6(4)", "14"]
    for lang in ("hi", "ur"):
        translated = load_worker_messages(lang)
        assert translated.keys() == english.keys()
        for key, source in english.items():
            draft = translated[key]
            assert draft["reviewed"] is False
            for field in ("label", "message", "next_step"):
                assert draft[field].strip()
                assert number_pattern.findall(draft[field]) == number_pattern.findall(source[field])
                for token in ("MOHRE", "UAE"):
                    if token in source[field]:
                        assert token in draft[field]
