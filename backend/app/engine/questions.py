"""Loads the question bank and exposes lookup helpers."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_RULES_DIR = Path(__file__).parent / "rules"


@lru_cache
def _load() -> dict:
    with open(_RULES_DIR / "questions.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def all_questions() -> list[dict]:
    return _load()["questions"]


@lru_cache
def max_questions() -> int:
    return int(_load().get("max_questions", 15))


@lru_cache
def question_by_id() -> dict[str, dict]:
    return {q["id"]: q for q in all_questions()}


@lru_cache
def all_fact_keys() -> tuple[str, ...]:
    return tuple(q["fact"] for q in all_questions())


@lru_cache
def fact_to_question() -> dict[str, str]:
    return {q["fact"]: q["id"] for q in all_questions()}


def localized(node: dict[str, Any] | None, locale: str) -> str | None:
    if not node:
        return None
    return node.get("ar" if locale == "ar" else "fr")
