"""Seed demo projects for the presentation.

Creates a project per highlighted persona, replays its answers through a real session
(so the answers ledger + adaptive flow are genuine), and runs the diagnosis — leaving
ready-to-show reports in the database.

Usage:
    python seed_demo.py
"""

import json
from pathlib import Path

from app.db.session import SessionLocal, init_db
from app.engine.questions import fact_to_question, question_by_id
from app.models import Answer
from app.services import diagnostic_service, intake_service, project_service

DEMO_IDS = [
    "p07_overconfident_persona",
    "p08_underconfident",
    "p09_lopsided",
    "p10_agrifood_nocert",
    "p06_growth",
]


def _load_profiles() -> list[dict]:
    path = Path(__file__).parent / "tests" / "test_profiles.json"
    return json.loads(path.read_text(encoding="utf-8"))["profiles"]


def seed() -> None:
    init_db()
    profiles = {p["id"]: p for p in _load_profiles()}
    f2q = fact_to_question()
    qbyid = question_by_id()

    db = SessionLocal()
    try:
        for pid in DEMO_IDS:
            prof = profiles[pid]
            project = project_service.create_project(db, prof["name"], locale="fr")
            session = intake_service.start_session(db, project.id)

            # write the persona's facts directly into the answers ledger
            for fact_key, value in prof["facts"].items():
                qid = f2q.get(fact_key)
                if qid and value is not None:
                    db.add(
                        Answer(
                            session_id=session.id,
                            question_id=qid,
                            fact_key=fact_key,
                            value_json={"value": value},
                        )
                    )
            db.commit()

            out = diagnostic_service.run_and_persist(db, session.id, locale="fr")
            print(
                f"[seeded] {prof['name']!r:50} -> stage {out.classification.stage} "
                f"(self {out.self_declared_stage}), {len(out.gaps)} gaps, "
                f"{len(out.blockers)} blockers"
            )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
