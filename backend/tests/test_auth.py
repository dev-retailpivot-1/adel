"""Pruebas de autenticación y roles (Fase 10.1–10.4)."""
from __future__ import annotations

import os
import tempfile
import uuid

import pytest

_DB_PATH = os.path.join(tempfile.gettempdir(), f"adel_auth_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH.replace(os.sep, '/')}"
os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("JWT_SECRET", "test-secret")

from fastapi.testclient import TestClient  # noqa: E402

from app.auth import generate_password, hash_password, verify_password  # noqa: E402
from app.db import User, create_tables, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    init_db(os.environ["DATABASE_URL"])
    create_tables()
    return TestClient(app)


def _make_user(email: str, roles: list[str], password: str = "secreto123") -> User:
    from app.db import get_session

    user = User(
        id=f"usr_{uuid.uuid4().hex[:12]}",
        email=email,
        password_hash=hash_password(password),
        roles=roles,
        display_name=email.split("@")[0],
    )
    with get_session() as session:
        session.add(user)
        session.commit()
    return user


def test_password_hash_roundtrip():
    hashed = hash_password("secreto123")
    assert hashed != "secreto123"
    assert verify_password("secreto123", hashed) is True
    assert verify_password("otra", hashed) is False
    assert len(generate_password()) >= 12


def test_login_success_and_me(client):
    _make_user("a@example.com", ["admin"])
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "secreto123"})
    assert r.status_code == 200
    assert r.json()["user"]["roles"] == ["admin"]
    assert "adel_token" in r.headers.get("set-cookie", "")

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "a@example.com"


def test_login_wrong_password(client):
    _make_user("b@example.com", ["student"])
    r = client.post("/api/auth/login", json={"email": "b@example.com", "password": "mal"})
    assert r.status_code == 401


def test_me_requires_session(client):
    assert client.get("/api/auth/me").status_code == 401


def test_admin_guard_blocks_teacher(client):
    _make_user("t@example.com", ["teacher"])
    client.post("/api/auth/login", json={"email": "t@example.com", "password": "secreto123"})
    assert client.get("/api/admin/users").status_code == 403


def test_register_creates_user_and_sends_email(client):
    _make_user("root@example.com", ["admin"])
    client.post("/api/auth/login", json={"email": "root@example.com", "password": "secreto123"})
    r = client.post(
        "/api/auth/register",
        json={"email": "nuevo@example.com", "display_name": "Nuevo", "roles": ["student"]},
    )
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "nuevo@example.com"
    assert r.json()["password_temporary"]

    outbox = client.get("/api/admin/outbox")
    assert outbox.status_code == 200
    assert any(e["to"] == "nuevo@example.com" for e in outbox.json()["emails"])


def test_register_requires_admin_or_teacher(client):
    _make_user("s@example.com", ["student"])
    client.post("/api/auth/login", json={"email": "s@example.com", "password": "secreto123"})
    r = client.post(
        "/api/auth/register",
        json={"email": "otro@example.com", "display_name": "Otro", "roles": ["student"]},
    )
    assert r.status_code == 403


def test_forgot_and_reset_password(client):
    _make_user("r@example.com", ["student"])
    f = client.post("/api/auth/forgot-password", json={"email": "r@example.com"})
    assert f.status_code == 200
    # Sin SMTP no hay token expuesto; al menos el flujo no rompe.
    bad = client.post(
        "/api/auth/reset-password", json={"token": "invalido", "password": "nueva1234"}
    )
    assert bad.status_code == 400
