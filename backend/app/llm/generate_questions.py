"""Dynamic Diagnostic: Gemini generates 3-5 project-specific intake questions from the
declared sector + project description.

These are ADDITIVE and qualitative — they enrich the profile and the synthesis, but the
deterministic rule engine remains the authoritative source for stage classification. If
Gemini is unavailable or returns nothing usable, generation yields [] and the base intake
proceeds unchanged.
"""

import json
import logging

from app.llm.client import generate_json
from app.schemas.common import DIMENSIONS

logger = logging.getLogger("sabil.llm")

_ALLOWED_TYPES = {"bool", "single_choice", "number", "text"}


def _prompt(sector: str, description: str) -> str:
    return (
        "Tu es un analyste expert de l'écosystème entrepreneurial tunisien. "
        "À partir du SECTEUR et de la DESCRIPTION d'un projet, génère 3 à 5 questions de "
        "diagnostic TRÈS spécifiques à ce projet — celles qu'un investisseur ou un mentor "
        "poserait pour révéler les risques et la maturité réelle. Évite les questions "
        "génériques déjà couvertes (nombre d'entretiens, statut juridique, taille d'équipe). "
        "Chaque question doit être bilingue (français + arabe). "
        "Réponds en JSON STRICT: un objet avec la clé \"questions\", une liste d'objets ayant: "
        '"text_fr", "text_ar", "type" (parmi: bool, single_choice, number, text), '
        '"dimension" (parmi: market, product, business_model, team_org, finance_legal), '
        '"rationale_fr", "rationale_ar", et pour type single_choice une liste "options" '
        'd\'objets {"value", "label_fr", "label_ar"}.\n\n'
        f"SECTEUR: {sector}\nDESCRIPTION: {description}\n"
    )


def generate_questions(sector: str, description: str, locale: str = "fr") -> list[dict]:
    if not sector or not description:
        return []
    data = generate_json(_prompt(sector, description))
    if not data:
        return []

    raw = data.get("questions") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        return []

    out: list[dict] = []
    for i, item in enumerate(raw[:5], start=1):
        if not isinstance(item, dict):
            continue
        qtype = item.get("type", "text")
        if qtype not in _ALLOWED_TYPES:
            qtype = "text"
        dimension = item.get("dimension", "market")
        if dimension not in DIMENSIONS:
            dimension = "market"
        text_fr = (item.get("text_fr") or "").strip()
        text_ar = (item.get("text_ar") or item.get("text_fr") or "").strip()
        if not text_fr:
            continue

        q: dict = {
            "id": f"gen_{i}",
            "fact": f"gen_{i}",
            "dimension": dimension,
            "type": qtype,
            "phase": 3,  # asked after the base profile is established
            "weight": 64 - i,  # preserve generation order
            "ask_if": "",
            "generated": True,
            "text": {"fr": text_fr, "ar": text_ar},
            "rationale": {
                "fr": (item.get("rationale_fr") or "").strip(),
                "ar": (item.get("rationale_ar") or item.get("rationale_fr") or "").strip(),
            },
        }
        if qtype == "single_choice":
            opts = []
            for o in item.get("options", []) or []:
                if not isinstance(o, dict):
                    continue
                val = str(o.get("value", "")).strip()
                lf = (o.get("label_fr") or val).strip()
                la = (o.get("label_ar") or lf).strip()
                if val:
                    opts.append({"value": val, "label": {"fr": lf, "ar": la}})
            if len(opts) < 2:
                q["type"] = "text"  # degrade gracefully if options are unusable
            else:
                q["options"] = opts
        out.append(q)

    logger.info("Generated %d dynamic questions for sector=%s", len(out), sector)
    return out
