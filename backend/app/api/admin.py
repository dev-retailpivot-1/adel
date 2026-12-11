"""Administración: usuarios, cursos y(outbox de correos)."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr

from ..auth import VALID_ROLES, generate_password, hash_password, require_roles, send_email
from ..db import Course, CourseEnrollment, EmailOutbox, Learner, User, get_session

router = APIRouter(prefix="/api/admin")


class UserUpdateRequest(BaseModel):
    roles: Optional[List[str]] = None
    is_active: Optional[bool] = None
    display_name: Optional[str] = None


class CourseRequest(BaseModel):
    name: str
    lo_id: str = "lo_asteroid_01"
    teacher_id: Optional[str] = None


class EnrollRequest(BaseModel):
    learner_id: str


def _public(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "roles": user.roles or [],
        "display_name": user.display_name,
        "is_active": user.is_active,
        "last_login": user.last_login.isoformat() if user.last_login else None,
    }


@router.get("/users", dependencies=[Depends(require_roles("admin"))])
def list_users() -> Dict[str, Any]:
    with get_session() as session:
        users = session.query(User).order_by(User.created_at).all()
        return {"users": [_public(u) for u in users]}


@router.patch("/users/{user_id}", dependencies=[Depends(require_roles("admin"))])
def update_user(user_id: str, payload: UserUpdateRequest) -> Dict[str, Any]:
    with get_session() as session:
        user = session.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        if payload.roles is not None:
            roles = [r for r in payload.roles if r in VALID_ROLES]
            if not roles:
                raise HTTPException(status_code=400, detail="Roles inválidos")
            user.roles = roles
        if payload.is_active is not None:
            user.is_active = payload.is_active
        if payload.display_name is not None:
            user.display_name = payload.display_name
        session.commit()
        return {"user": _public(user)}


@router.post("/courses", dependencies=[Depends(require_roles("admin", "teacher"))])
def create_course(payload: CourseRequest, teacher_id: str = Query(None)) -> Dict[str, Any]:
    with get_session() as session:
        course_id = f"crs_{uuid.uuid4().hex[:12]}"
        session.add(
            Course(id=course_id, teacher_id=payload.teacher_id or teacher_id, name=payload.name, lo_id=payload.lo_id)
        )
        session.commit()
    return {"course_id": course_id, "name": payload.name, "lo_id": payload.lo_id}


@router.get("/courses", dependencies=[Depends(require_roles("admin", "teacher"))])
def list_courses() -> Dict[str, Any]:
    with get_session() as session:
        courses = session.query(Course).all()
        return {
            "courses": [
                {"course_id": c.id, "teacher_id": c.teacher_id, "name": c.name, "lo_id": c.lo_id}
                for c in courses
            ]
        }


@router.post("/courses/{course_id}/enroll", dependencies=[Depends(require_roles("admin", "teacher"))])
def enroll(course_id: str, payload: EnrollRequest) -> Dict[str, Any]:
    with get_session() as session:
        course = session.get(Course, course_id)
        if course is None:
            raise HTTPException(status_code=404, detail="Curso no encontrado")
        learner = session.get(Learner, payload.learner_id)
        if learner is None:
            session.add(Learner(id=payload.learner_id, display_name=payload.learner_id))
            session.flush()
        exists = session.query(CourseEnrollment).filter(
            CourseEnrollment.course_id == course_id, CourseEnrollment.learner_id == payload.learner_id
        ).first()
        if exists is None:
            session.add(
                CourseEnrollment(id=str(uuid.uuid4()), course_id=course_id, learner_id=payload.learner_id)
            )
        session.commit()
    return {"ok": True}


@router.get("/outbox", dependencies=[Depends(require_roles("admin"))])
def outbox() -> Dict[str, Any]:
    with get_session() as session:
        entries = session.query(EmailOutbox).order_by(EmailOutbox.created_at.desc()).limit(50).all()
        return {
            "emails": [
                {
                    "id": e.id,
                    "to": e.to_email,
                    "subject": e.subject,
                    "status": e.status,
                    "error": e.error,
                }
                for e in entries
            ]
        }
