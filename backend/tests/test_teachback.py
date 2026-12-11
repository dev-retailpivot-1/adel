"""Pruebas del modo teach-back."""
from __future__ import annotations

from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams
from app.llm.wrapper import LLMWrapper, MockLLMClient, TUTOR_OUTPUT_SCHEMA, EVALUATOR_OUTPUT_SCHEMA
from app.tutor.runtime import TutorRuntime
from app.tutor.teachback import run_teachback


def make_runtime(evaluator_response=None, tutor_response=None):
    tutor_llm = LLMWrapper(
        MockLLMClient(
            responses=tutor_response,
            default='{"reply_text": "¿Qué evidencia tienes?", "scaffold_level": 1, "detected_misconception": null}',
        ),
        TUTOR_OUTPUT_SCHEMA,
    )
    evaluator_llm = LLMWrapper(
        MockLLMClient(
            responses=evaluator_response,
            default=(
                '{"scores": {"criteria_1": 2, "criteria_2": 3, "criteria_3": 2, "criteria_4": 2, "criteria_5": 2}, '
                '"overall": "approved", "justification": "Explicación correcta.", '
                '"detected_misconception": null, "confidence": 0.8}'
            ),
        ),
        EVALUATOR_OUTPUT_SCHEMA,
    )
    return TutorRuntime(tutor_llm, Ledger(), params=MasteryParams()), evaluator_llm


def test_teachback_approved():
    runtime, evaluator = make_runtime()
    session = runtime.start_session("stu_1", "lo_asteroid_01", "skill_orbital_timing")
    result = run_teachback(
        runtime,
        session,
        "La ventana óptima reduce el consumo de combustible y el riesgo de fallo.",
        evaluator,
    )
    assert result.evaluated is True
    assert result.approved is True
    assert result.event_ids


def test_teachback_not_approved():
    runtime, evaluator = make_runtime(
        evaluator_response=[
            '{"scores": {"criteria_1": 0, "criteria_2": 1, "criteria_3": 0, "criteria_4": 0, "criteria_5": 0}, '
            '"overall": "not_approved", "justification": "Explicación incompleta.", '
            '"detected_misconception": "misc_orbit_logistics", "confidence": 0.6}'
        ]
    )
    session = runtime.start_session("stu_1", "lo_asteroid_01", "skill_orbital_timing")
    result = run_teachback(runtime, session, "No lo sé.", evaluator)
    assert result.approved is False


def test_teachback_records_evidence():
    runtime, evaluator = make_runtime()
    session = runtime.start_session("stu_1", "lo_asteroid_01", "skill_orbital_timing")
    run_teachback(runtime, session, "Explicación del estudiante.", evaluator)
    events = runtime.ledger.filter(learner_id="stu_1", event_type="teachback_completed")
    assert len(events) == 1
    assert events[0].evidence_type == "explicacion_propia"
    assert events[0].context["approved"] is True
