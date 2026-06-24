# Scoring Methodology — Feature 2 (Explainable Multi-Dimensional Scoring)

This document defines the criteria, weights, aggregation logic, and justification for the
five composite scores. The model is **fully deterministic and traceable** — every composite
decomposes into weighted sub-scores, and every sub-score into weighted criteria that map to
specific collected facts. The model is authored declaratively in
[`backend/app/engine/rules/scoring.yaml`](../backend/app/engine/rules/scoring.yaml) and
executed by [`backend/app/engine/scores.py`](../backend/app/engine/scores.py).

## The five composite scores

| Composite | Sub-scores (weight) | Fundamental sub-score |
|---|---|---|
| **Market** | Market share (0.34), Customer validation (0.40), Revenue model (0.26) | Market share, Customer validation |
| **Commercial Offer** | Value proposition (0.40), Product maturity (0.35), Offer/need fit (0.25) | Value proposition |
| **Innovation** | Local novelty (0.40), Tech intensity (0.35), Defensibility/barrier (0.25) | Local novelty |
| **Scalability** | Replicability (0.45), Geographic reach (0.30), Automation (0.25) | Replicability |
| **Green** | Environmental impact (0.45), Resource efficiency (0.30), SDG alignment (0.25) | Environmental impact |

Each composite and sub-score is on a **0–100** scale, labelled **weak** (<40),
**moderate** (40–69), or **strong** (≥70).

## Criterion grading

Each criterion produces a fraction in **0..1**, then contributes `weight × fraction` to its
sub-score (normalised over the criteria that have data). Three grading types:

- **`levels`** — an ordinal categorical fact mapped to a fraction. Example (tech intensity):
  `none→0.1, low→0.4, moderate→0.7, high→1.0`.
- **`thresholds`** — a numeric fact mapped to the highest fraction whose threshold it meets.
  Example (customer interviews): `0→0.0, 5→0.4, 10→0.7, 20→1.0`.
- **`when`** — a boolean rule → `1.0` if true else `0.0` (e.g. "business model defined").

**Missing data is not scored as zero.** A criterion whose underlying fact was not answered is
*excluded* from its sub-score and lowers that sub-score's **confidence** instead — so an
incomplete profile produces an honest, lower-confidence score rather than a misleadingly low one.

## Aggregation — explicitly *not* an average

A plain average would let strong scores mask a weak fundamental. Instead, each composite is:

```
composite = α · weighted_mean(sub-scores) + (1 − α) · min(fundamental sub-scores)
```

with **α = 0.65**. The second term pulls the composite toward its weakest *fundamental*
sub-score. Example: a project with brilliant product/innovation but **no market validation**
(a fundamental) cannot post a strong Market score — the `min` term holds it down. The same
formula produces the headline **overall** score from the five composites.

## Explainability outputs

For every composite the engine returns:

- **Decomposition** — each sub-score with its weight, confidence, and the per-criterion
  contributions (value, weight, normalised points, and the evidence facts behind it).
- **Natural-language justification** — a plain-language sentence naming the strongest and
  weakest sub-score and how the weak link affects the composite.
- **Improvement guidance** — the highest-leverage gap, computed as the sub-score maximising
  `weight × (100 − value)`, paired with a concrete suggested action.
- **Score evolution** — a `delta` versus the previous profile version (and an overall delta),
  so recalculation after a profile update is visible.

## Anomaly & inconsistency detection

Independent of the scores, the engine flags contradictory or unsubstantiated signals
(namespace = facts + composite/sub-score values). Current rules:

| Anomaly | Fires when |
|---|---|
| `traction_without_evidence` | Traction claimed but no documented evidence |
| `scalable_but_manual` | Wide deployment ambition while growth depends on intensive manual work |
| `innovation_claim_no_tech` | High novelty claimed but low technological intensity |
| `green_claim_unsubstantiated` | Positive environmental impact claimed with no concrete practice |
| `revenue_without_model` | Revenue generated while the business model is undefined |

## Evaluation

Scoring **consistency** is measured on near-identical profiles (the `variance_group` entries in
`tests/test_profiles.json`): the standard deviation of composite scores within a group must be
near zero. Results are written to [`evaluation_report.md`](evaluation_report.md) by
`tests/test_scoring.py`. Anomaly detection is validated on dedicated contradictory profiles.
