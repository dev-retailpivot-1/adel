"""Modo teach-back: el tutor adopta el rol de un novato confundido para que el
estudiante explique. La explicación se evalúa con la rúbrica (evaluador LLM) y
se registra como evidencia `explicacion_propia`.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry
from ..llm.wrapper import LLMWrapper, EVALUATOR_OUTPUT_SCHEMA
from ..llm.guardrails import SYSTEM_PROMPT_EVALUATOR
from .runtime import TutorRuntime
from .session import TutorSession


TEACHBACK_OPENERS = [
    "Oye, no entiendo por qué no podemos lanzar ya mismo si el cohete está listo. ¿Me lo explicas?",
    "Ah, pero si la ventana es mala, ¿por qué no llegamos igual? No lo veo claro.",
    "¿Y si el otro grupo lanza primero? ¿Qué cambia realmente?",
]


@dataclass
class TeachBackResult:
    reply_text: str
    evaluated: bool
    evaluation: Optional[Dict[str, Any]]
    event_ids: List[str]
    approved: bool


def run_teachback(
    runtime: TutorRuntime,
    session: TutorSession,
    student_explanation: str,
    evaluator_llm: Optional[LLMWrapper] = None,
) -> TeachBackResult:
    """Evalúa la explicación del estudiante y registra la evidencia."""
    event_ids: List[str] = []
    evaluator = evaluator_llm or LLMWrapper(
        # Fallback: si no hay evaluador, se registra sin evaluación.
        _NullClient(),
        EVALUATOR_OUTPUT_SCHEMA,
    )

    # 1. Evaluar con rúbrica.
    evaluation = evaluator.complete(SYSTEM_PROMPT_EVALUATOR, student_explanation)
    approved = evaluation.get("overall") == "approved"

    # 2. Registrar el evento teachback_completed + evidencia explicacion_propia.
    entry = EvidenceEntry(
        event_type="teachback_completed",
        learner_id=session.learner_id,
        lo_id=session.lo_id,
        skill_id=session.skill_id or "unknown",
        source="tutor",
        session_id=session.session_id,
        timestamp=datetime.now(timezone.utc),
        evidence_type="explicacion_propia",
        result="correct" if approved else "incorrect",
        context={
            "approved": approved,
            "evaluation": evaluation,
            "explanation_excerpt": student_explanation[:300],
        },
    )
    runtime.ledger.append(entry)
    event_ids.append(entry.event_id)

    # 3. Respuesta del tutor (rol de novato agradecido).
    if approved:
        reply = "Ah, ahora sí lo entiendo. Gracias por la explicación."
    else:
        reply = "Creo que aún me queda una duda: ¿podrías profundizar en los criterios que usaste?"

    session.history.append({"role": "student", "content": student_explanation})
    session.history.append({"role": "tutor", "content": reply})

    return TeachBackResult(
        reply_text=reply,
        evaluated=True,
        evaluation=evaluation,
        event_ids=event_ids,
        approved=approved,
    )


class _NullClient:
    """Cliente nulo: devuelve un JSON vacío que el wrapper degradará a fallback."""

    def chat(self, messages):
        return "{}"
