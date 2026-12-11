"""Demo de la Fase 2 (puerta de salida): un estudiante de prueba recorre
diagnóstico, quiz y cambio de mastery explicable.

Ejecutar: python demo_fase2.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Permite ejecutar el script directamente (python demo_fase2.py).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from datetime import datetime, timedelta, timezone

from app.evidence_engine.ledger import Ledger, EvidenceEntry
from app.evidence_engine.mastery import MasteryParams, determine_state, skill_score
from app.evidence_engine.calibration import calibration_gap
from app.quiz.runtime import QuizRuntime
from app.quiz.items import QUIZ_ITEMS

LEARNER_ID = "stu_demo"
SESSION_ID = "sess_demo"
LO_ID = "lo_asteroid_01"
SKILL_ID = "skill_orbital_timing"
NOW = datetime(2026, 11, 12, 12, 0, 0, tzinfo=timezone.utc)


def print_state(runtime, label: str) -> None:
    entries = runtime.ledger.filter(learner_id=LEARNER_ID, skill_id=SKILL_ID)
    gap = calibration_gap(runtime.ledger.all(), learner_id=LEARNER_ID, skill_id=SKILL_ID)
    state = determine_state(entries, SKILL_ID, calibration_gap=gap)
    score = skill_score(entries, SKILL_ID, NOW, MasteryParams())
    print(f"  [{label}] estado={state:12s} score={score:.3f} brecha_calibración={gap:.3f}")


def add_evidence(runtime, **kwargs) -> None:
    defaults = dict(
        event_type="quiz_answer_submitted",
        learner_id=LEARNER_ID,
        lo_id=LO_ID,
        skill_id=SKILL_ID,
        source="adaptive_quiz",
        session_id=SESSION_ID,
        timestamp=NOW,
        evidence_type="reconocimiento",
        help_level=0,
        result="correct",
    )
    defaults.update(kwargs)
    runtime.ledger.append(EvidenceEntry(**defaults))


def main() -> None:
    print("=" * 72)
    print("DEMO FASE 2 - Ciclo completo: diagnostico -> quiz -> mastery explicable")
    print("=" * 72)

    ledger = Ledger()
    runtime = QuizRuntime(QUIZ_ITEMS, ledger, lo_id=LO_ID)
    params = MasteryParams()

    # 1. Diagnóstico y contenido
    print("\n1. Diagnóstico inicial y contenido visto")
    runtime.mark_diagnostic_done(LEARNER_ID, SESSION_ID, SKILL_ID)
    runtime.mark_content_viewed(LEARNER_ID, SESSION_ID, SKILL_ID)
    print_state(runtime, "Expuesto")

    # 2. Quiz: dos respuestas (una correcta, una incorrecta)
    print("\n2. Quiz adaptativo con confianza declarada")
    result1 = runtime.submit(
        learner_id=LEARNER_ID,
        session_id=SESSION_ID,
        item_id="q1",
        answer_key="B",
        confidence_declared=0.9,
    )
    print(f"  q1 (correcta, confianza 0.9): {result1.explanation}")
    result2 = runtime.submit(
        learner_id=LEARNER_ID,
        session_id=SESSION_ID,
        item_id="q2",
        answer_key="C",
        confidence_declared=0.85,
    )
    print(f"  q2 (incorrecta, confianza 0.85): misconception={result2.misconception_detected}")
    print_state(runtime, "Reconocimiento")

    # 2b. Calibración: más respuestas correctas con confianza alta para reducir la brecha
    print("\n2b. Calibración: 5 respuestas correctas de orbital_timing con confianza alta")
    for item_id, answer_key in [("q1", "B"), ("q2", "B"), ("q11", "B"), ("q1", "B"), ("q11", "B")]:
        runtime.submit(
            learner_id=LEARNER_ID,
            session_id=SESSION_ID,
            item_id=item_id,
            answer_key=answer_key,
            confidence_declared=0.95,
        )
    print_state(runtime, "Calibrado")

    # 3. Aplicación guiada (simulación)
    print("\n3. Aplicación guiada en simulación")
    add_evidence(runtime, evidence_type="aplicacion_guiada", help_level=0, result="correct", source="simulation")
    print_state(runtime, "Practicado")

    # 4. Aplicación sin ayuda + explicación propia aprobada
    print("\n4. Aplicación sin ayuda + teach-back aprobado")
    add_evidence(runtime, evidence_type="aplicacion_guiada", help_level=1, result="correct", source="simulation")
    add_evidence(runtime, evidence_type="explicacion_propia", result="correct", context={"approved": True}, source="tutor")
    print_state(runtime, "Demostrado")

    # 5. Transferencia
    print("\n5. Caso de transferencia isomorfo (sin ayuda)")
    add_evidence(runtime, evidence_type="transferencia", help_level=0, result="correct", source="transfer_case")
    print_state(runtime, "Transferido")

    # 6. Retención diferida (+7 días)
    print("\n6. Re-test diferido a +7 días")
    add_evidence(
        runtime,
        evidence_type="retencion",
        help_level=0,
        result="correct",
        source="retest",
        timestamp=NOW + timedelta(days=7),
        context={"days_delayed": 7},
    )
    print_state(runtime, "Retenido")

    # 7. Calibración dentro del umbral -> Dominado
    print("\n7. Calibración dentro del umbral (< 0.2)")
    gap = calibration_gap(runtime.ledger.all(), learner_id=LEARNER_ID, skill_id=SKILL_ID)
    state = determine_state(
        runtime.ledger.filter(learner_id=LEARNER_ID, skill_id=SKILL_ID),
        SKILL_ID,
        calibration_gap=gap,
        params=params,
    )
    print(f"  Estado final: {state}")
    print(f"  Brecha de calibración: {gap:.3f}")

    # 8. Resumen del pasaporte
    print("\n8. Pasaporte de evidencia (resumen)")
    print(f"  Eventos registrados: {len(runtime.ledger.filter(learner_id=LEARNER_ID))}")
    for entry in runtime.ledger.filter(learner_id=LEARNER_ID):
        from app.evidence_engine.mastery import evidence_weight

        weight = evidence_weight(entry) if entry.evidence_type else None
        print(
            f"    - {entry.event_type:20s} {str(entry.evidence_type):20s} "
            f"{entry.result or '':10s} peso={weight if weight is not None else '-'}"
        )

    print("\n" + "=" * 72)
    print("Ciclo completo: diagnostico -> quiz -> simulacion -> teach-back ->")
    print("transferencia -> retencion -> Dominado, con evidencia auditable.")
    print("=" * 72)


if __name__ == "__main__":
    main()
