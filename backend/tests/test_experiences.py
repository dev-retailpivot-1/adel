"""Pruebas de experiencias: generación (LLM + plantilla), revisión y publicación."""
from __future__ import annotations

import json
import os
import tempfile
import uuid

import pytest

_DB_PATH = os.path.join(tempfile.gettempdir(), f"adel_exp_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH.replace(os.sep, '/')}"
os.environ.setdefault("JWT_SECRET", "test-secret")

from fastapi.testclient import TestClient  # noqa: E402

from app.auth import hash_password  # noqa: E402
from app.competition.experience import generate_case  # noqa: E402
from app.competition.runtime import CompetitionRuntime  # noqa: E402
from app.db import User, create_tables, get_session, init_db  # noqa: E402
from app.evidence_engine.ledger import Ledger  # noqa: E402
from app.evidence_engine.mastery import MasteryParams  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    init_db(os.environ["DATABASE_URL"])
    create_tables()
    return TestClient(app)


class FakeLLM:
    def chat(self, messages):
        return json.dumps(
            {
                "title": "Operación Marea",
                "description": "Una misión de decisión bajo incertidumbre.",
                "stages": [
                    {"id": "travesia", "title": "Fase de salida", "description": "Preparación."},
                    {"id": "minado", "title": "Fase de extracción", "description": "Operación."},
                    {"id": "vuelta", "title": "Fase de regreso", "description": "Retorno."},
                ],
                "lines": [
                    {"id": "data", "label": "Inteligencia", "category": "inteligencia", "question": "¿Cuánta inteligencia?"}
                ],
                "options": [
                    {"line_id": "data", "texts": {"A": "Todo", "B": "Algo", "C": "Nada"}}
                ],
            }
        )


def _admin(client):
    with get_session() as session:
        if session.get(User, "usr_admin") is None:
            session.add(
                User(
                    id="usr_admin",
                    email="admin@example.com",
                    password_hash=hash_password("secreto123"),
                    roles=["admin"],
                    display_name="Admin",
                )
            )
            session.commit()
    r = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "secreto123"})
    assert r.status_code == 200


def test_generate_case_fallback_without_llm():
    case = generate_case("lo_x", "Mi experiencia", "desc")
    assert case["title"] == "Mi experiencia"
    assert len(case["lines"]) == 10
    assert {s["id"] for s in case["stages"]} == {"travesia", "minado", "vuelta"}


def test_generate_case_merges_llm_content():
    case = generate_case("lo_x", "Operación Marea", "desc", llm_client=FakeLLM())
    assert case["title"] == "Operación Marea"
    stage = {s["id"]: s for s in case["stages"]}
    assert stage["travesia"]["title"] == "Fase de salida"
    line = {l["id"]: l for l in case["lines"]}
    assert line["data"]["label"] == "Inteligencia"
    opts = {o["key"]: o["text"] for o in case["line_options"]["data"]}
    assert opts["A"] == "Todo"


def test_runtime_is_case_aware():
    case = generate_case("lo_x", "Operación Marea", "desc", llm_client=FakeLLM())
    case["id"] = "exp_custom"
    rt = CompetitionRuntime(case, Ledger(), params=MasteryParams())
    state = rt.create_competition(
        competition_id="c",
        cohort_id="co",
        lo_id="lo_x",
        ecosystem_id="eco",
        teacher_id="tea",
        groups=[{"group_id": "g1", "name": "G1", "members": ["s1"]}],
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
    )
    rt.start(state)
    payload = rt.get_round(state, "s1")
    assert payload["stage_title"] == "Fase de salida"


def test_generate_review_publish_flow(client):
    from app.api.experiences import experience_service

    experience_service.llm_client = FakeLLM()
    _admin(client)
    gen = client.post(
        "/api/teacher/experiences/generate",
        json={"lo_id": "lo_asteroid_01", "title": "Mi experiencia", "description": "desc"},
    )
    assert gen.status_code == 200
    exp_id = gen.json()["experience_id"]

    got = client.get(f"/api/teacher/experiences/{exp_id}")
    assert got.status_code == 200
    assert got.json()["status"] == "draft"

    rev = client.patch(f"/api/teacher/experiences/{exp_id}", json={"status": "in_review"})
    assert rev.status_code == 200

    pub = client.post(f"/api/teacher/experiences/{exp_id}/publish")
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    published = client.get("/api/experiences")
    assert any(e["experience_id"] == exp_id for e in published.json()["experiences"])


def test_generate_requires_teacher_or_admin(client):
    email = f"stu_{uuid.uuid4().hex[:8]}@example.com"
    with get_session() as session:
        session.add(
            User(
                id=f"usr_{uuid.uuid4().hex[:12]}",
                email=email,
                password_hash=hash_password("secreto123"),
                roles=["student"],
                display_name="S",
            )
        )
        session.commit()
    client.post("/api/auth/login", json={"email": email, "password": "secreto123"})
    r = client.post(
        "/api/teacher/experiences/generate",
        json={"lo_id": "lo_asteroid_01", "title": "X"},
    )
    assert r.status_code == 403
