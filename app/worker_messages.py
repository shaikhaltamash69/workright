"""Worker-facing messages for deterministic rule findings."""
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import yaml


MESSAGE_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "worker_messages.yaml"


@lru_cache(maxsize=1)
def load_worker_messages(lang: str = "en") -> dict[str, dict[str, Any]]:
    with MESSAGE_PATH.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream) or {}
    language_messages = data.get("messages")
    messages = language_messages.get(lang) if isinstance(language_messages, dict) else None
    if not isinstance(messages, dict):
        raise ValueError("worker message catalog must contain an English messages mapping")
    for key, value in messages.items():
        if not isinstance(value, dict) or not all(value.get(field) for field in ("label", "message", "next_step")):
            raise ValueError(f"worker message entry {key!r} is incomplete")
    return messages


def attach_worker_message(finding: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    entry = load_worker_messages(lang).get(str(finding.get("id", "")))
    if entry is None:
        raise KeyError(f"No worker message for finding id {finding.get('id')!r}")
    result = dict(finding)
    result["worker_message"] = entry["message"]
    result["next_step"] = entry["next_step"]
    result["label"] = entry["label"]
    result["translation_reviewed"] = bool(entry.get("reviewed", True))
    return result


def attach_findings(findings: Iterable[dict[str, Any]], lang: str = "en") -> list[dict[str, Any]]:
    return [attach_worker_message(finding, lang) for finding in findings]


def label_for(check_id: str, lang: str = "en") -> str:
    entry = load_worker_messages(lang).get(check_id)
    if entry is None:
        raise KeyError(f"No worker label for check id {check_id!r}")
    return entry["label"]
