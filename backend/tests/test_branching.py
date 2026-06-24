"""Acceptance: the adaptive intake produces meaningfully different question sequences
for at least 3 distinct profiles (the spec's 'adaptive intake is real' Must criterion)."""

from tests._helpers import simulate_intake

AGRIFOOD = {"sector": "agrifood", "problem_statement": True, "claims_traction": False}
SAAS_TRACTION = {
    "sector": "saas",
    "problem_statement": True,
    "claims_traction": True,
    "monthly_revenue": 5000,
}
PURE_IDEA = {"sector": "other", "problem_statement": True, "claims_traction": False}


def test_three_profiles_diverge():
    a = simulate_intake(AGRIFOOD)
    b = simulate_intake(SAAS_TRACTION)
    c = simulate_intake(PURE_IDEA)
    assert a != b
    assert b != c
    assert a != c


def test_agrifood_triggers_certification_probe():
    seq = simulate_intake(AGRIFOOD)
    assert "q_food_cert" in seq
    # the food-cert probe is sector-specific and must NOT appear for non-agrifood profiles
    assert "q_food_cert" not in simulate_intake(SAAS_TRACTION)
    assert "q_food_cert" not in simulate_intake(PURE_IDEA)


def test_traction_claim_triggers_evidence_probes():
    seq = simulate_intake(SAAS_TRACTION)
    assert "q_traction_evidence" in seq
    assert "q_paying_customers" in seq
    # a profile that does not claim traction should be spared these probes
    no_traction = simulate_intake(PURE_IDEA)
    assert "q_traction_evidence" not in no_traction
    assert "q_paying_customers" not in no_traction


def test_revenue_followup_only_when_revenue_present():
    # SaaS-with-traction sets monthly_revenue>0 -> revenue-growth follow-up appears
    assert "q_revenue_growing" in simulate_intake(SAAS_TRACTION)
    # pure idea never reaches a revenue follow-up
    assert "q_revenue_growing" not in simulate_intake(PURE_IDEA)
