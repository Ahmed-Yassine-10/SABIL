"""Natural-language diagnostic synthesis (Gemini, with deterministic fallback)."""

from app.engine.taxonomy import stage_name
from app.llm.client import generate_text
from app.llm.prompts import synthesis_prompt


def synthesize(payload: dict, locale: str = "fr") -> str:
    """Return a synthesis string. Uses Gemini when available, else a deterministic summary."""
    text = generate_text(synthesis_prompt(payload, locale))
    if text:
        return text
    return _fallback(payload, locale)


def _fallback(payload: dict, locale: str) -> str:
    stage = payload.get("classified_stage")
    name = stage_name(stage, locale) if stage else "?"
    gaps = payload.get("gaps", [])
    blockers = payload.get("blockers", [])
    if locale == "ar":
        parts = [f"يضع التشخيص المشروع في مرحلة «{name}»."]
        if gaps:
            parts.append(gaps[0].get("explanation", ""))
        if blockers:
            parts.append("أهم العوائق: " + "؛ ".join(b.get("title", "") for b in blockers[:3]) + ".")
        return " ".join(p for p in parts if p)
    parts = [f"Le diagnostic situe le projet à l'étape « {name} »."]
    if gaps:
        parts.append(gaps[0].get("explanation", ""))
    if blockers:
        parts.append(
            "Blocages prioritaires : " + " ; ".join(b.get("title", "") for b in blockers[:3]) + "."
        )
    return " ".join(p for p in parts if p)
