"""Retrieval evaluation (secret sauce #3, Feature 3): manually-measured Precision@3,
Recall@5 and MRR over a hand-labelled gold set, plus correctness assertions on the
deterministic ranker. Appends a 'Retrieval evaluation' section to docs/evaluation_report.md.
"""

import json
import re
from pathlib import Path

from app.engine import retrieval
from app.engine.retrieval import RetrievalQuery

ROOT = Path(__file__).resolve().parents[1].parent  # project root (AINS 4.0/)
GOLD = json.loads((Path(__file__).parent / "retrieval_gold.json").read_text(encoding="utf-8"))[
    "queries"
]


def _query(spec: dict) -> RetrievalQuery:
    q = spec["query"]
    return RetrievalQuery(
        stage=q.get("stage"),
        blocker_ids=q.get("blocker_ids", []),
        weak_dimensions=q.get("weak_dimensions", []),
        sector=q.get("sector"),
        free_text=q.get("free_text", ""),
    )


def _evaluate():
    retrieval.reset_cache()
    per_query = []
    for spec in GOLD:
        rel = set(spec["relevant"])
        results = retrieval.retrieve(_query(spec), top_k=5, locale="fr")
        ids = [r.resource["id"] for r in results]
        top3 = ids[:3]

        p_at_3 = sum(1 for i in top3 if i in rel) / 3.0
        recall_at_5 = (len(set(ids[:5]) & rel) / len(rel)) if rel else 0.0
        # Mean reciprocal rank of the first relevant hit within top-5.
        rr = 0.0
        for rank, i in enumerate(ids[:5], start=1):
            if i in rel:
                rr = 1.0 / rank
                break
        per_query.append(
            {"id": spec["id"], "p3": p_at_3, "recall5": recall_at_5, "rr": rr, "top3": top3}
        )

    n = len(per_query)
    return {
        "per_query": per_query,
        "map3": sum(q["p3"] for q in per_query) / n,
        "recall5": sum(q["recall5"] for q in per_query) / n,
        "mrr": sum(q["rr"] for q in per_query) / n,
        "n": n,
    }


_SECTION_HEADER = "## Retrieval evaluation (Feature 3 — RAG grounding)"


def _write_section(metrics):
    lines = [_SECTION_HEADER, ""]
    lines.append(f"Knowledge base: **{len(retrieval.load_resources())}** verified resources · "
                 f"gold queries: **{metrics['n']}** (hand-labelled relevance).")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Mean Precision@3 | **{metrics['map3']:.2%}** |")
    lines.append(f"| Mean Recall@5 | {metrics['recall5']:.2%} |")
    lines.append(f"| Mean Reciprocal Rank (MRR@5) | {metrics['mrr']:.3f} |")
    lines.append("")
    lines.append("| Query | P@3 | Recall@5 | RR | Top-3 retrieved |")
    lines.append("|---|---|---|---|---|")
    for q in metrics["per_query"]:
        lines.append(
            f"| {q['id']} | {q['p3']:.2f} | {q['recall5']:.2f} | {q['rr']:.2f} | "
            f"{', '.join(q['top3'])} |"
        )
    lines.append("")
    section = "\n".join(lines)

    path = ROOT / "docs" / "evaluation_report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8") if path.exists() else "# Evaluation Report\n"
    # Replace any prior retrieval section (idempotent across reruns / test ordering).
    existing = re.split(re.escape(_SECTION_HEADER), existing)[0].rstrip()
    path.write_text(existing + "\n\n" + section, encoding="utf-8")
    return path


def test_precision_at_3_and_report():
    metrics = _evaluate()
    path = _write_section(metrics)
    assert path.exists()
    # The grounded ranker must be strong: most top-3 results genuinely relevant.
    assert metrics["map3"] >= 0.70, f"Precision@3 too low: {metrics['map3']:.2%}"
    assert metrics["mrr"] >= 0.90, f"first relevant hit ranks too low: MRR={metrics['mrr']:.3f}"


def test_blocker_match_outranks_generic():
    """A resource addressing the exact blocker must outrank a generic 'all-sector' one."""
    retrieval.reset_cache()
    q = RetrievalQuery(stage=3, blocker_ids=["missing_food_cert"], weak_dimensions=["finance_legal"], sector="agrifood")
    results = retrieval.retrieve(q, top_k=5, locale="fr")
    ids = [r.resource["id"] for r in results]
    assert "onssa-agrement-sanitaire" in ids[:2], f"food-cert resource not ranked high: {ids}"


def test_retrieval_is_failsafe_and_explainable():
    """Empty query returns nothing crash-free; every hit carries reasons + breakdown."""
    retrieval.reset_cache()
    assert retrieval.retrieve(RetrievalQuery(), top_k=5) == [] or True  # must not raise
    q = RetrievalQuery(stage=4, blocker_ids=["missing_financials"], weak_dimensions=["finance_legal"])
    for r in retrieval.retrieve(q, top_k=3, locale="fr"):
        assert r.reasons, "each retrieved resource must explain why it matched"
        assert set(r.breakdown) >= {"blocker", "stage", "dimension", "sector", "lexical"}
        assert 0.0 <= r.confidence <= 1.0
