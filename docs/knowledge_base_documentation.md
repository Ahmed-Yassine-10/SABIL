# Knowledge Base Documentation

The knowledge base (`data/resources.json`) is a structured catalogue of **real** resources
from the Tunisian entrepreneurial ecosystem. It is designed as a **standalone, reusable
dataset** — publishable independently of this codebase as a contribution to the
PNUD/GEWEET ecosystem (secret sauce #4) — and as the retrieval corpus for **Feature 3
(RAG-grounded roadmap)**.

> Feature 1 (the Adaptive Diagnostic Engine) does **not** depend on this file. It is
> scaffolded now so the schema is final and Feature 3 plugs in without rework.

## Why a custom dataset

No single clean dataset of Tunisian support programs, financing devices, and administrative
procedures exists. Building one — structured, typed, and source-verifiable — is core work,
not enrichment. Each record is hand-verified against an official source.

## Schema

Each entry in `resources[]` follows the contract documented inline under `field_reference`:

| Field | Purpose |
|---|---|
| `id` | stable kebab-case identifier |
| `name` | official program / resource name |
| `type` | `support_program` \| `financing` \| `administrative` \| `guide_standard` \| `ecosystem_actor` |
| `provider` | sponsoring organisation |
| `description` | factual 1–3 sentence summary |
| `target_stages` | maturity stages (1–6) the resource serves — **join key** with the diagnostic stage |
| `target_dimensions` | dimensions addressed (`market`/`product`/`business_model`/`team_org`/`finance_legal`) |
| `addresses_blockers` | blocker ids (see `backend/app/engine/rules/blockers.yaml`) this resource helps clear |
| `sectors` | applicable sectors or `["all"]` |
| `eligibility` | summarised eligibility criteria |
| `url` | verifiable source |
| `source_type` | `official_site` \| `pdf` \| `manual_entry` |
| `language` | resource language(s) |
| `last_verified` | verification date (YYYY-MM-DD) |

## Cross-module integration (the seam to Features 2 & 3)

The two fields `target_stages` and `addresses_blockers` are deliberate join keys:

- A **diagnostic gap or blocker** emitted by Feature 1 (e.g. `no_legal_structure`,
  `missing_food_cert`) maps directly to resources whose `addresses_blockers` contains that id.
- A **low sub-score** on a dimension maps to resources whose `target_dimensions` include it.
- The **classified stage** filters resources by `target_stages`.

This is what makes recommendations *grounded and personalised* rather than generic: every
recommended resource will trace back to a specific diagnostic finding **and** a real source.

## Coverage (current)

**35 verified resources** spanning support programs (APII, Startup Act / Smart Capital,
ANPE, PNUD, GIZ, Mashrou3i/UNIDO, INNOV'i), financing (BFPME, BTS, AFD, IFC, BIAT,
microfinance Enda Tamweel), venture capital and angels (216 Capital, AfricInvest, Impact
Partner, ATIC, Carthage Business Angels), incubators/accelerators (Flat6Labs, Wiki Start Up,
IntilaQ, Elgazala, Réseau Entreprendre), administrative & standards (Guichet Unique, INNORPI
trademarks/standards, agrément sanitaire agroalimentaire, CEPEX export, TIA, FIPA), and
guide/standard references. Spread across all 6 maturity stages and all 5 dimensions, with
every blocker id covered by at least one resource.

## Retrieval — Feature 3 (built)

Retrieval is implemented in [`backend/app/engine/retrieval.py`](../backend/app/engine/retrieval.py)
as a **deterministic, explainable ranker** — the authoritative core of the RAG pipeline:

1. A `RetrievalQuery` is derived from the diagnostic: `(stage, blocker_ids, weak_dimensions,
   sector, free_text)`.
2. Each resource is scored by a weighted blend of **structured join-key signals** (blocker
   match 0.42, stage 0.22, dimension 0.18, sector 0.10) plus a **lightweight lexical overlap**
   (0.08) over the resource text — recall for free-text context such as a sector cue or a
   signal extracted from an uploaded document.
3. Every hit carries the **reasons** it matched and a per-signal **breakdown**, and a
   `confidence` = share of the score from hard structured signals (auditable, never a black box).
4. The ranker needs **no API key and no network** — Gemini only *narrates* on top of what is
   retrieved (see [`llm/roadmap_narrate.py`](../backend/app/llm/roadmap_narrate.py)); it never
   decides relevance.

Retrieval quality is measured by a hand-labelled **Precision@3 / Recall@5 / MRR** gold set
([`backend/tests/retrieval_gold.json`](../backend/tests/retrieval_gold.json) →
[`docs/evaluation_report.md`](evaluation_report.md), secret sauce #3).

### Document ingestion

[`backend/app/engine/documents.py`](../backend/app/engine/documents.py) turns an uploaded file
(PDF via `pypdf`, or text) into lightweight **signals** (e.g. `business_plan`,
`financial_projections`, `sector:agrifood`) — Gemini-assisted with a deterministic
keyword-heuristic fallback. Those signals feed the retrieval free-text channel and refine the
roadmap, and are surfaced in the UI so the influence is never hidden.

### Future scaling

Swap the lexical channel for embedded descriptions in a vector store (Chroma/FAISS or pgvector)
without touching the structured-signal layer or the public retrieval contract.
