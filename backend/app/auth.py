"""Autenticación: hash bcrypt, JWT en cookie http-only y correo (SMTP/outbox)."""
from __future__ import annotations

import secrets
import smtplib
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

import jwt
from fastapi import Depends, HTTPException, Request, Response

from .config import settings
from .db import EmailOutbox, User, get_session

ALGORITHM = "HS256"
VALID_ROLES = {"student", "teacher", "admin"}


# --- Password ---

def hash_password(password: str) -> str:
    import bcrypt

    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    import bcrypt

    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def generate_password(n: int = 14) -> str:
    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(n))


# --- JWT ---

def create_access_token(user_id: str, roles: List[str]) -> str:
    if not settings.jwt_secret:
        raise RuntimeError("JWT_SECRET no configurado")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "roles": roles,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    if not settings.jwt_secret:
        raise HTTPException(status_code=500, detail="JWT_SECRET no configurado")
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sesión expirada")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Sesión inválida")


def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # True en producción (HTTPS)
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(settings.auth_cookie_name, path="/")


# --- Guards ---

def _public_user(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "roles": user.roles or [],
        "display_name": user.display_name,
        "last_login": user.last_login.isoformat() if user.last_login else None,
    }


def current_user(request: Request) -> Optional[Dict[str, Any]]:
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        return None
    try:
        payload = decode_token(token)
    except HTTPException:
        return None
    with get_session() as session:
        user = session.get(User, payload.get("sub"))
        if user is None or not user.is_active:
            return None
        return _public_user(user)


def require_user(request: Request) -> Dict[str, Any]:
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="No autenticado")
    return user


def require_roles(*roles: str):
    def dependency(request: Request) -> Dict[str, Any]:
        user = require_user(request)
        if not set(user["roles"]).intersection(roles):
            raise HTTPException(status_code=403, detail="Sin permiso")
        return user

    return dependency


# --- Correo ---

def send_email(to_email: str, subject: str, body: str) -> str:
    """Registra el correo en el outbox e intenta enviarlo por SMTP."""
    outbox_id = f"em_{uuid.uuid4().hex[:12]}"
    with get_session() as session:
        session.add(EmailOutbox(id=outbox_id, to_email=to_email, subject=subject, body=body))
        session.commit()

    if settings.smtp_host and settings.smtp_user and settings.smtp_password:
        try:
            msg = EmailMessage()
            msg["From"] = settings.smtp_from or settings.smtp_user
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.set_content(body)
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                if settings.smtp_tls:
                    server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            with get_session() as session:
                entry = session.get(EmailOutbox, outbox_id)
                entry.status = "sent"
                entry.sent_at = datetime.now(timezone.utc)
                session.commit()
        except Exception as exc:  # pragma: no cover - depende de la red
            with get_session() as session:
                entry = session.get(EmailOutbox, outbox_id)
                entry.status = "failed"
                entry.error = str(exc)[:300]
                session.commit()
    return outbox_id
