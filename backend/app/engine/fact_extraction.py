"""Deterministic fact extraction from a free-text statement (FR / AR / EN).

This is the failure-safe backbone of the co-pilot: when the LLM is unavailable (both Gemini
and Groq down or quota-limited) — or when it simply misses an obvious signal — this rule-based
pass still turns declarations like « j'ai enregistré ma société », « 12 entretiens clients »,
« j'ai obtenu un financement » into concrete fact updates. Every proposal is re-validated
against the fact catalog by the caller, so loose matches are coerced or rejected safely.

It is intentionally conservative and keyword-driven (no tense analysis): the assistant is a
place where founders *declare accomplishments*, so a keyword match is a strong signal.
"""

from __future__ import annotations

import re
import unicodedata

# --- normalisation ------------------------------------------------------------------

def _norm(text: str) -> str:
    """Lowercase + strip Latin accents (keeps Arabic intact) for robust matching."""
    text = text.lower()
    out = []
    for ch in unicodedata.normalize("NFD", text):
        if unicodedata.category(ch) == "Mn" and ord(ch) < 0x600:  # Latin combining marks only
            continue
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


# Boolean / categorical triggers: (fact, value) -> list of normalised keyword fragments.
_TRIGGERS: list[tuple[str, object, list[str]]] = [
    ("legal_status", "registered", [
        "enregistre ma societe", "enregistre la societe", "enregistre mon entreprise",
        "immatricul", "registre de commerce", "registre national", " rne", "patente",
        "matricule fiscal", "societe creee", "cree ma societe", "cree mon entreprise",
        "constitue ma societe", "entreprise enregistree", "societe enregistree",
        "سجلت شركتي", "السجل التجاري", "انشات شركة", "اسست شركة", "سجلت الشركة",
    ]),
    ("legal_status", "in_progress", [
        "en cours d'enregistrement", "en cours d'immatriculation", "en cours de creation",
        "creation en cours", "demarche d'enregistrement", "بصدد التسجيل", "قيد التسجيل",
    ]),
    ("business_model_defined", True, [
        "business model", "modele economique", "modele d'affaires", "modele de revenus",
        "modele de revenu", "business modele", "نموذج العمل", "نموذج الاعمال", "النموذج الاقتصادي",
    ]),
    ("pricing_defined", True, [
        "tarification", "grille tarifaire", "prix defini", "politique de prix", "pricing",
        "j'ai fixe les prix", "fixe mes tarifs", "التسعير", "حددت الاسعار",
    ]),
    ("has_financials", True, [
        "previsions financieres", "projections financieres", "business plan", "compte de resultat",
        "etats financiers", "plan financier", "bilan previsionnel", "modele financier",
        "j'ai obtenu un financement", "obtenu un financement", "j'ai eu un financement",
        "j'ai leve des fonds", "leve des fonds", "financement obtenu", "decroche un financement",
        "توقعات مالية", "بيزنس بلان", "مخطط مالي", "حصلت على تمويل", "تحصلت على تمويل",
    ]),
    ("has_pitch_deck", True, [
        "pitch deck", "presentation investisseur", "j'ai un deck", "prepare mon deck", "ملف العرض",
    ]),
    ("seeking_funding", True, [
        "je cherche un financement", "recherche de financement", "lever des fonds",
        "levee de fonds", "recherche d'investisseurs", "cherche des investisseurs",
        "ابحث عن تمويل", "جمع التمويل", "ابحث عن مستثمر",
    ]),
    ("gtm_plan", True, [
        "go-to-market", "go to market", "plan de lancement", "strategie de lancement",
        "strategie de mise sur le marche", "plan gtm", "خطة الاطلاق", "استراتيجية التسويق",
    ]),
    ("problem_statement", True, [
        "j'ai formule le probleme", "probleme clairement defini", "j'ai defini le probleme",
        "صغت المشكلة", "حددت المشكلة",
    ]),
    ("target_segment_defined", True, [
        "segment cible", "clients cibles", "client cible", "persona", "marche cible defini",
        "الشريحة المستهدفة", "العملاء المستهدفون",
    ]),
    ("claims_traction", True, [
        "j'ai de la traction", "traction commerciale", "premiers clients", "premieres ventes",
        "j'ai signe un contrat", "signe un contrat", "signe des contrats", "decroche un client",
        "وقعت عقد", "وقعت عقدا", "اول عملاء", "اول مبيعات",
    ]),
    ("has_food_cert", True, [
        "agrement sanitaire", "certification alimentaire", "certificat sanitaire", "haccp",
        "agrement agroalimentaire", "الترخيص الصحي", "شهادة صحية",
    ]),
    ("revenue_growing", True, [
        "revenus en croissance", "chiffre d'affaires en hausse", "ca en croissance",
        "croissance du chiffre", "ventes en hausse", "الايرادات في نمو", "المبيعات في ارتفاع",
    ]),
    ("circular_economy", True, [
        "economie circulaire", "recyclage", "reutilisation", "الاقتصاد الدائري", "اعادة التدوير",
    ]),
    ("sdg_alignment", True, [
        "objectifs de developpement durable", " odd", "developpement durable", " sdg",
        "اهداف التنمية المستدامة",
    ]),
    ("mvp_status", "mvp", [
        "j'ai un mvp", "produit minimum viable", "mon mvp", "lance le mvp", "mvp pret",
        "نسخة اولية قابلة", "منتج اولي",
    ]),
    ("mvp_status", "prototype", [
        "j'ai un prototype", "mon prototype", "prototype pret", "نموذج اولي",
    ]),
    ("mvp_status", "launched_pilot", [
        "pilote lance", "lance un pilote", "phase pilote", "اطلقت تجربة", "مرحلة تجريبية",
    ]),
]

# Numeric extractors: fact -> list of regex patterns capturing a number (group 1 or 2).
_NUMERIC: list[tuple[str, list[str]]] = [
    ("customer_interviews", [
        r"(\d+)\s+entretiens?", r"(\d+)\s+interviews?", r"interroge\s+(\d+)\s+client",
        r"(\d+)\s+مقابل", r"(\d+)\s+entretiens?\s+clients?",
    ]),
    ("paying_customers", [
        r"(\d+)\s+clients?\s+payants?", r"(\d+)\s+clients?\s+qui\s+paient", r"(\d+)\s+عميل\s+يدفع",
    ]),
    ("monthly_revenue", [
        r"(\d+)\s*(?:dinars?|dt|tnd)\s*(?:par|/)\s*mois", r"ca\s+mensuel\s+de\s+(\d+)",
        r"revenus?\s+(?:de\s+)?(\d+)\s*(?:dinars?|dt|tnd)?\s*(?:par|/)\s*mois",
        r"(\d+)\s+dinars?\s+mensuel",
    ]),
    ("cofounders", [r"(\d+)\s+cofondateurs?", r"(\d+)\s+co-?fondateurs?", r"(\d+)\s+associes?", r"(\d+)\s+شريك"]),
    ("team_size", [r"equipe\s+de\s+(\d+)", r"(\d+)\s+personnes?\s+dans\s+l'equipe", r"nous\s+sommes\s+(\d+)", r"فريق\s+من\s+(\d+)"]),
]


def extract_facts(message: str) -> list[dict]:
    """Return a list of {fact, value, note} proposals from the message (may be empty)."""
    norm = _norm(message)
    seen: set[str] = set()
    out: list[dict] = []

    for fact, value, fragments in _TRIGGERS:
        if fact in seen:
            continue
        if any(frag in norm for frag in fragments):
            out.append({"fact": fact, "value": value, "note": "détecté (analyse déterministe)"})
            seen.add(fact)

    for fact, patterns in _NUMERIC:
        if fact in seen:
            continue
        for pat in patterns:
            m = re.search(pat, norm)
            if m:
                try:
                    out.append({"fact": fact, "value": int(m.group(1)), "note": "valeur détectée"})
                    seen.add(fact)
                except (ValueError, IndexError):
                    pass
                break

    return out
