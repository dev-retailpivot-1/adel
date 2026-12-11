"""Ledger de evidencia append-only.

En producción, `Ledger` se respalda en PostgreSQL (tabla `Event`). En el MVP,
una implementación en memoria permite probar el motor sin base de datos.

Regla rectora: el ledger es append-only. No se actualiza ni se borra; las
correcciones se registran como eventos nuevos (ej. `teacher_override_applied`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

VALID_EVIDENCE_TYPES = {
    "reconocimiento",
    "aplicacion_guiada",
    "explicacion_propia",
    "transferencia",
    "retencion",
    "calibracion",
    "defensa_oral",
    "aplicacion_real",
}

VALID_SOURCES = {
    "adaptive_quiz",
    "simulation",
    "tutor",
    "transfer_case",
    "retest",
    "oral_defense",
    "real_world",
    "teacher_panel",
    "competition",
}

# Eventos que no producen evidencia de dominio pero se registran en el ledger.
NON_EVIDENCE_EVENTS = {
    "diagnostic_completed",
    "content_viewed",
    "tutor_message_processed",
    "misconception_detected",
    "teachback_completed",
    "simulation_prediction_made",
    "teacher_override_applied",
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class EvidenceEntry:
    """Una entrada del ledger. Inmutable en la práctica (append-only)."""

    event_type: str
    learner_id: str
    lo_id: str
    skill_id: str
    source: str
    session_id: str
    timestamp: datetime
    evidence_type: Optional[str] = None
    help_level: Optional[int] = None
    result: Optional[str] = None
    confidence_declared: Optional[float] = None
    detection_confidence: Optional[float] = None
    context: Optional[Dict[str, Any]] = None
    weight: Optional[float] = None
    explanation: Optional[str] = None
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        if self.event_type not in NON_EVIDENCE_EVENTS and self.evidence_type not in VALID_EVIDENCE_TYPES:
            raise ValueError(f"evidence_type inválido: {self.evidence_type!r}")
        if self.source not in VALID_SOURCES:
            raise ValueError(f"source inválido: {self.source!r}")
        if self.help_level is not None and self.help_level < 0:
            raise ValueError("help_level no puede ser negativo")
        if self.result is not None and self.result not in {"correct", "incorrect", "partial"}:
            raise ValueError(f"result inválido: {self.result!r}")
        if self.timestamp.tzinfo is None:
            raise ValueError("timestamp debe ser timezone-aware")

    def to_dict(self) -> Dict[str, Any]:
        from dataclasses import asdict

        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data


class Ledger:
    """Ledger append-only. En memoria para el MVP."""

    def __init__(self) -> None:
        self._entries: List[EvidenceEntry] = []

    def append(self, entry: EvidenceEntry) -> EvidenceEntry:
        self._entries.append(entry)
        return entry

    def all(self) -> List[EvidenceEntry]:
        return list(self._entries)

    def filter(
        self,
        *,
        learner_id: Optional[str] = None,
        lo_id: Optional[str] = None,
        skill_id: Optional[str] = None,
        source: Optional[str] = None,
        event_type: Optional[str] = None,
    ) -> List[EvidenceEntry]:
        result = self.all()
        if learner_id is not None:
            result = [e for e in result if e.learner_id == learner_id]
        if lo_id is not None:
            result = [e for e in result if e.lo_id == lo_id]
        if skill_id is not None:
            result = [e for e in result if e.skill_id == skill_id]
        if source is not None:
            result = [e for e in result if e.source == source]
        if event_type is not None:
            result = [e for e in result if e.event_type == event_type]
        return result

    def __len__(self) -> int:
        return len(self._entries)
