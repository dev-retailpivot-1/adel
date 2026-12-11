"""Pruebas del pasaporte de evidencia y del panel docente."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.evidence_engine.ledger import Ledger, EvidenceEntry
from app.evidence_engine.mastery import MasteryParams
from app.panels.passport import PassportService
from app.panels.teacher import TeacherPanelService

NOW = datetime(2026, 11, 12, 12, 0, 0, tzinfo=timezone.utc)


def add_entry(ledger, **kwargs):
    defaults = dict(
        event_type="quiz_answer_submitted",
        learner_id="stu_1",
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
    return ledger.append(EvidenceEntry(**defaults))


@pytest.fixture
def ledger():
    return Ledger()


@pytest.fixture
def passport(ledger):
    return PassportService(ledger, params=MasteryParams())


@pytest.fixture
def teacher(ledger):
    return TeacherPanelService(ledger, params=MasteryParams())


def test_passport_empty(passport):
    p = passport.get_passport("stu_1", "lo_asteroid_01")
    assert p.lo_state == "Expuesto"
    assert len(p.skills) == 5


def test_passport_shows_evidence(passport, ledger):
    add_entry(ledger, event_type="diagnostic_completed", evidence_type=None)
    add_entry(ledger, event_type="content_viewed", evidence_type=None)
    add_entry(ledger, evidence_type="reconocimiento", result="correct")
    p = passport.get_passport("stu_1", "lo_asteroid_01")
    assert len(p.evidence) == 1


def test_passport_before_after(passport):
    passport.record_initial_model("stu_1", "lo_asteroid_01", "El primero siempre gana")
    p = passport.get_passport("stu_1", "lo_asteroid_01")
    assert p.before_after["initial_model"] == "El primero siempre gana"


def test_reflection(passport):
    reflection = passport.submit_reflection("stu_1", "lo_asteroid_01", "espaciado", "sí", "más repaso")
    assert reflection["strategy"] == "espaciado"
    p = passport.get_passport("stu_1", "lo_asteroid_01")
    assert p.reflection is not None


def test_challenge_not_ready(passport, ledger):
    add_entry(ledger, event_type="diagnostic_completed", evidence_type=None)
    add_entry(ledger, event_type="content_viewed", evidence_type=None)
    result = passport.request_challenge("stu_1", "lo_asteroid_01")
    assert result["accepted"] is False


def test_challenge_ready(passport, ledger):
    # Poblar evidencia suficiente para llegar a Transferido
    for skill_id in ["skill_orbital_timing", "skill_risk_cost", "skill_leadership",
                     "skill_negotiation_cooperation", "skill_strategic_justification"]:
        add_entry(ledger, skill_id=skill_id, event_type="diagnostic_completed", evidence_type=None)
        add_entry(ledger, skill_id=skill_id, event_type="content_viewed", evidence_type=None)
        add_entry(ledger, skill_id=skill_id, evidence_type="reconocimiento", result="correct")
        add_entry(ledger, skill_id=skill_id, evidence_type="aplicacion_guiada", result="correct")
        add_entry(ledger, skill_id=skill_id, evidence_type="explicacion_propia", result="correct", context={"approved": True})
        add_entry(ledger, skill_id=skill_id, evidence_type="transferencia", help_level=0, result="correct")
    result = passport.request_challenge("stu_1", "lo_asteroid_01")
    assert result["accepted"] is True


def test_cohort_summary(teacher, ledger):
    add_entry(ledger, learner_id="stu_1", event_type="diagnostic_completed", evidence_type=None)
    add_entry(ledger, learner_id="stu_2", event_type="diagnostic_completed", evidence_type=None)
    cohort = teacher.get_cohort()
    assert cohort.total == 2


def test_alert_high_calibration_gap(teacher, ledger):
    add_entry(
        ledger,
        event_type="quiz_answer_submitted",
        evidence_type="reconocimiento",
        result="incorrect",
        confidence_declared=0.95,
    )
    alerts = teacher.get_alerts()
    assert any(a["type"] == "high_calibration_gap" for a in alerts)


def test_alert_retention_failed(teacher, ledger):
    skills = ["skill_orbital_timing", "skill_risk_cost", "skill_leadership",
              "skill_negotiation_cooperation", "skill_strategic_justification"]
    for skill_id in skills:
        add_entry(ledger, skill_id=skill_id, event_type="diagnostic_completed", evidence_type=None)
        add_entry(ledger, skill_id=skill_id, event_type="content_viewed", evidence_type=None)
        add_entry(ledger, skill_id=skill_id, evidence_type="reconocimiento", result="correct")
        add_entry(ledger, skill_id=skill_id, evidence_type="aplicacion_guiada", result="correct")
        add_entry(ledger, skill_id=skill_id, evidence_type="explicacion_propia", result="correct", context={"approved": True})
        add_entry(ledger, skill_id=skill_id, evidence_type="transferencia", help_level=0, result="correct")
        add_entry(ledger, skill_id=skill_id, event_type="retest_completed", evidence_type="retencion", help_level=0, result="correct", context={"days_delayed": 7})
    # Luego falla un re-test posterior en una skill
    add_entry(ledger, event_type="retest_completed", evidence_type="retencion", help_level=0, result="incorrect", context={"days_delayed": 30})
    alerts = teacher.get_alerts()
    assert any(a["type"] == "retention_failed" for a in alerts)


def test_misconceptions_by_cohort(teacher, ledger):
    add_entry(
        ledger,
        event_type="misconception_detected",
        evidence_type=None,
        context={"misconception_id": "misc_first_mover"},
    )
    cohort = teacher.get_cohort()
    assert any(m["misconception_id"] == "misc_first_mover" for m in cohort.misconceptions)


def test_override(teacher, ledger):
    from app.evidence_engine.mastery import determine_state

    add_entry(ledger, event_type="diagnostic_completed", evidence_type=None)
    add_entry(ledger, event_type="content_viewed", evidence_type=None)
    result = teacher.apply_override(
        "tea_1",
        "stu_1",
        "lo_asteroid_01",
        "skill_orbital_timing",
        "Demostrado",
        "El estudiante demostró la skill en la defensa oral.",
    )
    assert result["new_state"] == "Demostrado"
    events = ledger.filter(learner_id="stu_1", event_type="teacher_override_applied")
    assert len(events) == 1
    assert events[0].context["justification"]
    # El override cambia el estado calculado.
    entries = ledger.filter(learner_id="stu_1", skill_id="skill_orbital_timing")
    assert determine_state(entries, "skill_orbital_timing") == "Demostrado"


def test_override_requires_justification(teacher):
    with pytest.raises(ValueError):
        teacher.apply_override("tea_1", "stu_1", "lo_asteroid_01", None, "Dominado", "ok")
