"""Document ingestion for Feature 3 — extract *signals* that ground & refine the roadmap.

Pipeline: bytes -> plain text -> signals (short tags + free text).
  * Text extraction is local and failure-safe (txt/md decode; PDF via pypdf if installed).
  * Signal extraction prefers Gemini (semantic), but falls back to a deterministic keyword
    heuristic so it works fully offline. Either way it never raises into the request.

Signals are intentionally lightweight strings (e.g. "business_plan", "financial_projections",
"sector:agrifood"). They feed the retrieval free-text channel and are surfaced in the UI so
the user sees *why* a document changed their roadmap — never a hidden side effect.
"""

from __future__ import annotations

import json
import logging

from app.llm.client import generate_text

logger = logging.getLogger("sabil.documents")

MAX_CHARS = 20_000  # cap text we keep / send to the model

# Deterministic fallback heuristics: signal -> trigger keywords (FR/EN/AR).
_HEURISTICS: dict[str, list[str]] = {
    "business_plan": ["business plan", "plan d'affaires", "modèle économique", "مخطط أعمال"],
    "financial_projections": ["prévision", "projection", "compte de résultat", "cash flow",
                              "trésorerie", "bilan", "chiffre d'affaires", "توقعات مالية"],
    "market_study": ["étude de marché", "segment", "concurrent", "tam", "sam", "som", "دراسة سوق"],
    "legal_registration": ["registre de commerce", "rne", "statuts", "patente", "matricule fiscal",
                           "السجل التجاري"],
    "traction_evidence": ["clients", "ventes", "contrat", "lettre d'intention", "mrr", "revenu récurrent",
                          "عقد", "مبيعات"],
    "team_credentials": ["cv", "fondateur", "associé", "équipe", "organigramme", "فريق"],
    "certification": ["certificat", "agrément", "iso", "haccp", "norme", "شهادة"],
    "pitch_deck": ["pitch", "deck", "présentation investisseur", "levée de fonds"],
}


def extract_text(filename: str, content_type: str | None, data: bytes) -> str:
    """Best-effort plain-text extraction. Never raises; returns "" on failure."""
    name = (filename or "").lower()
    ctype = (content_type or "").lower()
    try:
        if name.endswith(".pdf") or "pdf" in ctype:
            return _extract_pdf(data)
        # txt / md / csv / json and anything decodable as text
        return data.decode("utf-8", errors="ignore")
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Text extraction failed for %s: %s", filename, exc)
        return ""


def _extract_pdf(data: bytes) -> str:
    try:
        import io

        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        parts = []
        for page in reader.pages[:40]:  # cap pages
            parts.append(page.extract_text() or "")
        return "\n".join(parts)
    except Exception as exc:
        logger.warning("PDF extraction unavailable/failed: %s", exc)
        return ""


def _heuristic_signals(text: str) -> list[str]:
    low = text.lower()
    found = [sig for sig, kws in _HEURISTICS.items() if any(k in low for k in kws)]
    return found


def _llm_signals(text: str, locale: str) -> list[str] | None:
    """Ask Gemini for grounded signal tags. Returns None if unavailable/invalid."""
    snippet = text[:6000]
    allowed = ", ".join(_HEURISTICS.keys())
    prompt = (
        "Tu analyses un document d'entrepreneur (extrait ci-dessous). "
        "Identifie UNIQUEMENT les éléments réellement présents parmi cette liste de tags : "
        f"[{allowed}]. "
        "N'invente rien : si un élément n'apparaît pas clairement, ne le liste pas. "
        "Tu peux aussi ajouter au plus un tag de secteur sous la forme 'sector:<slug>' "
        "(ex: sector:agrifood, sector:tech). "
        'Réponds en JSON strict: {"signals": ["tag1", "tag2", ...]}.\n\n'
        f"Extrait:\n{snippet}"
    )
    raw = generate_text(prompt)
    if not raw:
        return None
    try:
        # tolerate models that wrap JSON in prose/```json fences
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end == -1:
            return None
        data = json.loads(raw[start : end + 1])
        sigs = data.get("signals", [])
        return [str(s).strip() for s in sigs if str(s).strip()][:8]
    except Exception:
        return None


def extract_signals(text: str, locale: str = "fr") -> tuple[list[str], bool]:
    """Return (signals, used_llm). Always succeeds (heuristic fallback)."""
    if not text.strip():
        return [], False
    llm = _llm_signals(text, locale)
    if llm:
        # union with heuristics keeps recall high even if the model is terse
        merged = list(dict.fromkeys(llm + _heuristic_signals(text)))
        return merged[:10], True
    return _heuristic_signals(text), False


def signals_to_free_text(signals: list[str]) -> str:
    """Turn signal tags into retrieval free-text (sector tags become the bare slug)."""
    words: list[str] = []
    for s in signals:
        if s.startswith("sector:"):
            words.append(s.split(":", 1)[1])
        else:
            words.append(s.replace("_", " "))
    return " ".join(words)


def signals_to_sector(signals: list[str]) -> str | None:
    for s in signals:
        if s.startswith("sector:"):
            return s.split(":", 1)[1] or None
    return None
