"""The catalog of facts the rule engine understands, derived from questions.yaml.

The assistant uses this two ways:
  * to TELL the LLM exactly which fact keys / value types / allowed options exist, so a
    free-text statement ("j'ai enfin enregistré ma société") maps onto a real engine fact
    (`legal_status = registered`) and nothing is invented;
  * to VALIDATE & COERCE the LLM's proposed updates before they touch the answers ledger —
    an update referencing an unknown key or an out-of-vocabulary option is rejected, so the
    deterministic engine never receives garbage.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from app.engine.questions import all_questions
from app.services import intake_service

# Facts that describe the project identity / self-assessment, not capabilities the founder
# can "achieve" — the assistant must not silently overwrite these from chatter.
_LOCKED_FACTS = {"sector", "project_description", "self_stage"}


@lru_cache
def catalog() -> dict[str, dict[str, Any]]:
    """fact_key -> {question_id, type, dimension, options[], label_fr, updatable}."""
    out: dict[str, dict[str, Any]] = {}
    for q in all_questions():
        fact = q["fact"]
        options = [o["value"] for o in q.get("options", [])] if q.get("options") else []
        out[fact] = {
            "question_id": q["id"],
            "type": q["type"],
            "dimension": q.get("dimension"),
            "options": options,
            "label_fr": (q.get("text") or {}).get("fr", fact),
            "updatable": fact not in _LOCKED_FACTS,
        }
    return out


def updatable_facts() -> dict[str, dict[str, Any]]:
    return {k: v for k, v in catalog().items() if v["updatable"]}


def describe_for_prompt() -> str:
    """A compact, model-friendly listing of updatable facts and their accepted values."""
    lines: list[str] = []
    for fact, meta in updatable_facts().items():
        spec = meta["type"]
        if meta["options"]:
            spec += " ∈ {" + ", ".join(meta["options"]) + "}"
        elif meta["type"] == "bool":
            spec = "bool (true/false)"
        elif meta["type"] == "number":
            spec = "number"
        lines.append(f"- {fact} ({spec}) — {meta['label_fr']}")
    return "\n".join(lines)


def validate_update(fact: str, value: Any) -> tuple[bool, Any, str | None]:
    """Validate+coerce one proposed (fact, value). Returns (ok, coerced_value, reason)."""
    meta = catalog().get(fact)
    if not meta:
        return False, None, f"unknown fact '{fact}'"
    if not meta["updatable"]:
        return False, None, f"fact '{fact}' is not assistant-updatable"

    coerced = intake_service._coerce(meta["type"], value)
    if coerced is None and value is not None:
        return False, None, f"value '{value}' invalid for type {meta['type']}"

    if meta["options"]:
        # single/multi choice must stay within the declared vocabulary
        check = coerced if isinstance(coerced, list) else [coerced]
        bad = [c for c in check if str(c) not in meta["options"]]
        if bad:
            return False, None, f"value(s) {bad} not in allowed options for '{fact}'"

    return True, coerced, None
