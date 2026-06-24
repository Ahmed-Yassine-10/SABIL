# SABIL — Startup Acceleration & Business Intelligence for Launch

> A founder walks in convinced they're ready to raise. They have no legal entity, no
> validated business model, and two customer conversations. Today, every orientation tool
> in the Tunisian ecosystem will *agree with them* — it answers their questions and reflects
> their self-perception straight back. So they get sent to a financing program they don't
> qualify for, waste months, and never learn what was actually blocking them.

**The problem is not a lack of information. It's that entrepreneurs systematically mis-judge
their own maturity, and no tool tells them otherwise.** Founders over- or under-estimate
where they stand; existing guides, chatbots, and portals answer questions but never *diagnose*.

**SABIL turns self-perception into an evidence-based diagnosis.** It runs an adaptive
interview, classifies the project on a 6-stage maturity scale from collected evidence, and —
crucially — **detects the gap between what the founder believes and what the data shows**,
then names the specific blockers in the way.

This repository implements **Feature 1 — the Adaptive Diagnostic Engine**, **Feature 2 —
Explainable Multi-Dimensional Scoring**, and **Feature 3 — the RAG-Grounded Roadmap**: it
doesn't stop at *what's wrong*, it tells the founder *what to do next* and points them to the
specific, real Tunisian programs that can help — each step traced back to a diagnostic finding
**and** a verifiable source.

---

## What it does

- **Adaptive intake** — a questionnaire that *branches on answers*. An agri-food project gets
  a food-certification probe; a project claiming traction gets pushed for evidence; a pre-idea
  project is spared finance questions. Different profiles → different question paths.
- **Dynamic Diagnostic (LLM)** — the founder writes a short project description; Gemini then
  generates **3–5 project-specific questions** (an investor's questions, not generic ones),
  injected live into the same adaptive flow. Their answers surface as *dynamic insights* in the
  report and feed the synthesis. Fully failure-safe: if the LLM is unavailable, the base intake
  proceeds unchanged.
- **Maturity classification** — assigns one of six stages (Ideation → Market Validation →
  Structuration → Fundraising → Launch Planning → Growth). **Every stage links to the exact
  data points that produced it.**
- **Perception–reality gap detection** — compares the founder's self-assessment to the
  computed stage and flags the specific dimensions causing any divergence.
- **Blocker identification** — ranks the real blockers (financial / legal / market / technical /
  organisational), distinguishing structural gaps from missing information.
- **Confidence, never hidden** — every output shows its confidence and says when a result
  could change as the profile is completed.
- **Contextual memory** — re-entering refines the diagnosis; profiles are versioned.

### Feature 2 — Explainable Multi-Dimensional Scoring

- **Five composite scores** — Market, Commercial Offer, Innovation, Scalability, Green — each
  decomposing into weighted **sub-scores** and **per-criterion contributions** traced to facts.
- **Not an average** — `composite = 0.65·weighted_mean + 0.35·min(fundamental sub-scores)`, so a
  weak fundamental (e.g. no market validation) can't be masked by strong scores elsewhere.
- **Natural-language justification** + **improvement guidance** (the highest-leverage gap and a
  concrete action) for every composite.
- **Anomaly detection** — flags contradictory/unsubstantiated signals (traction claimed with no
  evidence; "scalable" but manual-dependent; innovation claimed with no tech; green claimed with
  no practice; revenue with no model).
- **Score evolution** — deltas vs the previous profile version, recalculated live on any edit.
- **Professional dashboard** — radar of the five composites, expandable decomposition, anomaly
  banners, and improvement actions. Methodology: [`docs/scoring_methodology.md`](docs/scoring_methodology.md).

### Feature 3 — RAG-Grounded Roadmap

- **From diagnosis to action** — the ranked blockers, unmet next-stage floors, and weak
  composite scores become an **ordered, prioritised roadmap** (immediate → short-term → growth).
- **Grounded, not generic** — every step is backed by resources retrieved from a **35-entry,
  hand-verified knowledge base** of the Tunisian ecosystem (APII, Startup Act, BFPME, Flat6Labs,
  216 Capital, INNORPI, CEPEX, microfinance…). Each recommendation traces to a **specific
  diagnostic finding and a real source URL**.
- **Explainable retrieval** — a deterministic ranker blends structured join-key signals
  (blocker / stage / dimension / sector) with lexical overlap; every hit shows *why* it matched
  and a confidence from hard signals. **No API key needed** — Gemini only narrates on top.
- **Documents boost accuracy** — upload a business plan, financials, or certificate; signals are
  extracted (Gemini-assisted, with an offline heuristic fallback) and refine the roadmap, with
  the influence shown explicitly, never hidden.
- **Measured** — hand-labelled **Precision@3 = 87.5%, MRR = 1.00** over a gold query set
  ([`docs/evaluation_report.md`](docs/evaluation_report.md)). Schema & method:
  [`docs/knowledge_base_documentation.md`](docs/knowledge_base_documentation.md). The knowledge
  base ([`data/resources.json`](data/resources.json)) is a **reusable standalone dataset**.

### Feature 4 — AI Co-pilot Assistant

- **Conversational, per project** — the founder asks questions ("comment valider mon marché ?")
  and gets specific advice grounded in their live diagnostic, scores, blockers, and roadmap.
- **Declare progress in natural language** — "j'ai enregistré ma société", "j'ai signé un
  contrat", "j'ai obtenu un financement BFPME". The assistant **extracts structured facts**,
  validates them against the engine's fact catalog (nothing invented), and writes them to the
  same answers ledger the intake uses — so the **score truly recomputes and the roadmap truly
  regenerates**, live.
- **Documents too** — drop a business plan / financials / certificate into the chat; it's
  analysed, facts are extracted and saved, signals refine the roadmap, scores update.
- **Two-provider LLM with automatic failover** — **Gemini → Groq**: when Gemini hits its
  free-tier quota, Groq (`llama-3.3-70b`) seamlessly takes over. Every assistant reply shows
  which model answered. Still fully failure-safe: with no provider, the engine degrades to a
  deterministic acknowledgement and makes no changes.
- **Audit trail** — every turn (advice, applied fact updates, score/stage deltas, provider) is
  persisted as a versioned timeline.

## Design principle: hybrid intelligence

A **deterministic rule engine is the source of truth** for branching and classification — fully
auditable, reproducible, and demo-safe. **The LLM is additive**: it writes the natural-language
synthesis, explains gaps, narrates the roadmap, powers the co-pilot, and breaks ties only at
genuine boundaries — **Gemini first, Groq as automatic failover**. **The system runs and demos
fully without any API key.**

```
intake (branching.py + questions.yaml)
   → facts → scoring.py + taxonomy.yaml → stage + per-dimension evidence
   → gaps.py (self vs computed) + blockers.py (ranked)
   → [Gemini] synthesis / tie-break (optional, failure-safe)
   → persisted ProjectProfile snapshot (contextual memory)
```

The shared `ProjectProfile` (`backend/app/schemas/profile.py`) is the contract Features 2 & 3
reuse without rework.

### Gemini usage & quota

LLM calls are deliberately minimal: **one** question-generation call when the project
description is captured, and **one** synthesis call at `/diagnose` (persisted and reused — the
report read and the live replay never re-call the model). A full diagnostic run therefore costs
~2 successful API calls.

> The free tier of `gemini-2.5-flash` is **20 successful requests/day per project** (it resets
> daily). That's roughly 10 full runs/day — fine for development and demos. For sustained use,
> enable billing on the Google AI project. The system always degrades gracefully to the
> deterministic engine when the quota is hit.

## Tech stack

- **Backend:** Python · FastAPI · SQLAlchemy 2.0 · SQLite · `simpleeval` (safe rule eval) · Gemini (`google-genai`)
- **Frontend:** Vite · React · TypeScript · MUI (with RTL) · react-i18next · TanStack Query
- **Language:** bilingual **French + Arabic** UI, RTL-aware.

## Run it

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cp .env.example .env             # optional: add GEMINI_API_KEY to enable LLM features
uvicorn app.main:app --reload --port 8000
```
API docs at http://localhost:8000/docs · health at `/api/health`.

### Frontend
```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173 (proxies /api to :8000)
```

### Tests & evaluation
```bash
cd backend
.venv\Scripts\python -m pytest -q
```
This runs the branching, gap, and classification tests and **regenerates
[`docs/evaluation_report.md`](docs/evaluation_report.md)** (confusion matrix, accuracy,
macro-F1, scoring-consistency variance).

## Repository layout

```
backend/app/engine/   deterministic core (branching, scoring, gaps, blockers + YAML rules)
backend/app/llm/      Gemini layer (synthesis, tie-break) — failure-safe
backend/app/services/ orchestration (intake, diagnostic, project memory)
backend/app/api/      FastAPI routes (projects, intake, diagnostic, demo/replay)
backend/tests/        test_profiles.json (labelled set) + branching/gap/diagnostic tests
frontend/src/         bilingual SPA (intake loop, diagnostic report, live replay demo)
data/resources.json   knowledge base scaffold (Feature 3) — standalone dataset
docs/                 evaluation report, KB documentation, user feedback
```

## How this maps to the brief

| Acceptance criterion (Feature 1) | Where |
|---|---|
| Adaptive intake is real (3+ distinct sequences) | `engine/branching.py`, `tests/test_branching.py` |
| Classification is traceable to data points | `engine/scoring.py` (Evidence on every dimension) |
| Gap detection (3+ cases incl. memorable persona) | `engine/gaps.py`, `tests/test_gaps.py` |
| Blocker identification + ranking | `engine/blockers.py` + `blockers.yaml` |
| Handles ambiguity / surfaces uncertainty | `scoring.is_uncertain`, UI warning banner |
| Persistent project context | `models/project.py` snapshots, resumed sessions |
| Evaluation protocol on a labelled set | `tests/test_diagnostic.py` → `docs/evaluation_report.md` |
| Bilingual FR/AR | `frontend/src/i18n`, RTL theme, bilingual YAML content |
| Live event-chain demo | `POST /api/demo/replay_change`, `ReplayDemo.tsx` |

### Feature 2 acceptance

| Criterion | Where |
|---|---|
| Five composite scores | `engine/rules/scoring.yaml`, `engine/scores.py` |
| Sub-scores explicit (≥3, visible contributions) | `ScoresDashboard.tsx`, `tests/test_scoring.py` |
| Criteria weights documented | `docs/scoring_methodology.md` |
| Natural-language justification | `scores.py` `_justify` |
| Anomaly detection (≥2 cases) | `scoring.yaml` anomalies, `tests/test_scoring.py` |
| Improvement guidance (highest-leverage gap + action) | `scores.py` `_improvement` |
| Score evolution tracked | snapshot `scores_json` + `delta` |
| Scoring consistency on a test set | `tests/test_scoring.py` → `docs/evaluation_report.md` |
