"""Acceptance: perception/reality gap detection works on >= 3 cases, including the
memorable persona, each with the correct flagged dimension(s)."""

import json
from pathlib import Path

from tests._helpers import diagnose_facts

PROFILES = json.loads((Path(__file__).parent / "test_profiles.json").read_text(encoding="utf-8"))[
    "profiles"
]


def _by_id(pid: str) -> dict:
    return next(p for p in PROFILES if p["id"] == pid)


def test_overconfident_memorable_persona():
    p = _by_id("p07_overconfident_persona")
    out = diagnose_facts(p["facts"])
    overall = next(g for g in out.gaps if g.dimension == "overall")
    assert overall.direction == "overestimation"
    assert out.self_declared_stage - out.classification.stage >= 2
    flagged = {g.dimension for g in out.gaps}
    for dim in p["expected_gap"]["must_flag_dimensions"]:
        assert dim in flagged
    # the explanation must read as a sentence, not a bare field diff
    assert len(overall.explanation) > 30


def test_underconfident():
    p = _by_id("p08_underconfident")
    out = diagnose_facts(p["facts"])
    overall = next(g for g in out.gaps if g.dimension == "overall")
    assert overall.direction == "underestimation"
    assert out.classification.stage > out.self_declared_stage


def test_lopsided_divergence_isolated_to_market():
    p = _by_id("p09_lopsided")
    out = diagnose_facts(p["facts"])
    assert any(g.direction == "overestimation" for g in out.gaps)
    dim_gaps = {g.dimension for g in out.gaps if g.dimension != "overall"}
    assert dim_gaps == {"market"}


def test_aligned_profile_has_no_overall_gap():
    # a profile whose self-assessment matches the diagnosis should surface no gap
    p = _by_id("p03_structuration")
    out = diagnose_facts(p["facts"])
    assert out.self_declared_stage == out.classification.stage
    assert not any(g.dimension == "overall" for g in out.gaps)
