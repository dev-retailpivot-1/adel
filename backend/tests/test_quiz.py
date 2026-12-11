"""Pruebas del runtime de quizzes."""
from __future__ import annotations

import pytest

from app.evidence_engine.ledger import Ledger
from app.quiz.runtime import QuizRuntime
from app.quiz.items import QUIZ_ITEMS


@pytest.fixture
def runtime():
    return QuizRuntime(QUIZ_ITEMS, Ledger(), lo_id="lo_asteroid_01")


def test_get_item_hides_correct_answer(runtime):
    item = runtime.get_item("q1")
    assert "correct_answer" not in item
    assert "explanation" not in item
    assert item["question"]


def test_list_items(runtime):
    items = runtime.list_items()
    assert len(items) == 12


def test_submit_correct_answer_records_evidence(runtime):
    result = runtime.submit(
        learner_id="stu_1",
        session_id="sess_1",
        item_id="q1",
        answer_key="B",
        confidence_declared=0.9,
    )
    assert result.correct is True
    assert result.result == "correct"
    assert result.event_id
    assert result.calibration_gap == pytest.approx(0.1, abs=0.01)


def test_submit_incorrect_answer_detects_misconception(runtime):
    result = runtime.submit(
        learner_id="stu_1",
        session_id="sess_1",
        item_id="q1",
        answer_key="A",
        confidence_declared=0.9,
    )
    assert result.correct is False
    assert result.misconception_detected == "misc_first_mover"


def test_high_confidence_error_is_detected(runtime):
    runtime.submit(
        learner_id="stu_1",
        session_id="sess_1",
        item_id="q1",
        answer_key="A",
        confidence_declared=0.95,
    )
    from app.evidence_engine.calibration import high_confidence_errors

    errors = high_confidence_errors(runtime.ledger.all())
    assert len(errors) == 1


def test_state_change_is_explicable(runtime):
    # Diagnostic + contenido + reconocimiento + aplicación guiada -> Practicado
    runtime.mark_diagnostic_done("stu_1", "sess_1", "skill_orbital_timing")
    runtime.mark_content_viewed("stu_1", "sess_1", "skill_orbital_timing")
    result = runtime.submit(
        learner_id="stu_1",
        session_id="sess_1",
        item_id="q1",
        answer_key="B",
        confidence_declared=0.9,
    )
    assert result.state == "Expuesto"  # solo hay reconocimiento, falta aplicación guiada
    assert result.explanation


def test_help_level_affects_result(runtime):
    runtime.mark_diagnostic_done("stu_1", "sess_1", "skill_orbital_timing")
    runtime.mark_content_viewed("stu_1", "sess_1", "skill_orbital_timing")
    result = runtime.submit(
        learner_id="stu_1",
        session_id="sess_1",
        item_id="q1",
        answer_key="B",
        confidence_declared=0.9,
        help_level=3,
    )
    # Con 3 pistas, el peso es 0.1.
    from app.evidence_engine.mastery import evidence_weight
    from app.evidence_engine.ledger import Ledger

    entry = [e for e in runtime.ledger.all() if e.event_type == "quiz_answer_submitted"][0]
    assert evidence_weight(entry) == 0.1
