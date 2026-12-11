"""Pruebas de persistencia y reconstrucción del estado de competición (Fase 8)."""
from __future__ import annotations

import os
import tempfile
import uuid

import pytest

_DB_PATH = os.path.join(tempfile.gettempdir(), f"adel_recon_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH.replace(os.sep, '/')}"
os.environ.setdefault("LLM_PROVIDER", "mock")

from fastapi.testclient import TestClient  # noqa: E402

from app.db import create_tables, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    init_db(os.environ["DATABASE_URL"])
    create_tables()
    return TestClient(app)


def _create(client, learners, seed=3):
    cohort = client.post(
        "/api/teacher/cohort",
        json={"teacher_id": "tea_r", "name": "Recon", "lo_id": "lo_asteroid_01"},
    ).json()
    groups = client.post(
        f"/api/teacher/cohort/{cohort['cohort_id']}/groups",
        json={"cohort_id": cohort["cohort_id"], "learners": learners, "num_groups": 2, "seed": seed},
    ).json()
    comp = client.post(
        "/api/teacher/competition/start",
        json={
            "cohort_id": cohort["cohort_id"],
            "teacher_id": "tea_r",
            "group_ids": [g["group_id"] for g in groups["groups"]],
            "deadline_minutes": 30,
        },
    ).json()
    return cohort["cohort_id"], groups["groups"], comp["competition_id"]


def test_state_persisted_after_choice(client):
    _, groups, comp_id = _create(client, ["rs1", "rs2", "rs3", "rs4"])
    human = [g for g in groups if not g["is_ai"]][0]
    client.post(
        f"/api/competition/{comp_id}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": human["members"][0],
            "line_id": "data",
            "option_key": "B",
        },
    )
    from app.db import Competition, get_session

    with get_session() as s:
        assert s.get(Competition, comp_id).state_json is not None
        assert s.get(Competition, comp_id).current_round == 0


def test_reconstruction_after_restart(client):
    """Simula un reinicio: nuevo servicio, mismo BD."""
    _, groups, comp_id = _create(client, ["rr1", "rr2", "rr3", "rr4"])
    human = [g for g in groups if not g["is_ai"]][0]
    client.post(
        f"/api/competition/{comp_id}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": human["members"][0],
            "line_id": "data",
            "option_key": "B",
        },
    )
    client.post(
        f"/api/competition/{comp_id}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": human["members"][1],
            "line_id": "data",
            "option_key": "B",
        },
    )

    from app.competition.service import CompetitionService
    from app.evidence_engine.ledger import Ledger

    fresh = CompetitionService(Ledger())
    state = fresh.load_competition(comp_id)
    assert state.status == "active"
    assert state.current_round == 0
    line = state.rounds[-1].lines[human["group_id"]]["data"]
    assert line.winner == "B"
    assert line.votes == {human["members"][0]: "B", human["members"][1]: "B"}


def test_advance_persists_next_round(client):
    _, groups, comp_id = _create(client, ["ra1", "ra2", "ra3", "ra4"])
    client.post(
        f"/api/teacher/competition/{comp_id}/advance",
        json={"teacher_id": "tea_r"},
    )
    from app.db import Competition, get_session

    with get_session() as s:
        comp = s.get(Competition, comp_id)
        assert comp.current_round == 1
        assert comp.state_json["current_round"] == 1
