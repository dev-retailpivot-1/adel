"""Servicio de experiencias: generar (LLM), revisar y publicar casos."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..config import settings
from ..db import Experience, LOLibrary, get_session
from .experience import generate_case


class ExperienceService:
    def __init__(self, llm_client: Optional[Any] = None) -> None:
        self.llm_client = llm_client

    def _llm(self) -> Optional[Any]:
        if self.llm_client is not None:
            return self.llm_client
        try:
            from ..llm.clients import build_llm_client

            return build_llm_client(
                settings.llm_provider,
                settings.llm_api_key,
                settings.llm_model,
                settings.llm_base_url,
                max_tokens=4000,
            )
        except Exception:
            return None

    def generate(
        self,
        *,
        lo_id: str,
        title: str,
        description: str = "",
        teacher_id: str,
    ) -> Dict[str, Any]:
        case = generate_case(lo_id, title, description, llm_client=self._llm())
        experience_id = f"exp_{uuid.uuid4().hex[:12]}"
        case["id"] = experience_id
        case["lo_id"] = lo_id
        with get_session() as session:
            session.add(
                Experience(
                    id=experience_id,
                    lo_id=lo_id,
                    title=case.get("title") or title,
                    description=case.get("description") or description,
                    status="draft",
                    case_data=case,
                    created_by=teacher_id,
                )
            )
            session.commit()
        return {"experience_id": experience_id, "case": case, "status": "draft"}

    def list(self, teacher_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_session() as session:
            query = session.query(Experience)
            if teacher_id:
                query = query.filter(Experience.created_by == teacher_id)
            items = query.order_by(Experience.created_at.desc()).all()
            return [
                {
                    "experience_id": e.id,
                    "lo_id": e.lo_id,
                    "title": e.title,
                    "description": e.description,
                    "status": e.status,
                    "created_by": e.created_by,
                    "created_at": e.created_at.isoformat(),
                }
                for e in items
            ]

    def get(self, experience_id: str) -> Dict[str, Any]:
        with get_session() as session:
            exp = session.get(Experience, experience_id)
        if exp is None:
            raise ValueError("Experiencia no encontrada")
        return {
            "experience_id": exp.id,
            "lo_id": exp.lo_id,
            "title": exp.title,
            "description": exp.description,
            "status": exp.status,
            "case": exp.case_data,
            "created_by": exp.created_by,
        }

    def update(
        self,
        experience_id: str,
        *,
        case_data: Optional[Dict[str, Any]] = None,
        status: Optional[str] = None,
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        with get_session() as session:
            exp = session.get(Experience, experience_id)
            if exp is None:
                raise ValueError("Experiencia no encontrada")
            if case_data is not None:
                exp.case_data = case_data
            if title is not None:
                exp.title = title
            if status is not None:
                if status not in {"draft", "in_review", "published"}:
                    raise ValueError(f"Estado inválido: {status}")
                exp.status = status
            exp.updated_at = datetime.now(timezone.utc)
            session.commit()
            return {"experience_id": exp.id, "status": exp.status}

    def publish(self, experience_id: str) -> Dict[str, Any]:
        with get_session() as session:
            exp = session.get(Experience, experience_id)
            if exp is None:
                raise ValueError("Experiencia no encontrada")
            exp.status = "published"
            exp.published_at = datetime.now(timezone.utc)
            # Añadir a la biblioteca de LOs.
            lib = session.get(LOLibrary, exp.lo_id)
            if lib is None:
                session.add(
                    LOLibrary(
                        id=str(uuid.uuid4()),
                        lo_id=exp.lo_id,
                        title=exp.title,
                        description=exp.description,
                        version="exp",
                        is_active=True,
                    )
                )
            session.commit()
            return {"experience_id": exp.id, "status": "published"}

    def delete(self, experience_id: str) -> None:
        with get_session() as session:
            exp = session.get(Experience, experience_id)
            if exp is None:
                raise ValueError("Experiencia no encontrada")
            session.delete(exp)
            session.commit()
