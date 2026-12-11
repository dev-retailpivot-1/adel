"""Pruebas de los casos de transferencia y el re-test."""
from __future__ import annotations

import pytest

from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams
from app.simulation.cases import TRANSFER_CASES
from app.simulation.transfer import TransferRuntime, run_retest


@pytest.fixture
def runtime():
    return TransferRuntime(TRANSFER_CASES, Ledger(), params=MasteryParams())


def test_start(runtime):
    state = runtime.start("stu_1", "transfer_t1_marte", "sess_1")
    assert state.case_id == "transfer_t1_marte"
    assert state.completed is False


def test_transfer_passed(runtime):
    state = runtime.start("stu_1", "transfer_t1_marte", "sess_1")
    result = runtime.submit(
        state,
        "sess_1",
        [
            {"decision_id": "T1.D1", "option_key": "Avanzada"},
            {"decision_id": "T1.D2", "option_key": "Caro y fiable"},
            {"decision_id": "T1.D3", "option_key": "Transparencia"},
        ],
    )
    assert result.passed is True
    assert result.score == 1.0


def test_transfer_failed(runtime):
    state = runtime.start("stu_1", "transfer_t1_marte", "sess_1")
    result = runtime.submit(
        state,
        "sess_1",
        [
            {"decision_id": "T1.D1", "option_key": "Básica"},
            {"decision_id": "T1.D2", "option_key": "Barato y riesgoso"},
            {"decision_id": "T1.D3", "option_key": "Control"},
        ],
    )
    assert result.passed is False
    assert result.score == 0.0


def test_transfer_records_evidence(runtime):
    state = runtime.start("stu_1", "transfer_t1_marte", "sess_1")
    runtime.submit(
        state,
        "sess_1",
        [
            {"decision_id": "T1.D1", "option_key": "Avanzada"},
            {"decision_id": "T1.D2", "option_key": "Caro y fiable"},
            {"decision_id": "T1.D3", "option_key": "Transparencia"},
        ],
    )
    events = runtime.ledger.filter(learner_id="stu_1", event_type="transfer_case_completed")
    # Un evento por skill ejercida (5 skills del LO).
    assert len(events) == 5
    assert all(e.evidence_type == "transferencia" for e in events)
    assert all(e.help_level == 0 for e in events)


def test_retest_records_evidence():
    ledger = Ledger()
    entry = run_retest(ledger, "stu_1", "lo_asteroid_01", "sess_1", days_delayed=7, passed=True)
    assert entry.evidence_type == "retencion"
    assert entry.context["days_delayed"] == 7
    assert entry.result == "correct"
