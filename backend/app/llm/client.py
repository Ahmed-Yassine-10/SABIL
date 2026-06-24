"""Multi-provider LLM wrapper. Entirely failure-safe.

Primary provider is Google Gemini; **Groq is the automatic failover** used when Gemini is
absent, errors, or hits its quota (the free Gemini tier is ~20 req/day). If neither provider
is configured or both fail, the functions return None and the deterministic engine carries the
demo unaided — nothing in the product hard-depends on an LLM.

Resolution order per call: Gemini → Groq → None.
"""

import json
import logging
import time
from functools import lru_cache
from typing import Any

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from app.config import get_settings

logger = logging.getLogger("sabil.llm")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def _is_transient(exc: BaseException) -> bool:
    """Retry only on genuinely transient errors. A quota / 429 won't clear by retrying —
    fail fast so we flip to the other provider (or the deterministic path) immediately."""
    s = str(exc).lower()
    return not any(tok in s for tok in ("429", "resource_exhausted", "quota", "rate limit", "rate_limit"))


# --- Gemini -------------------------------------------------------------------------

@lru_cache
def _client():
    settings = get_settings()
    if not settings.gemini_enabled:
        return None
    try:
        from google import genai

        return genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as exc:  # pragma: no cover - import/initialise guard
        logger.warning("Gemini client unavailable: %s", exc)
        return None


def gemini_available() -> bool:
    return _client() is not None


@retry(retry=retry_if_exception(_is_transient), stop=stop_after_attempt(2),
       wait=wait_exponential(multiplier=0.5, max=4), reraise=True)
def _gemini_generate(prompt: str, *, json_mode: bool = False) -> str:
    client = _client()
    settings = get_settings()
    from google.genai import types

    config = types.GenerateContentConfig(
        response_mime_type="application/json" if json_mode else "text/plain",
        temperature=0.4,
    )
    resp = client.models.generate_content(
        model=settings.GEMINI_MODEL, contents=prompt, config=config
    )
    return resp.text or ""


# --- Groq (OpenAI-compatible REST; failover) ----------------------------------------

def groq_available() -> bool:
    return get_settings().groq_enabled


@retry(retry=retry_if_exception(_is_transient), stop=stop_after_attempt(2),
       wait=wait_exponential(multiplier=0.5, max=4), reraise=True)
def _groq_generate(prompt: str, *, json_mode: bool = False) -> str:
    import httpx

    settings = get_settings()
    body: dict[str, Any] = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}"}
    with httpx.Client(timeout=30.0) as http:
        resp = http.post(GROQ_URL, json=body, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    return data["choices"][0]["message"]["content"] or ""


# --- Public API: provider-agnostic, with failover -----------------------------------

def llm_available() -> bool:
    return gemini_available() or groq_available()


def active_provider() -> str | None:
    if gemini_available():
        return "gemini"
    if groq_available():
        return "groq"
    return None


def provider_status() -> dict[str, bool]:
    return {"gemini": gemini_available(), "groq": groq_available()}


# When Gemini reports a quota/429, skip it for a cooldown so we don't waste a round-trip on
# every subsequent call (the free tier resets daily). Groq takes over meanwhile.
_GEMINI_COOLDOWN_S = 300.0
_gemini_blocked_until = 0.0


def _generate(prompt: str, *, json_mode: bool) -> tuple[str | None, str | None]:
    """Try Gemini, then Groq. Returns (text, provider) or (None, None)."""
    global _gemini_blocked_until
    gemini_ready = gemini_available() and time.monotonic() >= _gemini_blocked_until
    if gemini_ready:
        try:
            return _gemini_generate(prompt, json_mode=json_mode).strip(), "gemini"
        except Exception as exc:
            if not _is_transient(exc):  # quota / rate limit → back off Gemini for a while
                _gemini_blocked_until = time.monotonic() + _GEMINI_COOLDOWN_S
                logger.warning("Gemini quota hit; routing to Groq for %.0fs.", _GEMINI_COOLDOWN_S)
            else:
                logger.warning("Gemini generation failed (%s); falling back to Groq.", exc)
    if groq_available():
        try:
            return _groq_generate(prompt, json_mode=json_mode).strip(), "groq"
        except Exception as exc:
            logger.warning("Groq generation failed: %s", exc)
    return None, None


def generate_text(prompt: str) -> str | None:
    text, _ = _generate(prompt, json_mode=False)
    return text


def generate_text_with_provider(prompt: str) -> tuple[str | None, str | None]:
    """Like generate_text but also returns which provider produced the answer."""
    return _generate(prompt, json_mode=False)


def _parse_json(raw: str | None) -> dict[str, Any] | None:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        # tolerate models that wrap JSON in prose / code fences
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(raw[start : end + 1])
            except Exception:
                return None
        return None


def generate_json(prompt: str) -> dict[str, Any] | None:
    raw, _ = _generate(prompt, json_mode=True)
    return _parse_json(raw)


def generate_json_with_provider(prompt: str) -> tuple[dict[str, Any] | None, str | None]:
    raw, provider = _generate(prompt, json_mode=True)
    return _parse_json(raw), provider
