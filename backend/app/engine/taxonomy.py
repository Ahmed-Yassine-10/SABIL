"""Loads the maturity taxonomy (dimension scoring rules + stage floors)."""

from functools import lru_cache
from pathlib import Path

import yaml

_RULES_DIR = Path(__file__).parent / "rules"


@lru_cache
def _load() -> dict:
    with open(_RULES_DIR / "taxonomy.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def stages() -> list[dict]:
    return _load()["stages"]


@lru_cache
def dimension_rules() -> dict:
    return _load()["dimensions"]


def stage_name(stage_id: int, locale: str) -> str:
    for s in stages():
        if s["id"] == stage_id:
            return s["name"].get("ar" if locale == "ar" else "fr")
    return str(stage_id)
