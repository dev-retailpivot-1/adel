"""Runtime de quizzes adaptativos con confianza declarada.

Ciclo: el estudiante responde un ítem → se registra evidencia en el ledger →
se recalcula el puntaje y el estado → se devuelve feedback + explicación del
cambio de estado.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import (
    MasteryParams,
    determine_state,
    skill_score,
    state_explanation,
)
from ..evidence_engine.calibration import calibration_gap


@dataclass
class QuizResult:
    item_id: str
    skill_id: str
    correct: bool
    result: str
    feedback: str
    misconception_detected: Optional[str]
    confidence_declared: float
    calibration_gap: float
    skill_score: float
    previous_state: str
    state: str
    state_changed: bool
    explanation: str
    event_id: str


class QuizRuntime:
    def __init__(
        self,
        items: List[Dict[str, Any]],
        ledger: Ledger,
        lo_id: str,
        params: Optional[MasteryParams] = None,
    ) -> None:
        self.items = {item["id"]: item for item in items}
        self.ledger = ledger
        self.lo_id = lo_id
        self.params = params or MasteryParams()

    # --- Activación del estado Expuesto ---

    def mark_diagnostic_done(self, learner_id: str, session_id: str, skill_id: str) -> EvidenceEntry:
        return self.ledger.append(
            EvidenceEntry(
                event_type="diagnostic_completed",
                learner_id=learner_id,
                lo_id=self.lo_id,
                skill_id=skill_id,
                source="adaptive_quiz",
                session_id=session_id,
                timestamp=datetime.now(timezone.utc),
            )
        )

    def mark_content_viewed(self, learner_id: str, session_id: str, skill_id: str) -> EvidenceEntry:
        return self.ledger.append(
            EvidenceEntry(
                event_type="content_viewed",
                learner_id=learner_id,
                lo_id=self.lo_id,
                skill_id=skill_id,
                source="adaptive_quiz",
                session_id=session_id,
                timestamp=datetime.now(timezone.utc),
            )
        )

    # --- Consulta ---

    def get_item(self, item_id: str) -> Dict[str, Any]:
        if item_id not in self.items:
            raise KeyError(f"Ítem no encontrado: {item_id}")
        item = self.items[item_id]
        # No se expone la respuesta correcta al estudiante.
        return {
            "id": item["id"],
            "skill_id": item["skill_id"],
            "difficulty": item["difficulty"],
            "question": item["question"],
            "options": [
                {"key": o["key"], "text": o["text"]} for o in item["options"]
            ],
        }

    def list_items(self) -> List[Dict[str, Any]]:
        return [self.get_item(item_id) for item_id in self.items]

    # --- Respuesta ---

    def submit(
        self,
        *,
        learner_id: str,
        session_id: str,
        item_id: str,
        answer_key: str,
        confidence_declared: float,
        help_level: int = 0,
        context: Optional[Dict[str, Any]] = None,
    ) -> QuizResult:
        item = self.items[item_id]
        correct = answer_key == item["correct_answer"]
        result = "correct" if correct else "incorrect"

        # Detección de misconception por el distractor elegido.
        misconception_detected: Optional[str] = None
        if not correct:
            for option in item["options"]:
                if option["key"] == answer_key and option.get("maps_to"):
                    misconception_detected = option["maps_to"]
                    break

        entry = EvidenceEntry(
            event_type="quiz_answer_submitted",
            learner_id=learner_id,
            lo_id=self.lo_id,
            skill_id=item["skill_id"],
            source="adaptive_quiz",
            session_id=session_id,
            timestamp=datetime.now(timezone.utc),
            evidence_type="reconocimiento",
            help_level=help_level,
            result=result,
            confidence_declared=confidence_declared,
            detection_confidence=1.0,
            context={
                "mode": "adaptive_quiz",
                "item_id": item_id,
                "difficulty": item["difficulty"],
                "misconception_id": misconception_detected,
                **(context or {}),
            },
            explanation=(
                f"Respuesta {'correcta' if correct else 'incorrecta'} en {item_id} "
                f"con confianza {confidence_declared:.2f}."
            ),
        )
        self.ledger.append(entry)

        # Si se detectó una misconception, registrar el evento del contrato.
        if misconception_detected:
            misc_entry = EvidenceEntry(
                event_type="misconception_detected",
                learner_id=learner_id,
                lo_id=self.lo_id,
                skill_id=item["skill_id"],
                source="adaptive_quiz",
                session_id=session_id,
                timestamp=datetime.now(timezone.utc),
                evidence_type=None,
                result=None,
                confidence_declared=confidence_declared,
                context={"misconception_id": misconception_detected, "item_id": item_id},
                explanation=f"Misconception detectada: {misconception_detected}",
            )
            self.ledger.append(misc_entry)

        now = datetime.now(timezone.utc)
        skill_entries = self.ledger.filter(learner_id=learner_id, skill_id=item["skill_id"])
        # El estado "anterior" se calcula sin la evidencia recién añadida para detectar cambios.
        previous_entries = [e for e in skill_entries if e.event_id != entry.event_id]
        previous_state = determine_state(
            previous_entries,
            item["skill_id"],
            calibration_gap=calibration_gap(
                [e for e in self.ledger.all() if e.event_id != entry.event_id],
                learner_id=learner_id,
                skill_id=item["skill_id"],
            ),
            params=self.params,
        )
        current_state = determine_state(
            skill_entries,
            item["skill_id"],
            calibration_gap=calibration_gap(self.ledger.all(), learner_id=learner_id, skill_id=item["skill_id"]),
            params=self.params,
        )

        score = skill_score(skill_entries, item["skill_id"], now, self.params)
        state_changed = previous_state != current_state
        explanation = state_explanation(previous_state, current_state, [entry.event_id])

        return QuizResult(
            item_id=item_id,
            skill_id=item["skill_id"],
            correct=correct,
            result=result,
            feedback=item["explanation"],
            misconception_detected=misconception_detected,
            confidence_declared=confidence_declared,
            calibration_gap=calibration_gap(self.ledger.all(), learner_id=learner_id, skill_id=item["skill_id"]),
            skill_score=score,
            previous_state=previous_state,
            state=current_state,
            state_changed=state_changed,
            explanation=explanation,
            event_id=entry.event_id,
        )
