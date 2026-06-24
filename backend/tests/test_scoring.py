"""Feature 2 acceptance tests: five composite scores, explicit weighted decomposition,
natural-language justification, anomaly detection, improvement guidance, score evolution,
and scoring consistency on near-identical profiles (appended to the evaluation report)."""

import json
import statistics
from collections import defaultdict
from pathlib import Path

from app.engine.scores import compute_scoreboard

ROOT = Path(__file__).resolve().parents[1].parent
PROFILES = json.loads((Path(__file__).parent / "test_profiles.json").read_text(encoding="utf-8"))[
    "profiles"
]

EXPECTED_COMPOSITES = {"market", "commercial_offer", "innovation", "scalability", "green"}

# A deliberately contradictory profile (for anomaly detection).
CONTRADICTORY = {
    "sector": "services",
    "manual_dependency": "high",
    "geographic_potential": "international",
    "env_impact": "positive",
    "circular_economy": False,
    "sdg_alignment": False,
    "claims_traction": True,
    "traction_evidence": ["none"],
    "innovation_novelty": "breakthrough",
    "tech_intensity": "none",
    "monthly_revenue": 500,
    "business_model_defined": False,
}

# A strong, coherent profile (no anomalies should fire).
COHERENT = {
    "sector": "saas", "market_size": "large", "competition_level": "low",
    "value_prop_clarity": "high", "innovation_novelty": "breakthrough", "tech_intensity": "high",
    "barrier_to_entry": "high", "manual_dependency": "low", "geographic_potential": "international",
    "env_impact": "positive", "circular_economy": True, "sdg_alignment": True,
    "mvp_status": "scaling", "business_model_defined": True, "pricing_defined": True,
    "monthly_revenue": 8000, "customer_interviews": 40, "paying_customers": 50,
    "target_segment_defined": True, "claims_traction": True, "traction_evidence": ["paying_customers"],
}


def test_five_composites_each_decomposed():
    sb = compute_scoreboard(COHERENT, "fr")
    keys = {c.key for c in sb.composites}
    assert keys == EXPECTED_COMPOSITES
    for c in sb.composites:
        assert len(c.subscores) >= 3, f"{c.key} must have >= 3 sub-scores"
        for s in c.subscores:
            assert s.weight > 0  # weights are explicit
            assert s.criteria, f"{c.key}/{s.key} must expose criteria contributions"
            assert 0 <= s.value <= 100


def test_justification_and_improvement_present():
    sb = compute_scoreboard(CONTRADICTORY, "fr")
    for c in sb.composites:
        assert len(c.justification) > 30  # a real sentence, not a number
        # weak composites must carry concrete improvement guidance
        if c.level == "weak":
            assert c.improvement and len(c.improvement.action) > 20


def test_anomaly_detection_flags_contradictions():
    sb = compute_scoreboard(CONTRADICTORY, "fr")
    ids = {a.id for a in sb.anomalies}
    assert len(ids) >= 2  # acceptance: >= 2 demonstrated cases
    assert "scalable_but_manual" in ids
    assert "innovation_claim_no_tech" in ids


def test_no_false_anomalies_on_coherent_profile():
    sb = compute_scoreboard(COHERENT, "fr")
    assert sb.anomalies == []


def test_non_average_aggregation_penalises_weak_fundamental():
    # strong market_share + revenue, but ZERO customer validation (a fundamental)
    facts = {
        "market_size": "large", "competition_level": "low",
        "business_model_defined": True, "pricing_defined": True, "monthly_revenue": 5000,
        # no interviews / paying / evidence -> customer_validation = 0
    }
    market = compute_scoreboard(facts, "fr").composites[0]
    weighted_mean = sum(s.value * s.weight for s in market.subscores) / sum(
        s.weight for s in market.subscores
    )
    # the weak fundamental must drag the composite well below the plain weighted mean
    assert market.value < weighted_mean - 10
    assert market.level == "weak"


def test_score_evolution_delta():
    before = compute_scoreboard({"tech_intensity": "low"}, "fr").model_dump()
    after = compute_scoreboard({"tech_intensity": "high"}, "fr", previous=before)
    innovation = next(c for c in after.composites if c.key == "innovation")
    assert innovation.delta is not None and innovation.delta > 0
    assert after.overall_delta is not None


def _variance_report():
    groups = defaultdict(list)
    for p in PROFILES:
        if p.get("variance_group"):
            sb = compute_scoreboard(p["facts"], "fr")
            groups[p["variance_group"]].append(sb)
    report = {}
    for g, boards in groups.items():
        # stdev of the overall score and of each composite across the near-identical group
        overalls = [b.overall for b in boards]
        comp_stdevs = []
        for key in EXPECTED_COMPOSITES:
            vals = [next(c.value for c in b.composites if c.key == key) for b in boards]
            comp_stdevs.append(statistics.pstdev(vals) if len(vals) > 1 else 0.0)
        report[g] = {
            "n": len(boards),
            "overall_stdev": round(statistics.pstdev(overalls) if len(overalls) > 1 else 0.0, 4),
            "max_composite_stdev": round(max(comp_stdevs), 4),
        }
    return report


def _append_report(report: dict):
    path = ROOT / "docs" / "evaluation_report.md"
    section = ["\n## Scoring consistency — Feature 2\n"]
    section.append("Standard deviation of composite/overall scores across near-identical profiles.\n")
    section.append("| Group | Profiles | Overall std-dev | Max composite std-dev |")
    section.append("|---|---|---|---|")
    for g, v in report.items():
        section.append(f"| {g} | {v['n']} | {v['overall_stdev']} | {v['max_composite_stdev']} |")
    section.append("")
    block = "\n".join(section)

    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8") if path.exists() else "# Evaluation Report\n"
    marker = "\n## Scoring consistency — Feature 2"
    if marker in existing:
        existing = existing[: existing.index(marker)]
    path.write_text(existing.rstrip() + "\n" + block, encoding="utf-8")


def test_scoring_consistency_and_report():
    report = _variance_report()
    assert report, "expected variance_group profiles in the dataset"
    for g, v in report.items():
        assert v["max_composite_stdev"] < 0.5, f"group {g} scoring inconsistent"
    _append_report(report)
    assert (ROOT / "docs" / "evaluation_report.md").exists()
