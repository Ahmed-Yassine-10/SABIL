"""Optional LLM tie-breaker, invoked ONLY when the rule engine is ambiguous.

The deterministic classifier remains authoritative; this just helps disambiguate near a
boundary. Returns None when Gemini is unavailable or the response is unusable, so the
caller keeps the rule-based stage.
"""

from app.llm.client import generate_json
from app.llm.prompts import classify_tiebreak_prompt


def tiebreak(payload: dict, candidates: list[int], locale: str = "fr") -> dict | None:
    result = generate_json(classify_tiebreak_prompt(payload, candidates, locale))
    if not result:
        return None
    try:
        stage = int(result.get("stage"))
    except (TypeError, ValueError):
        return None
    if stage not in candidates:
        return None
    return {
        "stage": stage,
        "rationale": str(result.get("rationale", "")),
        "cited_fields": list(result.get("cited_fields", [])),
    }
