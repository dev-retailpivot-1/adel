"""Implementación del ledger respaldado en PostgreSQL.

Mantiene la misma interfaz que `Ledger` (append-only), así el resto del código
no cambia. Cada entrada se guarda en la tabla `Event`.
"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select

from .db import Event, Learner, Session, Skill, get_session
from .evidence_engine.ledger import EvidenceEntry


def _to_orm(entry: EvidenceEntry) -> Event:
    return Event(
        event_id=entry.event_id,
        event_type=entry.event_type,
        learner_id=entry.learner_id,
        lo_id=entry.lo_id,
        skill_id=entry.skill_id,
        source=entry.source,
        session_id=entry.session_id,
        timestamp=entry.timestamp,
        evidence_type=entry.evidence_type,
        help_level=entry.help_level,
        result=entry.result,
        confidence_declared=entry.confidence_declared,
        detection_confidence=entry.detection_confidence,
        context=entry.context,
        weight=entry.weight,
        explanation=entry.explanation,
    )


def _to_entry(event: Event) -> EvidenceEntry:
    return EvidenceEntry(
        event_id=event.event_id,
        event_type=event.event_type,
        learner_id=event.learner_id,
        lo_id=event.lo_id or "",
        skill_id=event.skill_id or "",
        source=event.source or "",
        session_id=event.session_id or "",
        timestamp=event.timestamp,
        evidence_type=event.evidence_type,
        help_level=event.help_level,
        result=event.result,
        confidence_declared=event.confidence_declared,
        detection_confidence=event.detection_confidence,
        context=event.context,
        weight=event.weight,
        explanation=event.explanation,
    )


class PostgresLedger:
    """Ledger append-only en PostgreSQL. Misma interfaz que `Ledger`."""

    def append(self, entry: EvidenceEntry) -> EvidenceEntry:
        with get_session() as session:
            # Asegurar que las referencias existen (learner, skill, session).
            if not session.get(Learner, entry.learner_id):
                session.add(Learner(id=entry.learner_id))
                session.flush()
            if entry.skill_id and not session.get(Skill, entry.skill_id):
                session.add(Skill(id=entry.skill_id, lo_id=entry.lo_id, name=entry.skill_id))
                session.flush()
            if entry.session_id and not session.get(Session, entry.session_id):
                session.add(Session(id=entry.session_id, learner_id=entry.learner_id, mode="unknown"))
                session.flush()
            session.add(_to_orm(entry))
            session.commit()
        return entry

    def all(self) -> List[EvidenceEntry]:
        with get_session() as session:
            events = session.execute(select(Event).order_by(Event.timestamp)).scalars().all()
            return [_to_entry(e) for e in events]

    def filter(
        self,
        *,
        learner_id: Optional[str] = None,
        lo_id: Optional[str] = None,
        skill_id: Optional[str] = None,
        source: Optional[str] = None,
        event_type: Optional[str] = None,
    ) -> List[EvidenceEntry]:
        with get_session() as session:
            stmt = select(Event)
            if learner_id is not None:
                stmt = stmt.where(Event.learner_id == learner_id)
            if lo_id is not None:
                stmt = stmt.where(Event.lo_id == lo_id)
            if skill_id is not None:
                stmt = stmt.where(Event.skill_id == skill_id)
            if source is not None:
                stmt = stmt.where(Event.source == source)
            if event_type is not None:
                stmt = stmt.where(Event.event_type == event_type)
            events = session.execute(stmt.order_by(Event.timestamp)).scalars().all()
            return [_to_entry(e) for e in events]

    def __len__(self) -> int:
        with get_session() as session:
            return session.query(Event).count()
