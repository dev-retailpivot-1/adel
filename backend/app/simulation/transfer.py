"""Casos de transferencia isomorfos y re-test diferido.

El caso de transferencia evalúa la capacidad de aplicar el aprendizaje a una
superficie distinta con la misma estructura profunda. Debe superarse sin ayuda.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import MasteryParams
from .cases import TRANSFER_CASES


# Respuestas correctas por caso (las que demuestran la skill)
CORRECT_ANSWERS: Dict[str, Dict[str, str]] = {
    "transfer_t1_marte": {
        "T1.D1": "Avanzada",
        "T1.D2": "Caro y fiable",
        "T1.D3": "Transparencia",
    },
    "transfer_t2_submarina": {
        "T2.D1": "Avanzado",
        "T2.D2": "Caro y fiable",
        "T2.D3": "Transparencia",
    },
}


@dataclass
class TransferState:
    learner_id: str
    lo_id: str
    case_id: str
    decisions: List[Dict[str, Any]] = field(default_factory=list)
    completed: bool = False
    passed: bool = False


@dataclass
class TransferResult:
    case_id: str
    passed: bool
    score: float
    correct_count: int
    total: int
    event_ids: List[str]
    feedback: str


class TransferRuntime:
    def __init__(self, cases: List[Dict[str, Any]], ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.cases = {c["id"]: c for c in cases}
        self.ledger = ledger
        self.params = params or MasteryParams()
        self.states: Dict[str, TransferState] = {}

    def start(self, learner_id: str, case_id: str, session_id: str) -> TransferState:
        state = TransferState(learner_id=learner_id, lo_id="lo_asteroid_01", case_id=case_id)
        self.states[session_id] = state
        return state

    def get_case(self, case_id: str) -> Dict[str, Any]:
        return self.cases[case_id]

    def submit(
        self,
        state: TransferState,
        session_id: str,
        decisions: List[Dict[str, str]],
    ) -> TransferResult:
        """Evalúa las decisiones del caso de transferencia (sin ayuda)."""
        case = self.cases[state.case_id]
        correct_map = CORRECT_ANSWERS.get(state.case_id, {})
        correct_count = 0
        total = len(case["decisions"])

        for decision in decisions:
            decision_id = decision["decision_id"]
            option_text = decision["option_key"]
            is_correct = correct_map.get(decision_id) == option_text
            if is_correct:
                correct_count += 1
            state.decisions.append(
                {"decision_id": decision_id, "option_text": option_text, "correct": is_correct}
            )

        score = correct_count / total if total else 0.0
        passed = correct_count >= max(2, int(total * 0.66))
        state.completed = True
        state.passed = passed

        # Registrar evidencia de transferencia (sin ayuda) por skill ejercida.
        skills = case.get("skills", ["skill_strategic_justification"])
        event_ids = []
        for skill_id in skills:
            entry = EvidenceEntry(
                event_type="transfer_case_completed",
                learner_id=state.learner_id,
                lo_id=state.lo_id,
                skill_id=skill_id,
                source="transfer_case",
                session_id=session_id,
                timestamp=datetime.now(timezone.utc),
                evidence_type="transferencia",
                help_level=0,
                result="correct" if passed else "incorrect",
                context={
                    "case_id": state.case_id,
                    "score": score,
                    "correct_count": correct_count,
                    "total": total,
                    "decisions": state.decisions,
                },
                explanation=f"Caso de transferencia {state.case_id}: {correct_count}/{total} correctas.",
            )
            self.ledger.append(entry)
            event_ids.append(entry.event_id)

        feedback = (
            f"Transferencia superada: {correct_count}/{total} decisiones correctas."
            if passed
            else f"Transferencia no superada: {correct_count}/{total}. Revisa los criterios."
        )

        return TransferResult(
            case_id=state.case_id,
            passed=passed,
            score=score,
            correct_count=correct_count,
            total=total,
            event_ids=event_ids,
            feedback=feedback,
        )


def run_retest(
    ledger: Ledger,
    learner_id: str,
    lo_id: str,
    session_id: str,
    *,
    skill_id: str = "skill_strategic_justification",
    days_delayed: int,
    passed: bool,
) -> EvidenceEntry:
    """Registra un re-test diferido como evidencia de retención."""
    entry = EvidenceEntry(
        event_type="retest_completed",
        learner_id=learner_id,
        lo_id=lo_id,
        skill_id=skill_id,
        source="retest",
        session_id=session_id,
        timestamp=datetime.now(timezone.utc),
        evidence_type="retencion",
        help_level=0,
        result="correct" if passed else "incorrect",
        context={"days_delayed": days_delayed},
        explanation=f"Re-test diferido a +{days_delayed} días: {'superado' if passed else 'no superado'}.",
    )
    ledger.append(entry)
    return entry
