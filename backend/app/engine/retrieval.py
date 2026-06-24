"""Deterministic, explainable retrieval over the Tunisian ecosystem knowledge base
(`data/resources.json`) — the authoritative core of Feature 3's RAG pipeline.

Design principles (mirrors the rest of SABIL):
  * The ranker is rule-based and fully traceable: every retrieved resource carries the
    list of reasons it matched and a per-signal score breakdown. Nothing is a black box.
  * It is failure-safe: it needs no API key and no network. Gemini (in roadmap_narrate.py)
    only *narrates* on top of what this module retrieves — it never decides relevance.
  * The join keys (`target_stages`, `addresses_blockers`, `target_dimensions`) come straight
    from the diagnostic, so each recommendation traces back to a concrete finding AND a
    real, source-verifiable resource.

"Retrieval-augmented" here = structured join-key matching (authoritative) blended with a
lightweight lexical overlap score over the resource text (recall for free-text context,
e.g. a sector or a signal extracted from an uploaded document).
"""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger("sabil.retrieval")

# data/resources.json lives at the repo root: backend/app/engine/retrieval.py -> ../../../../data
_KB_PATH = Path(__file__).resolve().parents[3] / "data" / "resources.json"

# Signal weights (sum is normalised away, so these are relative importances).
W_BLOCKER = 0.42  # addressing a live blocker is the strongest grounding signal
W_STAGE = 0.22  # serving the entrepreneur's current stage
W_DIMENSION = 0.18  # addressing a weak dimension
W_SECTOR = 0.10  # sector fit (an exact sector beats a generic "all")
W_LEXICAL = 0.08  # free-text overlap (sector words, document signals)

_STOPWORDS = {
    # FR
    "le", "la", "les", "un", "une", "des", "de", "du", "et", "ou", "à", "au", "aux", "en",
    "pour", "par", "sur", "dans", "avec", "sans", "ce", "cette", "ces", "son", "sa", "ses",
    "est", "sont", "plus", "votre", "vos", "qui", "que", "the", "and", "for", "with",
    # AR (common particles)
    "في", "من", "على", "إلى", "عن", "مع", "هذا", "هذه", "أو", "و",
}


def _tokenize(text: str) -> set[str]:
    if not text:
        return set()
    toks = re.findall(r"[A-Za-zÀ-ÿ؀-ۿ0-9]{3,}", text.lower())
    return {t for t in toks if t not in _STOPWORDS}


@lru_cache(maxsize=1)
def load_resources() -> list[dict[str, Any]]:
    """Load and lightly normalise the knowledge base. Cached; failure-safe (returns [])."""
    try:
        raw = json.loads(_KB_PATH.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - corrupt/missing KB must not crash the app
        logger.warning("Knowledge base unavailable (%s): retrieval will return nothing.", exc)
        return []

    resources: list[dict[str, Any]] = []
    for r in raw.get("resources", []):
        item = dict(r)
        item.setdefault("target_stages", [])
        item.setdefault("target_dimensions", [])
        item.setdefault("addresses_blockers", [])
        item.setdefault("sectors", ["all"])
        # Precompute the searchable text token set once.
        text = " ".join(
            str(item.get(k, ""))
            for k in ("name", "description", "eligibility", "provider", "type")
        )
        text += " " + " ".join(item.get("sectors", []))
        item["_tokens"] = _tokenize(text)
        resources.append(item)
    return resources


@dataclass
class RetrievalQuery:
    """A retrieval request derived from a diagnostic (or a free-text browse)."""

    stage: int | None = None
    blocker_ids: list[str] = field(default_factory=list)
    weak_dimensions: list[str] = field(default_factory=list)
    sector: str | None = None
    free_text: str = ""

    def query_tokens(self) -> set[str]:
        return _tokenize(self.free_text)


@dataclass
class RetrievedResource:
    resource: dict[str, Any]
    score: float  # 0..1 relevance
    confidence: float  # 0..1 — how much hard signal (vs. weak lexical) drove the match
    reasons: list[str]  # localized, human-readable "why this matched"
    breakdown: dict[str, float]  # per-signal contribution, for auditability

    def public(self, fields: list[str] | None = None) -> dict[str, Any]:
        keep = fields or [
            "id", "name", "type", "provider", "description", "url",
            "target_stages", "target_dimensions", "addresses_blockers",
            "sectors", "eligibility", "language",
        ]
        return {
            "resource": {k: self.resource.get(k) for k in keep},
            "score": round(self.score, 4),
            "confidence": round(self.confidence, 4),
            "reasons": self.reasons,
            "breakdown": {k: round(v, 4) for k, v in self.breakdown.items()},
        }


_DIM_LABELS = {
    "market": {"fr": "marché", "ar": "السوق"},
    "product": {"fr": "produit", "ar": "المنتج"},
    "business_model": {"fr": "modèle économique", "ar": "نموذج العمل"},
    "team_org": {"fr": "équipe / organisation", "ar": "الفريق"},
    "finance_legal": {"fr": "finance / juridique", "ar": "المالية والقانون"},
}


def _stage_signal(resource: dict, stage: int | None) -> tuple[float, str | None]:
    if stage is None or not resource["target_stages"]:
        return 0.0, None
    stages = resource["target_stages"]
    if stage in stages:
        return 1.0, ("stage", stage)
    # adjacent stage = partial credit (a resource for stage 4 still helps at stage 3)
    if any(abs(stage - s) == 1 for s in stages):
        return 0.5, ("stage_adjacent", stage)
    return 0.0, None


def _score_one(resource: dict, q: RetrievalQuery, q_tokens: set[str], locale: str) -> RetrievedResource:
    reasons: list[str] = []
    bd: dict[str, float] = {}
    ar = locale == "ar"

    # --- blocker signal (the strongest grounding) ---
    addressed = [b for b in q.blocker_ids if b in resource["addresses_blockers"]]
    blocker_frac = (len(addressed) / len(q.blocker_ids)) if q.blocker_ids else 0.0
    bd["blocker"] = blocker_frac * W_BLOCKER
    if addressed:
        reasons.append(
            ("يعالج عائقًا نشطًا: " if ar else "Adresse un blocage actif : ") + ", ".join(addressed)
        )

    # --- stage signal ---
    stage_strength, stage_reason = _stage_signal(resource, q.stage)
    bd["stage"] = stage_strength * W_STAGE
    if stage_reason and stage_strength >= 1.0:
        reasons.append((f"مخصّص للمرحلة {q.stage}" if ar else f"Ciblé sur l'étape {q.stage}"))
    elif stage_reason:
        reasons.append((f"مفيد قرب المرحلة {q.stage}" if ar else f"Pertinent autour de l'étape {q.stage}"))

    # --- dimension signal ---
    dim_hits = [d for d in q.weak_dimensions if d in resource["target_dimensions"]]
    dim_frac = (len(dim_hits) / len(q.weak_dimensions)) if q.weak_dimensions else 0.0
    bd["dimension"] = dim_frac * W_DIMENSION
    if dim_hits:
        labels = ", ".join(_DIM_LABELS.get(d, {}).get("ar" if ar else "fr", d) for d in dim_hits)
        reasons.append((f"يقوّي بُعدًا ضعيفًا: {labels}" if ar else f"Renforce une dimension faible : {labels}"))

    # --- sector signal ---
    sectors = resource["sectors"]
    sector_strength = 0.0
    if q.sector and q.sector in sectors:
        sector_strength = 1.0
        reasons.append((f"خاص بقطاع {q.sector}" if ar else f"Spécifique au secteur {q.sector}"))
    elif "all" in sectors:
        sector_strength = 0.35  # general resource — mild positive, never penalised
    bd["sector"] = sector_strength * W_SECTOR

    # --- lexical signal (free-text recall) ---
    lexical = 0.0
    if q_tokens and resource["_tokens"]:
        overlap = q_tokens & resource["_tokens"]
        if overlap:
            # cosine-ish: overlap normalised by sqrt of set sizes
            lexical = len(overlap) / math.sqrt(len(q_tokens) * len(resource["_tokens"]))
            lexical = min(1.0, lexical * 2.0)  # rescale, small sets otherwise stay tiny
    bd["lexical"] = lexical * W_LEXICAL

    score = sum(bd.values())

    # confidence = share of the score coming from *hard* structured signals (not lexical).
    hard = bd["blocker"] + bd["stage"] + bd["dimension"]
    confidence = (hard / score) if score > 0 else 0.0

    return RetrievedResource(
        resource=resource,
        score=score,
        confidence=confidence,
        reasons=reasons,
        breakdown=bd,
    )


def retrieve(q: RetrievalQuery, *, top_k: int = 6, locale: str = "fr", min_score: float = 0.04) -> list[RetrievedResource]:
    """Rank the whole KB against the query and return the top_k above min_score.

    Deterministic and stable: ties break by resource id so output never reorders run-to-run.
    """
    resources = load_resources()
    q_tokens = q.query_tokens()
    scored = [_score_one(r, q, q_tokens, locale) for r in resources]
    scored = [s for s in scored if s.score >= min_score]
    scored.sort(key=lambda s: (-s.score, s.resource.get("id", "")))
    return scored[:top_k]


def reset_cache() -> None:
    """Test/dev helper — drop the cached KB so an edited file is reloaded."""
    load_resources.cache_clear()
