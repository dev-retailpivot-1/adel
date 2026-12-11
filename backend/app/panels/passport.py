"""Pasaporte de evidencia del estudiante.

Principio: el estudiante puede ver y cuestionar la evidencia de que domina cada
LO. El pasaporte muestra el estado, la evidencia que lo sostiene, el cambio
respecto al modelo mental inicial y el botón de desafío.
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
    state_explanation,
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
class Passport:
    learner_id: str
    lo_id: str
    lo_state: str
    skills: List[Dict[str, Any]]
    evidence: List[Dict[str, Any]]
    timeline: List[Dict[str, Any]]
    before_after: Dict[str, Any]
    challenge_available: bool
    challenge_status: Optional[str]
    reflection: Optional[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "learner_id": self.learner_id,
            "lo_id": self.lo_id,
            "lo_state": self.lo_state,
            "skills": self.skills,
            "evidence": self.evidence,
            "timeline": self.timeline,
            "before_after": self.before_after,
            "challenge_available": self.challenge_available,
            "challenge_status": self.challenge_status,
            "reflection": self.reflection,
        }


def passport_to_dict(passport: Passport, checklist: List[Dict[str, Any]]) -> Dict[str, Any]:
    data = passport.to_dict()
    data["checklist"] = checklist
    return data


class PassportService:
    def __init__(self, ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.ledger = ledger
        self.params = params or MasteryParams()
        self._initial_models: Dict[str, str] = {}
        self._reflections: Dict[str, Dict[str, Any]] = {}
        self._challenges: Dict[str, str] = {}

    # --- Modelo mental inicial ---

    def record_initial_model(self, learner_id: str, lo_id: str, text: str) -> None:
        self._initial_models[f"{learner_id}:{lo_id}"] = text

    # --- Reflexión metacognitiva ---

    def submit_reflection(
        self,
        learner_id: str,
        lo_id: str,
        strategy: str,
        worked: str,
        change: str,
    ) -> Dict[str, Any]:
        reflection = {
            "learner_id": learner_id,
            "lo_id": lo_id,
            "strategy": strategy,
            "worked": worked,
            "change": change,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._reflections[f"{learner_id}:{lo_id}"] = reflection
        return reflection

    # --- Botón de desafío ---

    def request_challenge(self, learner_id: str, lo_id: str) -> Dict[str, Any]:
        """El estudiante solicita ser evaluado cuando cree dominar el LO."""
        key = f"{learner_id}:{lo_id}"
        lo_state = self._lo_state(learner_id, lo_id)
        if lo_state in {"Transferido", "Retenido", "Dominado"}:
            self._challenges[key] = "ready"
            return {
                "accepted": True,
                "status": "ready",
                "message": "Estás en condiciones de rendir la evaluación de transferencia.",
            }
        self._challenges[key] = "not_ready"
        return {
            "accepted": False,
            "status": "not_ready",
            "message": f"Tu estado actual es {lo_state}. Aún no estás listo para el desafío.",
        }

    # --- Pasaporte ---

    def _lo_state(self, learner_id: str, lo_id: str) -> str:
        entries = self.ledger.filter(learner_id=learner_id)
        states = []
        for skill_id in SKILL_NAMES:
            skill_entries = [e for e in entries if e.skill_id == skill_id]
            gap = calibration_gap(entries, learner_id=learner_id, skill_id=skill_id)
            states.append(determine_state(skill_entries, skill_id, calibration_gap=gap, params=self.params))
        return min(states, key=lambda s: STATES.index(s)) if states else "Expuesto"

    def get_checklist(self, learner_id: str, lo_id: str) -> List[Dict[str, Any]]:
        """Checklist de progreso del estudiante, calculado desde el ledger."""
        entries = self.ledger.filter(learner_id=learner_id, lo_id=lo_id)
        types = [e.event_type for e in entries]
        results = [e.result for e in entries]

        diagnostic_done = types.count("diagnostic_completed") >= 5
        quiz_correct = sum(
            1 for e in entries if e.event_type == "quiz_answer_submitted" and e.result == "correct"
        )
        quiz_done = quiz_correct >= 3
        tutor_done = any(t in types for t in ("tutor_message_processed", "teachback_completed"))
        sim_done = "simulation_decision_made" in types
        transfer_done = any(
            e.event_type == "transfer_case_completed" and e.result == "correct" for e in entries
        )
        retention_done = any(
            e.event_type == "retest_completed" and e.result == "correct" for e in entries
        )

        steps = [
            {
                "id": "diagnostic",
                "label": "Diagnóstico inicial",
                "description": "Modelo mental y contenido visto",
                "status": "completed" if diagnostic_done else "pending",
                "progress": min(types.count("diagnostic_completed"), 5),
                "total": 5,
                "href": "/student",
            },
            {
                "id": "quiz",
                "label": "Quiz adaptativo",
                "description": "Al menos 3 respuestas correctas",
                "status": "completed" if quiz_done else ("in_progress" if quiz_correct > 0 else "pending"),
                "progress": min(quiz_correct, 3),
                "total": 3,
                "href": "/student/quiz",
            },
            {
                "id": "tutor",
                "label": "Tutor conversacional",
                "description": "Al menos una conversación o teach-back",
                "status": "completed" if tutor_done else "pending",
                "progress": 1 if tutor_done else 0,
                "total": 1,
                "href": "/student/tutor",
            },
            {
                "id": "simulation",
                "label": "Simulación de caso",
                "description": "Al menos una decisión en los 3 actos",
                "status": "completed" if sim_done else "pending",
                "progress": 1 if sim_done else 0,
                "total": 1,
                "href": "/student/simulation",
            },
            {
                "id": "transfer",
                "label": "Transferencia",
                "description": "Caso isomorfo superado sin ayuda",
                "status": "completed" if transfer_done else "pending",
                "progress": 1 if transfer_done else 0,
                "total": 1,
                "href": "/student/transfer",
            },
            {
                "id": "retention",
                "label": "Retención",
                "description": "Re-test diferido a +7 días",
                "status": "completed" if retention_done else "pending",
                "progress": 1 if retention_done else 0,
                "total": 1,
                "href": "/student",
            },
        ]
        return steps

    def get_passport(self, learner_id: str, lo_id: str) -> Passport:
        entries = self.ledger.filter(learner_id=learner_id, lo_id=lo_id)
        now = datetime.now(timezone.utc)

        skills = []
        for skill_id, name in SKILL_NAMES.items():
            skill_entries = [e for e in entries if e.skill_id == skill_id]
            gap = calibration_gap(entries, learner_id=learner_id, skill_id=skill_id)
            state = determine_state(skill_entries, skill_id, calibration_gap=gap, params=self.params)
            skills.append(
                {
                    "skill_id": skill_id,
                    "name": name,
                    "state": state,
                    "score": round(skill_score(skill_entries, skill_id, now, self.params), 3),
                    "calibration_gap": round(gap, 3),
                }
            )

        lo_state = self._lo_state(learner_id, lo_id)

        # Evidencia relevante (últimas 20)
        evidence = []
        for e in entries[-20:]:
            if e.evidence_type:
                evidence.append(
                    {
                        "event_id": e.event_id,
                        "event_type": e.event_type,
                        "evidence_type": e.evidence_type,
                        "skill_id": e.skill_id,
                        "result": e.result,
                        "help_level": e.help_level,
                        "timestamp": e.timestamp.isoformat(),
                        "explanation": e.explanation,
                    }
                )

        # Timeline de cambios de estado (derivada de la evidencia)
        timeline = []
        previous = None
        for skill_id in SKILL_NAMES:
            skill_entries = [e for e in entries if e.skill_id == skill_id]
            for e in skill_entries:
                if e.evidence_type is None:
                    continue
                gap = calibration_gap(entries, learner_id=learner_id, skill_id=skill_id)
                current = determine_state(skill_entries[: skill_entries.index(e) + 1], skill_id, calibration_gap=gap, params=self.params)
                if previous is None or current != previous:
                    timeline.append(
                        {
                            "skill_id": skill_id,
                            "state": current,
                            "event_id": e.event_id,
                            "timestamp": e.timestamp.isoformat(),
                            "explanation": state_explanation(previous or "Expuesto", current, [e.event_id]),
                        }
                    )
                    previous = current

        # Antes / después
        initial = self._initial_models.get(f"{learner_id}:{lo_id}")
        before_after = {
            "initial_model": initial,
            "final_state": lo_state,
            "final_skills": {s["skill_id"]: s["state"] for s in skills},
        }

        key = f"{learner_id}:{lo_id}"
        challenge_status = self._challenges.get(key)
        challenge_available = lo_state in {"Demostrado", "Transferido", "Retenido", "Dominado"}

        return Passport(
            learner_id=learner_id,
            lo_id=lo_id,
            lo_state=lo_state,
            skills=skills,
            evidence=evidence,
            timeline=timeline,
            before_after=before_after,
            challenge_available=challenge_available,
            challenge_status=challenge_status,
            reflection=self._reflections.get(key),
        )
