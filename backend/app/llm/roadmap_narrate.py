"""Optional Gemini narration over a *already-built, grounded* roadmap (Feature 3).

Strictly additive and failure-safe: the deterministic builder produces the steps and the
grounded resources; this only writes a short human overview that ties them together. If
Gemini is unavailable the roadmap simply ships without the narrative — nothing breaks.
The prompt forbids inventing resources: the model may only reference what was retrieved.
"""

import json

from app.llm.client import generate_text
from app.schemas.roadmap import Roadmap

_LANG = {"fr": "français", "ar": "arabe standard moderne"}


def _prompt(roadmap: Roadmap) -> str:
    lang = _LANG.get(roadmap.locale, "français")
    payload = {
        "stage": roadmap.stage,
        "next_stage": roadmap.next_stage,
        "steps": [
            {
                "phase": s.phase,
                "title": s.title,
                "why": s.why,
                "resources": [r.name for r in s.resources],
            }
            for s in roadmap.steps
        ],
        "document_signals": roadmap.document_signals,
    }
    return (
        "Tu es un conseiller en entrepreneuriat pour l'écosystème tunisien. "
        f"Rédige UNIQUEMENT en {lang} un court paragraphe d'introduction (90 mots max) qui "
        "présente la feuille de route ci-dessous de façon motivante et séquentielle "
        "(immédiat → court terme → croissance). "
        "Règles strictes : ne cite QUE des ressources présentes dans les données, "
        "n'invente aucun programme, aucun chiffre, aucune échéance. Ton direct et concret.\n\n"
        f"Feuille de route (JSON):\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def narrate(roadmap: Roadmap) -> Roadmap:
    """Attach an LLM overview if possible; return the roadmap either way."""
    if not roadmap.steps:
        return roadmap
    text = generate_text(_prompt(roadmap))
    if text:
        roadmap.narrative = text
        roadmap.generated_with_llm = True
    return roadmap
