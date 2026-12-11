"""Pruebas del cálculo de mastery y los estados de dominio."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.evidence_engine.ledger import EvidenceEntry, Ledger
from app.evidence_engine.mastery import (
    MasteryParams,
    determine_state,
    skill_score,
    evidence_weight,
    state_explanation,
    STATES,
)

NOW = datetime(2026, 11, 12, 12, 0, 0, tzinfo=timezone.utc)
SKILL = "skill_orbital_timing"


def make_entry(**kwargs) -> EvidenceEntry:
    defaults = dict(
        event_type="quiz_answer_submitted",
        learner_id="stu_1",
        lo_id="lo_asteroid_01",
        skill_id=SKILL,
        source="adaptive_quiz",
        session_id="sess_1",
        timestamp=NOW,
        evidence_type="reconocimiento",
        help_level=0,
        result="correct",
    )
    defaults.update(kwargs)
    return EvidenceEntry(**defaults)


def test_empty_ledger_returns_prior():
    params = MasteryParams()
    assert skill_score([], SKILL, NOW, params) == params.prior


def test_correct_evidence_increases_score():
    params = MasteryParams()
    entries = [make_entry(result="correct")]
    assert skill_score(entries, SKILL, NOW, params) > params.prior


def test_incorrect_evidence_lowers_score():
    params = MasteryParams()
    entries = [make_entry(result="incorrect")]
    assert skill_score(entries, SKILL, NOW, params) < params.prior


def test_help_level_reduces_weight():
    no_help = make_entry(help_level=0)
    one_hint = make_entry(help_level=1)
    assert evidence_weight(no_help) == 1.0
    assert evidence_weight(one_hint) == 0.6


def test_transfer_multiplier():
    transfer = make_entry(evidence_type="transferencia", help_level=0)
    assert evidence_weight(transfer) == 1.5


def test_retention_multiplier():
    retention = make_entry(evidence_type="retencion", help_level=0)
    assert evidence_weight(retention) == 1.3


def test_high_risk_multiplier():
    high_risk = make_entry(context={"high_risk": True})
    assert evidence_weight(high_risk) == 1.2


def test_recency_decay():
    params = MasteryParams()
    recent = make_entry(timestamp=NOW)
    old = make_entry(timestamp=NOW - timedelta(days=365))
    recent_score = skill_score([recent], SKILL, NOW, params)
    old_score = skill_score([old], SKILL, NOW, params)
    assert recent_score > old_score


def test_state_exposito_requires_diagnostic_and_content():
    entries = [make_entry()]
    assert determine_state(entries, SKILL, params=MasteryParams()) == "Expuesto"


def test_state_practicado():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
    ]
    assert determine_state(entries, SKILL, params=MasteryParams()) == "Practicado"


def test_state_demostrado():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
    ]
    assert determine_state(entries, SKILL, params=MasteryParams()) == "Demostrado"


def test_state_transferido():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
        make_entry(evidence_type="transferencia", help_level=0, result="correct"),
    ]
    assert determine_state(entries, SKILL, params=MasteryParams()) == "Transferido"


def test_state_retenido():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
        make_entry(evidence_type="transferencia", help_level=0, result="correct"),
        make_entry(
            evidence_type="retencion",
            help_level=0,
            result="correct",
            context={"days_delayed": 7},
        ),
    ]
    # Con brecha de calibración alta, el estado queda en Retenido (no Dominado).
    assert determine_state(entries, SKILL, calibration_gap=0.5, params=MasteryParams()) == "Retenido"


def test_state_dominado():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
        make_entry(evidence_type="transferencia", help_level=0, result="correct"),
        make_entry(
            evidence_type="retencion",
            help_level=0,
            result="correct",
            context={"days_delayed": 7},
        ),
    ]
    assert determine_state(entries, SKILL, calibration_gap=0.1, params=MasteryParams()) == "Dominado"


def test_dominado_blocked_by_calibration_gap():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
        make_entry(evidence_type="transferencia", help_level=0, result="correct"),
        make_entry(
            evidence_type="retencion",
            help_level=0,
            result="correct",
            context={"days_delayed": 7},
        ),
    ]
    assert determine_state(entries, SKILL, calibration_gap=0.5, params=MasteryParams()) == "Retenido"


def test_dominado_blocked_by_integrity_flag():
    entries = [
        make_entry(event_type="diagnostic_completed", evidence_type=None),
        make_entry(event_type="content_viewed", evidence_type=None),
        make_entry(evidence_type="reconocimiento", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", result="correct"),
        make_entry(evidence_type="aplicacion_guiada", help_level=1, result="correct"),
        make_entry(evidence_type="explicacion_propia", result="correct", context={"approved": True}),
        make_entry(evidence_type="transferencia", help_level=0, result="correct"),
        make_entry(
            evidence_type="retencion",
            help_level=0,
            result="correct",
            context={"days_delayed": 7},
        ),
    ]
    assert determine_state(entries, SKILL, calibration_gap=0.1, open_integrity_flags=1, params=MasteryParams()) == "Retenido"


def test_state_explanation():
    text = state_explanation("Practicado", "Demostrado", ["evt_1", "evt_2"])
    assert "Demostrado" in text
    assert "evt_1" in text


def test_ledger_append_only():
    ledger = Ledger()
    entry = make_entry()
    ledger.append(entry)
    assert len(ledger) == 1
    assert ledger.all()[0].event_id == entry.event_id


def test_ledger_validation():
    with pytest.raises(ValueError):
        make_entry(evidence_type="invalid")
    with pytest.raises(ValueError):
        make_entry(source="invalid")
