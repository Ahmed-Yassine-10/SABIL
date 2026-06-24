"""Feature 4 — co-pilot assistant. Tests run with both LLM providers disabled (conftest),
so they verify the *failure-safe* deterministic path: an affirmation must still extract facts,
update the score, and regenerate the roadmap with no LLM at all."""

from app.engine import fact_extraction


def test_deterministic_extraction_fr():
    facts = {u["fact"]: u["value"] for u in fact_extraction.extract_facts(
        "J'ai enregistré ma société, défini mon business model et réalisé 12 entretiens clients."
    )}
    assert facts.get("legal_status") == "registered"
    assert facts.get("business_model_defined") is True
    assert facts.get("customer_interviews") == 12


def test_deterministic_extraction_ar():
    facts = {u["fact"]: u["value"] for u in fact_extraction.extract_facts(
        "سجلت شركتي وحددت نموذج العمل"
    )}
    assert facts.get("legal_status") == "registered"
    assert facts.get("business_model_defined") is True


def test_extraction_is_quiet_on_smalltalk():
    assert fact_extraction.extract_facts("Bonjour, comment vas-tu ?") == []


def _make_diagnosed_project(client):
    pid = client.post("/api/projects", json={"name": "T", "locale": "fr"}).json()["id"]
    sid = client.post(f"/api/projects/{pid}/sessions").json()["id"]
    for _ in range(6):
        q = client.get(f"/api/sessions/{sid}/next-question").json()
        if not q:
            break
        opts = q.get("options") or []
        client.post(f"/api/sessions/{sid}/answers",
                    json={"question_id": q["id"], "value": (opts[0]["value"] if opts else 1)})
    return pid, sid


def test_assistant_updates_score_without_llm(client):
    pid, sid = _make_diagnosed_project(client)
    before = client.get(f"/api/sessions/{sid}/diagnostic").json()["scores"]["overall"]

    res = client.post(f"/api/projects/{pid}/assistant/message",
                      json={"message": "J'ai enregistré ma société et défini mon business model."}).json()

    assert res["provider"] is None  # both providers disabled in tests
    applied = {u["fact"] for u in res["applied_updates"]}
    assert "legal_status" in applied and "business_model_defined" in applied
    assert res["updated"] is True

    after = client.get(f"/api/sessions/{sid}/diagnostic").json()["scores"]["overall"]
    assert after > before, "score must rise after the affirmation is saved"

    # roadmap must still build (and reflect the new state)
    rm = client.get(f"/api/sessions/{sid}/roadmap", params={"with_llm": False}).json()
    assert "steps" in rm
