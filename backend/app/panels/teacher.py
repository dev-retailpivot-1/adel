"""Panel docente: progreso del cohorte, alertas, misconceptions y overrides.

Principio: el docente puede ver alertas accionables, brecha de calibración,
misconceptions por cohorte y hacer override con justificación registrada.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import (
    MasteryParams,
    determine_state,
    skill_score,
    STATES,
)
from ..evidence_engine.calibration import calibration_gap


SKILL_NAMES = {
    "skill_orbital_timing": "Restricciones orbitales y de combustible",
    "skill_risk_cost": "Trade-offs costo-riesgo-beneficio",
    "skill_leadership": "Liderazgo bajo presión",
    "skill_negotiation_cooperation": "Negociación y cooperación",
    "skill_strategic_justification": "Justificar decisiones bajo incertidumbre",
}


@dataclass
class CohortSummary:
    total: int
    state_distribution: Dict[str, int]
    alerts: List[Dict[str, Any]]
    misconceptions: List[Dict[str, Any]]
    students: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total": self.total,
            "state_distribution": self.state_distribution,
            "alerts": self.alerts,
            "misconceptions": self.misconceptions,
            "students": self.students,
        }


class TeacherPanelService:
    def __init__(self, ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.ledger = ledger
        self.params = params or MasteryParams()

    def _learners(self) -> List[str]:
        seen = []
        for e in self.ledger.all():
            if e.learner_id not in seen:
                seen.append(e.learner_id)
        return seen

    def _student_states(self, learner_id: str) -> Dict[str, Any]:
        entries = self.ledger.filter(learner_id=learner_id)
        now = datetime.now(timezone.utc)
        skills = {}
        for skill_id in SKILL_NAMES:
            skill_entries = [e for e in entries if e.skill_id == skill_id]
            gap = calibration_gap(entries, learner_id=learner_id, skill_id=skill_id)
            skills[skill_id] = {
                "state": determine_state(skill_entries, skill_id, calibration_gap=gap, params=self.params),
                "score": round(skill_score(skill_entries, skill_id, now, self.params), 3),
                "calibration_gap": round(gap, 3),
            }
        lo_state = min(
            (s["state"] for s in skills.values()),
            key=lambda s: STATES.index(s),
        ) if skills else "Expuesto"
        return {"lo_state": lo_state, "skills": skills}

    def get_cohort(self, teacher_id: Optional[str] = None) -> CohortSummary:
        learners = self._learners()
        distribution: Dict[str, int] = {s: 0 for s in STATES}
        students = []
        alerts = []
        misconception_counts: Dict[str, int] = {}

        for learner_id in learners:
            summary = self._student_states(learner_id)
            distribution[summary["lo_state"]] = distribution.get(summary["lo_state"], 0) + 1
            students.append({"learner_id": learner_id, **summary})

            # Alertas por brecha de calibración alta
            gaps = [s["calibration_gap"] for s in summary["skills"].values()]
            max_gap = max(gaps) if gaps else 0.0
            if max_gap > 0.4:
                alerts.append(
                    {
                        "learner_id": learner_id,
                        "type": "high_calibration_gap",
                        "severity": "high",
                        "message": f"Brecha de calibración {max_gap:.2f} (> 0.4).",
                    }
                )

            # Alertas por fallo en retención
            retests = [
                e for e in self.ledger.filter(learner_id=learner_id, event_type="retest_completed")
                if e.result == "incorrect"
            ]
            if retests and summary["lo_state"] in {"Dominado", "Retenido"}:
                alerts.append(
                    {
                        "learner_id": learner_id,
                        "type": "retention_failed",
                        "severity": "high",
                        "message": "Dominado/retenido que falló el re-test diferido.",
                    }
                )

            # Alertas por flags de integridad sin resolver
            open_flags = [
                e for e in self.ledger.filter(learner_id=learner_id, event_type="integrity_flag_raised")
                if e.context and e.context.get("status") == "open"
            ]
            if open_flags:
                alerts.append(
                    {
                        "learner_id": learner_id,
                        "type": "integrity_flag",
                        "severity": "medium",
                        "message": f"{len(open_flags)} alerta(s) de integridad sin resolver.",
                    }
                )

            # Misconceptions por cohorte
            for e in self.ledger.filter(learner_id=learner_id, event_type="misconception_detected"):
                mid = (e.context or {}).get("misconception_id")
                if mid:
                    misconception_counts[mid] = misconception_counts.get(mid, 0) + 1

        misconceptions = [
            {"misconception_id": mid, "count": count}
            for mid, count in sorted(misconception_counts.items(), key=lambda kv: -kv[1])
        ]

        return CohortSummary(
            total=len(learners),
            state_distribution=distribution,
            alerts=alerts,
            misconceptions=misconceptions,
            students=students,
        )

    def get_alerts(self, teacher_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_cohort(teacher_id).alerts

    def get_student_detail(self, learner_id: str) -> Dict[str, Any]:
        return self._student_states(learner_id)

    def apply_override(
        self,
        teacher_id: str,
        learner_id: str,
        lo_id: str,
        skill_id: Optional[str],
        new_state: str,
        justification: str,
    ) -> Dict[str, Any]:
        """Aplica un override docente con justificación registrada."""
        if new_state not in STATES:
            raise ValueError(f"Estado inválido: {new_state}")
        if not justification or len(justification.strip()) < 5:
            raise ValueError("La justificación es obligatoria (mínimo 5 caracteres).")

        entries = self.ledger.filter(learner_id=learner_id, skill_id=skill_id) if skill_id else []
        previous_state = (
            determine_state(entries, skill_id, calibration_gap=0.0, params=self.params)
            if skill_id
            else self._student_states(learner_id)["lo_state"]
        )

        entry = EvidenceEntry(
            event_type="teacher_override_applied",
            learner_id=learner_id,
            lo_id=lo_id,
            skill_id=skill_id or "unknown",
            source="teacher_panel",
            session_id="override",
            timestamp=datetime.now(timezone.utc),
            evidence_type=None,
            result=None,
            context={
                "teacher_id": teacher_id,
                "previous_state": previous_state,
                "new_state": new_state,
                "justification": justification,
            },
            explanation=f"Override docente: {previous_state} -> {new_state}. {justification}",
        )
        self.ledger.append(entry)
        return {
            "event_id": entry.event_id,
            "previous_state": previous_state,
            "new_state": new_state,
            "justification": justification,
        }
