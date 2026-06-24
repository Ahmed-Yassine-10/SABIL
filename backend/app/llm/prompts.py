"""Prompt templates. All instruct the model to answer ONLY in the requested language."""

import json

_LANG = {"fr": "français", "ar": "arabe (arabe standard moderne)"}


def synthesis_prompt(payload: dict, locale: str) -> str:
    lang = _LANG.get(locale, "français")
    return (
        "Tu es un conseiller en entrepreneuriat pour l'écosystème tunisien. "
        f"Rédige une synthèse diagnostique claire et actionnable, UNIQUEMENT en {lang}. "
        "Ne fabrique aucun fait : appuie-toi exclusivement sur les données fournies. "
        "Structure: (1) où en est le projet et pourquoi, (2) l'écart de perception s'il existe, "
        "(3) les 2-3 blocages prioritaires. 150 mots maximum, ton direct et bienveillant.\n\n"
        f"Données (JSON):\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def classify_tiebreak_prompt(payload: dict, candidates: list[int], locale: str) -> str:
    return (
        "Tu es un classificateur de maturité de projet entrepreneurial. "
        "Le moteur déterministe hésite entre plusieurs étapes. "
        f"Choisis l'étape la plus probable parmi {candidates}, en te basant UNIQUEMENT "
        "sur les données fournies. Réponds en JSON strict avec les clés: "
        '"stage" (entier), "rationale" (chaîne courte), "cited_fields" (liste de clés de faits).\n\n'
        f"Données (JSON):\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
