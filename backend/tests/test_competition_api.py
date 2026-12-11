"""Pruebas de los endpoints de competición (Fase 8)."""
from __future__ import annotations

import os
import tempfile
import uuid

import pytest

_DB_PATH = os.path.join(tempfile.gettempdir(), f"adel_comp_{uuid.uuid4().hex}.db")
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


def _create_cohort(client) -> str:
    r = client.post(
        "/api/teacher/cohort",
        json={"teacher_id": "tea_1", "name": "Piloto 2026", "lo_id": "lo_asteroid_01"},
    )
    assert r.status_code == 200
    return r.json()["cohort_id"]


def _assign_groups(client, cohort_id: str) -> dict:
    r = client.post(
        f"/api/teacher/cohort/{cohort_id}/groups",
        json={"cohort_id": cohort_id, "learners": ["s1", "s2", "s3", "s4"], "num_groups": 2, "seed": 42},
    )
    assert r.status_code == 200
    return r.json()


def _start(client, cohort_id, groups, **extra):
    payload = {
        "cohort_id": cohort_id,
        "teacher_id": "tea_1",
        "group_ids": [g["group_id"] for g in groups["groups"]],
    }
    payload.update(extra)
    return client.post("/api/teacher/competition/start", json=payload).json()


def test_create_cohort(client):
    cohort_id = _create_cohort(client)
    assert cohort_id.startswith("coh_")
    r = client.get("/api/teacher/cohorts")
    assert r.status_code == 200
    assert len(r.json()["cohorts"]) == 1


def test_assign_groups(client):
    cohort_id = _create_cohort(client)
    result = _assign_groups(client, cohort_id)
    assert len(result["groups"]) == 3
    assert any(g["is_ai"] for g in result["groups"])


def test_start_and_get_competition(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    comp = _start(client, cohort_id, groups, deadline_minutes=60)
    assert comp["competition_id"].startswith("comp_")
    assert comp["state"]["status"] == "active"

    r2 = client.get(f"/api/competition/{comp['competition_id']}")
    assert r2.status_code == 200
    assert r2.json()["current_round"] == 0


def test_choose_and_majority_flow(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    members = human["members"]
    comp = _start(client, cohort_id, groups)

    r = client.post(
        f"/api/competition/{comp['competition_id']}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": members[0],
            "line_id": "data",
            "option_key": "A",
        },
    )
    assert r.status_code == 200
    assert r.json()["winner"] is None

    r2 = client.post(
        f"/api/competition/{comp['competition_id']}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": members[1],
            "line_id": "data",
            "option_key": "A",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["winner"] == "A"
    assert r2.json()["majority"] is True


def test_advance_stage(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    comp = _start(client, cohort_id, groups)
    r = client.post(
        f"/api/teacher/competition/{comp['competition_id']}/advance",
        json={"teacher_id": "tea_1"},
    )
    assert r.status_code == 200
    assert r.json()["stage_round"] == 1
    assert r.json()["next_round"] is not None


def test_competition_not_found(client):
    r = client.get("/api/competition/comp_noexiste")
    assert r.status_code == 404


def test_learner_competition(client):
    cohort_id = _create_cohort(client)
    learners = ["ls1", "ls2", "ls3", "ls4"]
    groups = client.post(
        f"/api/teacher/cohort/{cohort_id}/groups",
        json={"cohort_id": cohort_id, "learners": learners, "num_groups": 2, "seed": 7},
    ).json()
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    comp = _start(client, cohort_id, groups)
    member = human["members"][0]
    r = client.get(f"/api/learner/{member}/competition")
    assert r.status_code == 200
    assert r.json()["competition_id"] == comp["competition_id"]


def test_current_round_bundle(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    comp = _start(client, cohort_id, groups)
    r = client.get(f"/api/competition/{comp['competition_id']}/round")
    assert r.status_code == 200
    body = r.json()
    assert body["stage_id"] == "travesia"
    assert len(body["lines"]) == 10
    assert all(len(line["options"]) == 3 for line in body["lines"])


def test_stage_rounds_configurable(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    comp = _start(client, cohort_id, groups, stage_rounds={"travesia": 2, "minado": 2, "vuelta": 1})
    assert comp["state"]["stage_rounds"] == {"travesia": 2, "minado": 2, "vuelta": 1}


def test_choose_with_confidence_and_dissent(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    m = human["members"]
    comp = _start(client, cohort_id, groups)

    r = client.post(
        f"/api/competition/{comp['competition_id']}/choose",
        json={
            "group_id": human["group_id"],
            "learner_id": m[0],
            "line_id": "data",
            "option_key": "B",
            "confidence": 0.4,
            "justification": "Barato.",
        },
    )
    assert r.status_code == 200
    assert r.json()["confidence"][m[0]] == 0.4
    assert r.json()["justifications"][m[0]] == "Barato."

    r2 = client.post(
        f"/api/competition/{comp['competition_id']}/dissent",
        json={
            "group_id": human["group_id"],
            "learner_id": m[0],
            "line_id": "data",
            "reason": "Prefería A.",
        },
    )
    assert r2.status_code == 200


def test_predict_unlocks_projection(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    m = human["members"]
    comp = _start(client, cohort_id, groups)
    cid = comp["competition_id"]

    before = client.get(f"/api/competition/{cid}/round?learner_id={m[0]}").json()
    assert before["projection_unlocked"] is False

    for learner in m:
        r = client.post(
            f"/api/competition/{cid}/predict",
            json={
                "group_id": human["group_id"],
                "learner_id": learner,
                "stage_id": "travesia",
                "arrival_round": 8,
                "tons": 120.0,
                "npv": 60.0,
            },
        )
        assert r.status_code == 200

    after = client.get(f"/api/competition/{cid}/round?learner_id={m[0]}").json()
    assert after["projection_unlocked"] is True
    assert after["projection"] is not None
    assert after["role"] == "finanzas"


def test_projection_ranking_debrief_endpoints(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    comp = _start(client, cohort_id, groups)
    cid = comp["competition_id"]

    r = client.get(f"/api/competition/{cid}/projection?group_id={human['group_id']}")
    assert r.status_code == 200
    assert "npv_forecast" in r.json()

    r2 = client.get(f"/api/competition/{cid}/ranking")
    assert r2.status_code == 200
    assert len(r2.json()["ranking"]) == 3

    r3 = client.get(f"/api/competition/{cid}/debrief?group_id={human['group_id']}")
    assert r3.status_code == 200
    assert "comparisons" in r3.json()


def test_assign_roles(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    m = human["members"]
    comp = _start(client, cohort_id, groups)
    r = client.post(
        f"/api/teacher/competition/{comp['competition_id']}/roles",
        json={"group_id": human["group_id"], "mapping": {m[0]: "seguridad", m[1]: "operaciones"}},
    )
    assert r.status_code == 200
    assert r.json()["roles"][m[0]] == "seguridad"


def test_withhold_and_badges_endpoints(client):
    cohort_id = _create_cohort(client)
    groups = _assign_groups(client, cohort_id)
    human = [g for g in groups["groups"] if not g["is_ai"]][0]
    m = human["members"]
    comp = _start(client, cohort_id, groups)
    cid = comp["competition_id"]

    r = client.post(
        f"/api/competition/{cid}/withhold",
        json={"group_id": human["group_id"], "learner_id": m[0], "withhold": True},
    )
    assert r.status_code == 200
    assert "withhold" in r.json()

    r2 = client.get(f"/api/competition/{cid}/badges")
    assert r2.status_code == 200
    assert {b["id"] for b in r2.json()["badges"]} == {
        "mejor_calibrado",
        "mejor_disidencia",
        "decision_valiente",
    }
