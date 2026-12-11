"""Demo de la Fase 5 (puerta de salida): el docente puede auditar y corrar
cualquier cambio de estado, y el estudiante ve su pasaporte de evidencia.

Ejecutar: python demo_fase5.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.evidence_engine.ledger import Ledger, EvidenceEntry
from app.evidence_engine.mastery import MasteryParams
from app.panels.passport import PassportService
from app.panels.teacher import TeacherPanelService

NOW = datetime(2026, 11, 12, 12, 0, 0, tzinfo=timezone.utc)

SKILLS = [
    "skill_orbital_timing",
    "skill_risk_cost",
    "skill_leadership",
    "skill_negotiation_cooperation",
    "skill_strategic_justification",
]


def add(ledger, learner_id, **kwargs):
    defaults = dict(
        event_type="quiz_answer_submitted",
        learner_id=learner_id,
        lo_id="lo_asteroid_01",
        skill_id="skill_orbital_timing",
        source="adaptive_quiz",
        session_id="sess_1",
        timestamp=NOW,
        evidence_type="reconocimiento",
        help_level=0,
        result="correct",
    )
    defaults.update(kwargs)
    ledger.append(EvidenceEntry(**defaults))


def populate_student(ledger, learner_id, *, with_retest=True, fail_retest=False):
    for skill_id in SKILLS:
        add(ledger, learner_id, skill_id=skill_id, event_type="diagnostic_completed", evidence_type=None)
        add(ledger, learner_id, skill_id=skill_id, event_type="content_viewed", evidence_type=None)
        add(ledger, learner_id, skill_id=skill_id, evidence_type="reconocimiento", result="correct")
        add(ledger, learner_id, skill_id=skill_id, evidence_type="aplicacion_guiada", result="correct")
        add(ledger, learner_id, skill_id=skill_id, evidence_type="explicacion_propia", result="correct", context={"approved": True})
        add(ledger, learner_id, skill_id=skill_id, evidence_type="transferencia", help_level=0, result="correct")
        if with_retest:
            add(ledger, learner_id, skill_id=skill_id, event_type="retest_completed",
                evidence_type="retencion", help_level=0, result="correct",
                context={"days_delayed": 7})
            if fail_retest:
                # Luego falla un re-test posterior (+30 días)
                add(ledger, learner_id, skill_id=skill_id, event_type="retest_completed",
                    evidence_type="retencion", help_level=0, result="incorrect",
                    context={"days_delayed": 30})


def main():
    print("=" * 72)
    print("DEMO FASE 5 - Pasaporte de evidencia y panel docente")
    print("=" * 72)

    ledger = Ledger()
    passport = PassportService(ledger, params=MasteryParams())
    teacher = TeacherPanelService(ledger, params=MasteryParams())

    # Poblar 3 estudiantes
    populate_student(ledger, "stu_ana", with_retest=True)
    populate_student(ledger, "stu_luis", with_retest=True, fail_retest=True)
    populate_student(ledger, "stu_marta", with_retest=False)
    # Misconception para Ana
    add(ledger, "stu_ana", event_type="misconception_detected", evidence_type=None,
        context={"misconception_id": "misc_first_mover"})

    # 1. Pasaporte de Ana
    print("\n1. Pasaporte de evidencia (stu_ana)")
    p = passport.get_passport("stu_ana", "lo_asteroid_01")
    print(f"   LO: {p.lo_state}")
    for s in p.skills:
        print(f"   - {s['skill_id']:35s} {s['state']:12s} score={s['score']:.3f}")
    print(f"   Evidencia: {len(p.evidence)} eventos")
    print(f"   Botón de desafío: {'disponible' if p.challenge_available else 'no disponible'}")

    # 2. Antes / después
    print("\n2. Antes / Después")
    passport.record_initial_model("stu_ana", "lo_asteroid_01", "El primero siempre gana")
    p = passport.get_passport("stu_ana", "lo_asteroid_01")
    print(f"   Modelo inicial: {p.before_after['initial_model']}")
    print(f"   Estado final:   {p.before_after['final_state']}")

    # 3. Botón de desafío
    print("\n3. Botón de desafío")
    result = passport.request_challenge("stu_ana", "lo_asteroid_01")
    print(f"   {result['message']}")

    # 4. Reflexión metacognitiva
    print("\n4. Reflexión metacognitiva")
    reflection = passport.submit_reflection("stu_ana", "lo_asteroid_01", "práctica espaciada", "sí", "repasar más")
    print(f"   Estrategia: {reflection['strategy']}")
    print(f"   Funcionó:   {reflection['worked']}")
    print(f"   Cambio:     {reflection['change']}")

    # 5. Panel docente
    print("\n5. Panel docente (cohorte)")
    cohort = teacher.get_cohort("tea_1")
    print(f"   Estudiantes: {cohort.total}")
    print(f"   Distribución: {cohort.state_distribution}")
    print(f"   Alertas: {len(cohort.alerts)}")
    for a in cohort.alerts:
        print(f"   - [{a['severity']}] {a['learner_id']}: {a['message']}")
    print(f"   Misconceptions por cohorte:")
    for m in cohort.misconceptions:
        print(f"   - {m['misconception_id']}: {m['count']}")

    # 6. Override docente
    print("\n6. Override docente")
    override = teacher.apply_override(
        "tea_1",
        "stu_marta",
        "lo_asteroid_01",
        "skill_orbital_timing",
        "Retenido",
        "Marta demostró la skill en la defensa oral del caso y merece el estado retenido.",
    )
    print(f"   {override['previous_state']} -> {override['new_state']}")
    print(f"   Justificación: {override['justification']}")
    events = ledger.filter(learner_id="stu_marta", event_type="teacher_override_applied")
    print(f"   Eventos de override registrados: {len(events)}")

    # 7. Detalle del estudiante
    print("\n7. Detalle del estudiante (stu_luis)")
    detail = teacher.get_student_detail("stu_luis")
    print(f"   LO: {detail['lo_state']}")
    for skill_id, s in detail["skills"].items():
        print(f"   - {skill_id:35s} {s['state']:12s} brecha={s['calibration_gap']:.3f}")

    print("\n" + "=" * 72)
    print("El docente puede auditar y corregir cualquier cambio de estado;")
    print("el estudiante ve su pasaporte de evidencia y puede cuestionarlo.")
    print("=" * 72)


if __name__ == "__main__":
    main()
