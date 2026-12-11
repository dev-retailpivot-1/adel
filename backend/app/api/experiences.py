"""Gestión de experiencias de competición (generar, revisar, publicar)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..auth import require_roles
from ..competition.experience_service import ExperienceService

router = APIRouter(prefix="/api")

experience_service = ExperienceService()


class GenerateRequest(BaseModel):
    lo_id: str = "lo_asteroid_01"
    title: str
    description: str = ""


class UpdateExperienceRequest(BaseModel):
    case_data: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    title: Optional[str] = None


@router.post("/teacher/experiences/generate", dependencies=[Depends(require_roles("teacher", "admin"))])
def generate_experience(payload: GenerateRequest, user: Dict[str, Any] = Depends(require_roles("teacher", "admin"))) -> Dict[str, Any]:
    try:
        return experience_service.generate(
            lo_id=payload.lo_id,
            title=payload.title,
            description=payload.description,
            teacher_id=user["id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/teacher/experiences", dependencies=[Depends(require_roles("teacher", "admin"))])
def list_experiences(user: Dict[str, Any] = Depends(require_roles("teacher", "admin"))) -> Dict[str, Any]:
    return {"experiences": experience_service.list(teacher_id=user["id"])}


@router.get("/experiences")
def list_published() -> Dict[str, Any]:
    return {"experiences": [e for e in experience_service.list() if e["status"] == "published"]}


@router.get("/teacher/experiences/{experience_id}", dependencies=[Depends(require_roles("teacher", "admin"))])
def get_experience(experience_id: str) -> Dict[str, Any]:
    try:
        return experience_service.get(experience_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/teacher/experiences/{experience_id}", dependencies=[Depends(require_roles("teacher", "admin"))])
def update_experience(experience_id: str, payload: UpdateExperienceRequest) -> Dict[str, Any]:
    try:
        return experience_service.update(
            experience_id, case_data=payload.case_data, status=payload.status, title=payload.title
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/teacher/experiences/{experience_id}/publish", dependencies=[Depends(require_roles("teacher", "admin"))])
def publish_experience(experience_id: str) -> Dict[str, Any]:
    try:
        return experience_service.publish(experience_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/teacher/experiences/{experience_id}", dependencies=[Depends(require_roles("teacher", "admin"))])
def delete_experience(experience_id: str) -> Dict[str, Any]:
    try:
        experience_service.delete(experience_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"ok": True}
