"""Pruebas de la simulación de caso."""
from __future__ import annotations

import pytest

from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams
from app.simulation.cases import SIMULATION_CASE
from app.simulation.runtime import SimulationRuntime


@pytest.fixture
def runtime():
    return SimulationRuntime(SIMULATION_CASE, Ledger(), params=MasteryParams())


def test_start(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    assert state.act == 1
    assert state.decision_index == 0
    assert state.variables["budget"] == 100


def test_get_current_decision(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    decision = runtime.get_current_decision(state)
    assert decision["id"] == "D1.1"
    assert len(decision["options"]) == 3


def test_submit_decision_applies_effects(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    # Opción B: cohete avanzado, reduce el riesgo. La predicción correcta es "Reducirá el riesgo".
    result = runtime.submit_decision(state, "B", prediction="Reducirá el riesgo")
    assert result.effects_applied["budget"] == -50
    assert result.variables_after["budget"] == 50
    assert result.prediction_accuracy == "accurate"


def test_prediction_evaluation(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    result = runtime.submit_decision(state, "A", prediction="Reducirá el riesgo")
    # A básico aumenta el riesgo; predecir reducción es incorrecto
    assert result.prediction_accuracy == "inaccurate"


def test_act_completion(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    for i in range(4):
        result = runtime.submit_decision(state, "A")
    assert result.act_completed is True
    assert result.simulation_completed is False
    assert state.act == 2


def test_simulation_completion(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    for act in range(3):
        for i in range(4 if act < 2 else 3):
            result = runtime.submit_decision(state, "A")
    assert result.simulation_completed is True
    assert state.completed is True
    assert state.outcome is not None
    assert "verdict" in state.outcome


def test_events_recorded(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    runtime.submit_decision(state, "A", prediction="Algo pasará")
    events = runtime.ledger.filter(learner_id="stu_1", event_type="simulation_decision_made")
    assert len(events) == 1
    preds = runtime.ledger.filter(learner_id="stu_1", event_type="simulation_prediction_made")
    assert len(preds) == 1


def test_bounds_are_respected(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    # Comprar combustible barato muchas veces no debe bajar de 0
    state.variables["fuel_stock"] = 5
    runtime.submit_decision(state, "B")
    assert state.variables["fuel_stock"] >= 0


def test_debrief(runtime):
    state = runtime.start("stu_1", "lo_asteroid_01", "sess_1")
    runtime.submit_decision(state, "A")
    debrief = runtime.debrief(state)
    assert "decisions" in debrief
    assert "final_variables" in debrief
