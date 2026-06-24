"""The AI co-pilot's reasoning layer (Feature 4).

Given the user's message and the live diagnostic context, it returns BOTH:
  * `reply`  — specific, grounded advice in the user's language, and
  * `fact_updates` — structured changes extracted from statements like
    "j'ai enregistré ma société" / "j'ai eu un financement BFPME" / "j'ai signé 3 contrats",
    expressed ONLY with real engine facts (validated downstream against the fact catalog).

Provider-agnostic (Gemini → Groq failover) and failure-safe: with no LLM it degrades to a
deterministic acknowledgement and makes no fact changes.
"""

from __future__ import annotations

import json
from typing import Any

from app.engine import fact_catalog
from app.llm.client import generate_json_with_provider

_LANG = {"fr": "français", "ar": "arabe standard moderne"}


def _system(locale: str, context: dict, history: list[dict]) -> str:
    lang = _LANG.get(locale, "français")
    facts_doc = fact_catalog.describe_for_prompt()
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])
    return (
        "Tu es le co-pilote IA de SABIL, conseiller en entrepreneuriat pour l'écosystème "
        f"tunisien. Tu réponds TOUJOURS en {lang}, de façon concrète, bienveillante et "
        "actionnable (pas de généralités creuses).\n\n"
        "Tu as DEUX rôles à chaque message :\n"
        "1) CONSEIL : répondre précisément à la question ou à la situation de l'entrepreneur, "
        "en t'appuyant sur le diagnostic fourni (étape, scores, blocages, feuille de route).\n"
        "2) MISE À JOUR : si le message décrit une action accomplie ou un changement réel "
        "(ex: « j'ai enregistré ma société », « j'ai signé un contrat », « j'ai levé des fonds », "
        "« j'ai défini mon business model »), traduis-le en mises à jour de faits parmi la liste "
        "AUTORISÉE ci-dessous — et UNIQUEMENT celle-ci. N'invente jamais de fait ni de valeur. "
        "Si une action n'a pas de fait correspondant, ne la mets pas dans fact_updates : "
        "ajoute-la plutôt à logged_actions (journal).\n\n"
        f"FAITS AUTORISÉS (clé, type/valeurs, libellé):\n{facts_doc}\n\n"
        f"CONTEXTE DIAGNOSTIC (JSON):\n{json.dumps(context, ensure_ascii=False)}\n\n"
        f"CONVERSATION RÉCENTE:\n{convo or '(début)'}\n\n"
        "Réponds en JSON STRICT avec EXACTEMENT ces clés :\n"
        '{\n'
        '  "reply": "ta réponse de conseil (string)",\n'
        '  "intent": "advice" | "log_action" | "mixed",\n'
        '  "fact_updates": [ {"fact": "<clé autorisée>", "value": <valeur>, "note": "courte justification"} ],\n'
        '  "logged_actions": ["action enregistrée sans fait correspondant", ...]\n'
        "}\n"
        "fact_updates et logged_actions peuvent être des listes vides."
    )


def converse(
    message: str, locale: str, context: dict, history: list[dict]
) -> dict[str, Any]:
    """Return {reply, intent, fact_updates, logged_actions, provider}. Always succeeds."""
    prompt = _system(locale, context, history) + f"\n\nMESSAGE DE L'ENTREPRENEUR:\n{message}"
    data, provider = generate_json_with_provider(prompt)

    if not data or not isinstance(data, dict):
        return {
            "reply": _fallback_reply(locale),
            "intent": "advice",
            "fact_updates": [],
            "logged_actions": [],
            "provider": None,
        }

    fact_updates = data.get("fact_updates") or []
    if not isinstance(fact_updates, list):
        fact_updates = []
    logged = data.get("logged_actions") or []
    if not isinstance(logged, list):
        logged = []

    return {
        "reply": str(data.get("reply") or _fallback_reply(locale)),
        "intent": data.get("intent") or "advice",
        "fact_updates": [u for u in fact_updates if isinstance(u, dict) and u.get("fact")],
        "logged_actions": [str(a) for a in logged if a],
        "provider": provider,
    }


def _fallback_reply(locale: str) -> str:
    if locale == "ar":
        return (
            "تم تسجيل رسالتك. خدمة المساعد الذكي غير متاحة مؤقتًا، لكن يمكنك مواصلة تحديث "
            "بياناتك وستُحدَّث الدرجات وخارطة الطريق تلقائيًا."
        )
    return (
        "Message bien reçu. L'assistant IA est momentanément indisponible, mais vous pouvez "
        "continuer à mettre à jour vos données : vos scores et votre feuille de route se "
        "recalculent automatiquement."
    )
