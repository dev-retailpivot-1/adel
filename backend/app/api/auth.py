"""Autenticación: login, logout, me, registro (admin/docente) y reset de password."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr

from ..auth import (
    VALID_ROLES,
    create_access_token,
    current_user,
    generate_password,
    hash_password,
    require_roles,
    send_email,
    set_auth_cookie,
    clear_auth_cookie,
    verify_password,
)
from ..config import settings
from ..db import CourseEnrollment, Learner, Teacher, User, get_session

router = APIRouter(prefix="/api")

RESET_EXPIRE_MINUTES = 30


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str
    roles: List[str] = ["student"]
    course_id: Optional[str] = None


class ForgotRequest(BaseModel):
    email: EmailStr


class ResetRequest(BaseModel):
    token: str
    password: str


def _public(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "roles": user.roles or [],
        "display_name": user.display_name,
    }


def _ensure_profile(user: User, course_id: Optional[str]) -> None:
    """Crea/actualiza Learner o Teacher y los inscribe al curso si corresponde."""
    roles = set(user.roles or [])
    with get_session() as session:
        db_user = session.get(User, user.id)
        if "student" in roles:
            learner = session.get(Learner, user.id)
            if learner is None:
                session.add(Learner(id=user.id, user_id=user.id, display_name=db_user.display_name))
            else:
                learner.user_id = user.id
            if course_id:
                exists = session.query(CourseEnrollment).filter(
                    CourseEnrollment.course_id == course_id, CourseEnrollment.learner_id == user.id
                ).first()
                if exists is None:
                    session.add(CourseEnrollment(id=str(uuid.uuid4()), course_id=course_id, learner_id=user.id))
        if "teacher" in roles:
            teacher = session.get(Teacher, user.id)
            if teacher is None:
                session.add(Teacher(id=user.id, user_id=user.id, display_name=db_user.display_name))
            else:
                teacher.user_id = user.id
        session.commit()


@router.post("/auth/login")
def login(payload: LoginRequest, response: Response) -> Dict[str, Any]:
    email = payload.email.lower().strip()
    with get_session() as session:
        user = session.query(User).filter(User.email == email).first()
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Credenciales inválidas")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Cuenta inactiva")
        user.last_login = datetime.now(timezone.utc)
        session.commit()
        token = create_access_token(user.id, user.roles or [])
        public = _public(user)
    set_auth_cookie(response, token)
    return {"user": public}


@router.post("/auth/logout")
def logout(response: Response) -> Dict[str, Any]:
    clear_auth_cookie(response)
    return {"ok": True}


@router.get("/auth/me")
def me(request: Request) -> Dict[str, Any]:
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="No autenticado")
    return {"user": user}


@router.post("/auth/register", dependencies=[Depends(require_roles("admin", "teacher"))])
def register(payload: RegisterRequest) -> Dict[str, Any]:
    email = payload.email.lower().strip()
    roles = [r for r in payload.roles if r in VALID_ROLES]
    if not roles:
        raise HTTPException(status_code=400, detail="Roles inválidos")
    with get_session() as session:
        if session.query(User).filter(User.email == email).first() is not None:
            raise HTTPException(status_code=409, detail="El correo ya está registrado")
        password = generate_password()
        user = User(
            id=f"usr_{uuid.uuid4().hex[:12]}",
            email=email,
            password_hash=hash_password(password),
            roles=roles,
            display_name=payload.display_name,
        )
        session.add(user)
        session.commit()
    _ensure_profile(user, payload.course_id)

    body = (
        f"Hola {payload.display_name},\n\n"
        f"Se ha creado tu cuenta en el Adaptive Learning System.\n"
        f"Usuario: {email}\n"
        f"Contraseña temporal: {password}\n\n"
        f"Entra en {settings.frontend_url} y cambia tu contraseña.\n"
    )
    outbox_id = send_email(email, "Tu cuenta en Adaptive Learning", body)
    return {"user": _public(user), "email_outbox_id": outbox_id, "password_temporary": password}


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotRequest) -> Dict[str, Any]:
    email = payload.email.lower().strip()
    with get_session() as session:
        user = session.query(User).filter(User.email == email).first()
    if user is not None:
        token = create_access_token(user.id, user.roles or [])
        # token de reset con expiración corta
        import jwt

        payload_jwt = {
            "sub": user.id,
            "typ": "reset",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=RESET_EXPIRE_MINUTES),
        }
        reset = jwt.encode(payload_jwt, settings.jwt_secret, algorithm="HS256")
        link = f"{settings.frontend_url}/reset-password?token={reset}"
        send_email(email, "Restablecer contraseña", f"Pulsa aquí: {link}\nCaduca en {RESET_EXPIRE_MINUTES} min.")
    return {"ok": True}


@router.post("/auth/reset-password")
def reset_password(payload: ResetRequest) -> Dict[str, Any]:
    import jwt

    try:
        data = jwt.decode(payload.token, settings.jwt_secret, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=400, detail="Token inválido o expirado")
    if data.get("typ") != "reset":
        raise HTTPException(status_code=400, detail="Token inválido")
    if len(payload.password) < 8:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 8 caracteres")
    with get_session() as session:
        user = session.get(User, data.get("sub"))
        if user is None:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        user.password_hash = hash_password(payload.password)
        session.commit()
    return {"ok": True}
