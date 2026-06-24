# SABIL — Pitch Deck

> **SABIL · Startup Acceleration & Business Intelligence for Launch**
> Hackathon AINS 2026 — « L'IA au service de l'entrepreneuriat »
> Public : PNUD / GEWEET · investisseurs · experts IA

---

## Slide 1 — Titre

**SABIL** · *Startup Acceleration & Business Intelligence for Launch*
*De la perception à un diagnostic fondé sur les preuves.*

Le copilote IA qui dit à l'entrepreneur où il en est **vraiment**, ce qui le bloque,
et exactement quoi faire ensuite — relié aux vrais dispositifs de l'écosystème tunisien.

`Diagnostic adaptatif · Scoring explicable · Feuille de route fondée · Copilote IA`

---

## Slide 2 — Le problème (humain, systémique)

Un fondateur entre, convaincu qu'il est **prêt à lever des fonds**. Il n'a pas d'entité
juridique, pas de business model validé, et deux conversations clients.

Aujourd'hui, chaque outil d'orientation de l'écosystème **lui donne raison** : il répond à ses
questions et lui renvoie sa propre perception. Résultat : on l'envoie vers un programme de
financement pour lequel il n'est pas éligible, il perd des mois, et **il n'apprend jamais ce qui
le bloquait réellement.**

> **Le problème n'est pas le manque d'information. C'est que les entrepreneurs évaluent mal
> leur propre maturité — et qu'aucun outil ne le leur dit.**

Sur/sous-estimation systématique de la maturité → mauvaise orientation → ressources gaspillées
par les fondateurs **et** par les programmes d'accompagnement (PNUD, GEWEET, incubateurs).

---

## Slide 3 — La solution

**SABIL transforme l'auto-perception en diagnostic basé sur les preuves.**

1. **Entretien adaptatif** qui se ramifie selon les réponses (pas un formulaire figé).
2. **Classification de maturité** sur 6 étapes, chaque étape **tracée jusqu'aux données** qui l'ont produite.
3. **Détection de l'écart perception ↔ réalité** + identification et hiérarchisation des **blocages**.
4. **Scoring multi-dimensionnel explicable** (5 scores composites décomposés).
5. **Feuille de route fondée** : chaque action reliée à de **vraies ressources** tunisiennes.
6. **Copilote IA** : conseils + journal d'actions en langage naturel → scores et roadmap recalculés en direct.

L'incertitude est **toujours affichée**, jamais cachée.

---

## Slide 4 — Démo (le fil conducteur)

**Persona : « Convaincu d'être prêt à lever ».**

- Auto-évaluation déclarée : **Étape 4 — Levée de fonds**.
- Diagnostic SABIL : **Étape 2** — pas de structure juridique, business model non défini.
- SABIL nomme l'**écart** (« surestimation »), les **blocages prioritaires**, et propose la
  **feuille de route** : APII Guichet Unique → Startup Act → validation marché (PNUD/Mashrou3i).

**Moment fort (live)** : on modifie **une seule réponse** → tout le diagnostic se recalcule
avec **surlignage avant/après** (`/api/demo/replay_change`). Puis, dans le **copilote**, on
écrit *« j'ai enregistré ma société »* → le score grimpe et la roadmap se régénère.

---

## Slide 5 — Ce qui nous différencie (1/2)

- **Chaîne d'événements visible en direct** — éditer une réponse recalcule et **met en évidence**
  ce qui change (avant/après en un seul appel).
- **Un persona mémorable**, pas seulement des cas techniques — l'histoire de l'écart
  perception/réalité.
- **Évaluation rigoureuse** — matrice de confusion, variance de score, **Precision@3 = 87,5 %**
  exportées en tableaux (`docs/evaluation_report.md`), pas un simple chiffre d'accuracy.
- **Base de connaissances réutilisable** — 35 ressources vérifiées, **dataset autonome**
  publiable pour l'écosystème PNUD/GEWEET.

---

## Slide 6 — Ce qui nous différencie (2/2)

- **Incertitude explicite** — chaque résultat affiche sa confiance et prévient quand il
  « pourrait évoluer ».
- **Validation utilisateur réelle** — `docs/user_feedback.md` (test avec une personne réelle).
- **Pitch ancré sur le problème humain** — pas une liste de fonctionnalités.
- **Intelligence hybride** — un moteur de règles **déterministe** est la source de vérité ;
  l'IA est additive. **Tout fonctionne sans clé API.**
- **Bascule IA à deux fournisseurs** — **Gemini → Groq** en secours automatique (quota atteint).

---

## Slide 7 — Comment ça marche (architecture)

```
Entretien adaptatif (branching.py + questions.yaml)
      │  facts (+ questions spécifiques générées par l'IA)
      ▼
Moteur déterministe : scoring.py + taxonomy.yaml
      │  → étape + scores par dimension + preuves
      ├── Écarts (gaps.py) + Blocages (blockers.yaml)
      ├── Scoring F2 (scores.py)  — composite = 0,65·moyenne + 0,35·min(fondamentaux)
      └── Récupération RAG (retrieval.py) → Feuille de route (roadmap.py)
      ▼
IA additive & failure-safe (Gemini → Groq) : synthèse, conseils, narration
```

**Le moteur de règles décide. L'IA raconte.** Auditable, reproductible, démo-safe.

---

## Slide 8 — La preuve : évaluation rigoureuse

| Métrique | Valeur |
|---|---|
| Précision de classification (étape exacte) | **100 %** sur l'ensemble étiqueté |
| Précision à ±1 étape | **100 %** |
| Cohérence de scoring (variance, profils quasi-identiques) | **≈ 0** |
| **Retrieval Precision@3** (feuille de route) | **87,5 %** |
| MRR@5 | **1,00** |

Matrice de confusion 6×6 + variance + Precision@3 → tableaux dans `docs/evaluation_report.md`,
**régénérés automatiquement** par la suite de tests.

---

## Slide 9 — La base de connaissances (atout réutilisable)

**35 ressources réelles et vérifiées** de l'écosystème tunisien — programmes d'appui,
financements, capital-risque & business angels, incubateurs/accélérateurs, démarches
administratives & normes :

`APII · Startup Act / Smart Capital · BFPME · Flat6Labs · 216 Capital · AfricInvest · INNORPI ·
CEPEX · Enda Tamweel · PNUD · GIZ · Mashrou3i · IntilaQ · …`

Schéma propre et documenté (`docs/knowledge_base_documentation.md`) → **publiable de façon
autonome** comme contribution dataset à l'écosystème. Clés de jointure : `target_stages`,
`target_dimensions`, `addresses_blockers` → chaque recommandation **trace** vers un constat
**et** une source vérifiable.

---

## Slide 10 — Le copilote IA

L'entrepreneur **parle en langage naturel** :
> « J'ai signé un contrat avec un distributeur. » · « J'ai obtenu un financement BFPME. »
> « J'ai défini mon business model. » · *(ou téléverse un business plan / des prévisions.)*

Le copilote : **conseille**, **extrait les faits structurés**, les **valide** (aucun fait
inventé), les **enregistre** — puis **recalcule le score** et **régénère la feuille de route**,
en direct. Chaque réponse indique **quel modèle a répondu** (Gemini/Groq).

→ L'orientation devient un **accompagnement continu**, pas un rapport figé.

---

## Slide 11 — Impact

- **Pour l'entrepreneur** : une vérité honnête, des priorités claires, les bonnes portes —
  moins de mois perdus.
- **Pour les programmes (PNUD/GEWEET, incubateurs)** : des candidats mieux orientés, un
  **langage commun** (6 étapes, 5 dimensions), des décisions d'accompagnement fondées sur des preuves.
- **Pour l'écosystème** : un **dataset structuré** des dispositifs tunisiens, réutilisable au-delà de SABIL.

Bilingue **FR / AR** avec **RTL** complet — accessible à tout l'écosystème.

---

## Slide 12 — Pile technique

- **Backend** : Python · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · règles YAML (simpleeval) · pypdf.
- **IA** : **Gemini → Groq** (bascule automatique), JSON structuré, entièrement failure-safe.
- **Frontend** : Vite · React · TypeScript · MUI v5 · react-i18next (FR/AR + RTL) · Recharts · framer-motion.
- **Qualité** : 20 tests automatisés, évaluation auto-générée, mode sombre, design system tokenisé.

4 features livrées de bout en bout : Diagnostic adaptatif · Scoring explicable · Feuille de route RAG · Copilote IA.

---

## Slide 13 — Feuille de route produit

- **Court terme** : étendre la base à 100+ ressources ; embeddings (vector store) sur la couche lexicale.
- **Moyen terme** : tableau de bord pour les programmes d'accompagnement (cohortes, suivi d'étape).
- **Long terme** : RAG juridique approfondi (textes officiels), API ouverte pour incubateurs,
  suivi longitudinal de la progression des fondateurs.

Conçu pour passer à l'échelle : SQLite → Postgres (JSON→JSONB) sans changement de code.

---

## Slide 14 — Conclusion / Demande

**SABIL ne se contente pas de répondre aux questions des entrepreneurs.
Il leur dit la vérité sur leur maturité — et les guide, preuve à l'appui.**

Diagnostic fondé · Scoring explicable · Feuille de route reliée à de vraies ressources ·
Copilote IA qui apprend de chaque action.

**Merci.** — *Démo en direct disponible.*
