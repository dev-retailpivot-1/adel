"""Demo de la Fase 4 (puerta de salida): el ciclo completo funciona.

quiz -> tutor -> simulacion -> transferencia -> re-test -> mastery visible.

Ejecutar: python demo_fase4.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams, determine_state, skill_score, STATES
from app.evidence_engine.calibration import calibration_gap
from app.quiz.runtime import QuizRuntime
from app.quiz.items import QUIZ_ITEMS
from app.simulation.cases import SIMULATION_CASE, TRANSFER_CASES
from app.simulation.runtime import SimulationRuntime
from app.simulation.transfer import TransferRuntime, run_retest

LEARNER_ID = "stu_demo"
LO_ID = "lo_asteroid_01"
SESSION = "sess_demo"

SKILLS = [
    "skill_orbital_timing",
    "skill_risk_cost",
    "skill_leadership",
    "skill_negotiation_cooperation",
    "skill_strategic_justification",
]


def skill_state(ledger, skill_id):
    entries = ledger.filter(learner_id=LEARNER_ID, skill_id=skill_id)
    gap = calibration_gap(ledger.all(), learner_id=LEARNER_ID, skill_id=skill_id)
    return determine_state(entries, skill_id, calibration_gap=gap)


def lo_state(ledger) -> str:
    """Estado del LO = mínimo de los estados de las skills (conservador)."""
    states = [skill_state(ledger, s) for s in SKILLS]
    return min(states, key=lambda s: STATES.index(s))


def show_states(ledger, label):
    print(f"  [{label}]")
    for skill_id in SKILLS:
        state = skill_state(ledger, skill_id)
        score = skill_score(
            ledger.filter(learner_id=LEARNER_ID, skill_id=skill_id),
            skill_id,
            datetime.now(timezone.utc),
            MasteryParams(),
        )
        print(f"    {skill_id:35s} {state:12s} score={score:.3f}")
    print(f"    {'LO (mínimo)':35s} {lo_state(ledger)}")


def main():
    print("=" * 72)
    print("DEMO FASE 4 - Ciclo completo: quiz -> tutor -> simulacion ->")
    print("transferencia -> re-test -> mastery visible")
    print("=" * 72)

    ledger = Ledger()
    quiz = QuizRuntime(QUIZ_ITEMS, ledger, lo_id=LO_ID)
    sim = SimulationRuntime(SIMULATION_CASE, ledger, params=MasteryParams())
    transfer = TransferRuntime(TRANSFER_CASES, ledger, params=MasteryParams())

    # 1. Diagnóstico y contenido (para todas las skills)
    print("\n1. Diagnóstico y contenido")
    for skill_id in SKILLS:
        quiz.mark_diagnostic_done(LEARNER_ID, SESSION, skill_id)
        quiz.mark_content_viewed(LEARNER_ID, SESSION, skill_id)
    show_states(ledger, "Expuesto")

    # 2. Quiz (cubre las 5 skills)
    print("\n2. Quiz adaptativo")
    for item_id, answer_key in [
        ("q1", "B"), ("q2", "B"), ("q11", "B"),
        ("q3", "C"), ("q5", "B"), ("q7", "C"),
        ("q9", "B"), ("q10", "B"),
    ]:
        quiz.submit(
            learner_id=LEARNER_ID,
            session_id=SESSION,
            item_id=item_id,
            answer_key=answer_key,
            confidence_declared=0.9,
        )
    show_states(ledger, "Reconocimiento")

    # 3. Tutor: teach-back aprobado (por skill)
    print("\n3. Tutor: teach-back aprobado")
    from app.llm.wrapper import LLMWrapper, MockLLMClient, EVALUATOR_OUTPUT_SCHEMA
    from app.tutor.runtime import TutorRuntime
    from app.tutor.teachback import run_teachback

    tutor_runtime = TutorRuntime(None, ledger, params=MasteryParams())
    evaluator = LLMWrapper(
        MockLLMClient(
            default=(
                '{"scores": {"criteria_1": 2, "criteria_2": 3, "criteria_3": 2, "criteria_4": 2, "criteria_5": 2}, '
                '"overall": "approved", "justification": "Correcto.", '
                '"detected_misconception": null, "confidence": 0.8}'
            )
        ),
        EVALUATOR_OUTPUT_SCHEMA,
    )
    for skill_id in SKILLS:
        session = tutor_runtime.start_session(LEARNER_ID, LO_ID, skill_id)
        run_teachback(tutor_runtime, session, "La decisión debe considerar timing, costo y riesgo.", evaluator)
    show_states(ledger, "Demostrado")

    # 4. Simulación (3 actos, 11 decisiones)
    print("\n4. Simulación de caso (3 actos)")
    state = sim.start(LEARNER_ID, LO_ID, SESSION)
    good_options = {
        "D1.1": "B", "D1.2": "A", "D1.3": "B", "D1.4": "B",
        "D2.1": "C", "D2.2": "A", "D2.3": "A", "D2.4": "A",
        "D3.1": "A", "D3.2": "A", "D3.3": "A",
    }
    decision_count = 0
    while not state.completed:
        decision = sim.get_current_decision(state)
        if decision is None:
            break
        result = sim.submit_decision(
            state,
            good_options.get(decision["id"], "A"),
            prediction="Reducirá el riesgo y mejorará la producción",
        )
        decision_count += 1
    print(f"   decisiones: {decision_count}")
    print(f"   desenlace: {state.outcome['verdict']} (score={state.outcome['score']})")
    print(f"   predicciones: {state.outcome['predictions_accuracy']}")
    show_states(ledger, "Simulación")

    # 5. Transferencia
    print("\n5. Caso de transferencia isomorfo (sin ayuda)")
    t_state = transfer.start(LEARNER_ID, "transfer_t1_marte", SESSION + "_t")
    t_result = transfer.submit(
        t_state,
        SESSION + "_t",
        [
            {"decision_id": "T1.D1", "option_key": "Avanzada"},
            {"decision_id": "T1.D2", "option_key": "Caro y fiable"},
            {"decision_id": "T1.D3", "option_key": "Transparencia"},
        ],
    )
    print(f"   {t_result.feedback}")
    show_states(ledger, "Transferido")

    # 6. Re-test diferido (por skill)
    print("\n6. Re-test diferido a +7 días")
    for skill_id in SKILLS:
        run_retest(ledger, LEARNER_ID, LO_ID, SESSION, skill_id=skill_id, days_delayed=7, passed=True)
    show_states(ledger, "Final")

    # 7. Resumen
    print("\n7. Pasaporte de evidencia")
    print(f"   Eventos: {len(ledger.filter(learner_id=LEARNER_ID))}")
    final = lo_state(ledger)
    print(f"   Estado del LO: {final}")

    print("\n" + "=" * 72)
    print(f"Ciclo completo. Estado final del LO: {final}")
    print("=" * 72)


if __name__ == "__main__":
    main()
