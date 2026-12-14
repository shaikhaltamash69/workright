"""Draft missing worker-message translations from static English catalog text only.

Running this script sends the English message templates (never worker or contract
data) to Groq. Every generated locale entry is marked reviewed=false.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import tempfile

from dotenv import load_dotenv
from groq import Groq
import yaml


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "knowledge" / "worker_messages.yaml"
SYSTEM_PROMPT = (
    "Translate the supplied static worker-facing English text into the requested language. "
    "Use plain everyday language; keep numbers, article numbers and the words \"MOHRE\" "
    "and \"UAE\" unchanged; give no legal advice. Return only a JSON object with the same "
    "IDs and the fields label, message, next_step. Do not add or remove facts."
)
NUMBER_PATTERN = re.compile(r"\b(?:Article\s+)?\d+(?:\.\d+)?(?:\(\d+\))*|\b\d+\b", re.I)


def _protected(text: str) -> list[str]:
    return NUMBER_PATTERN.findall(text)


def _draft(client: Groq, model: str, lang: str, missing: dict) -> dict:
    user_payload = json.dumps({"target_language": {"hi": "Hindi", "ur": "Urdu"}[lang], "entries": missing}, ensure_ascii=False)
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_payload}],
    )
    content = response.choices[0].message.content or "{}"
    parsed = json.loads(content)
    return parsed.get("entries", parsed)


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY is required to draft translations.")
    model = os.getenv("GROQ_TRANSLATION_MODEL", "qwen/qwen3.8-27b")
    catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
    messages = catalog["messages"]
    english = messages["en"]
    client = Groq(api_key=api_key)
    for lang in ("hi", "ur"):
        locale = messages.setdefault(lang, {})
        missing = {key: {field: value[field] for field in ("label", "message", "next_step")} for key, value in english.items() if key not in locale}
        if not missing:
            continue
        drafted = _draft(client, model, lang, missing)
        if set(drafted) != set(missing):
            raise ValueError(f"Groq returned incomplete {lang} IDs")
        for key, source in missing.items():
            translation = drafted[key]
            if not all(isinstance(translation.get(field), str) and translation[field].strip() for field in ("label", "message", "next_step")):
                raise ValueError(f"Incomplete {lang} translation for {key}")
            for field in ("label", "message", "next_step"):
                if _protected(source[field]) != _protected(translation[field]):
                    raise ValueError(f"Numbers/article references changed in {lang}:{key}:{field}; catalog not written")
                for token in ("MOHRE", "UAE"):
                    if token in source[field] and token not in translation[field]:
                        raise ValueError(f"Required name changed in {lang}:{key}:{field}; catalog not written")
            locale[key] = {**translation, "reviewed": False}
    rendered = yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False, width=110)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=CATALOG.parent, delete=False) as stream:
        stream.write(rendered)
        temp_path = Path(stream.name)
    temp_path.replace(CATALOG)
    print(f"Drafted Hindi and Urdu worker messages for {len(english)} IDs; all marked reviewed=false.")


if __name__ == "__main__":
    main()
