"""Fase e · score rebalanceado, debrief causal y reflexión final."""
from __future__ import annotations

import copy

from app.competition.case import (
    COMPETITION_CASE,
    FEATURES,
    LEGACY_SCORE_WEIGHTS,
    SCORE_WEIGHTS,
    initial_shared_state,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, stage_rounds=None, seed=1):
    state = runtime.create_competition(
        competition_id="comp_e",
        cohort_id="coh_e",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_e",
        groups=[
            {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
            {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
        ],
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds=stage_rounds,
        seed=seed,
    )
    runtime.start(state)
    return state


def test_score_weights_rebalanced_and_gated():
    assert SCORE_WEIGHTS == {"npv": 0.40, "seguridad": 0.20, "reputacion": 0.15, "calibracion": 0.25}
    rt = make_runtime()
    assert rt.score_weights == SCORE_WEIGHTS
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "score_rebalance": False}
    legacy = CompetitionRuntime(case, Ledger(), params=MasteryParams())
    assert legacy.score_weights == LEGACY_SCORE_WEIGHTS


def test_ranking_reports_weights():
    rt = make_runtime()
    state = make_competition(rt)
    rows = rt.get_ranking(state)["ranking"]
    assert all(row["weights"]["npv"] == 0.40 for row in rows)


def _resolve_first_round(rt, state):
    for member in state.groups["g1"].members:
        rt.choose(state, "g1", member, "data", "B")
    rt.resolve_round(state, force=True)
    return state


def test_debrief_has_causal_chain_and_narrative():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 2, "minado": 1, "vuelta": 1})
    _resolve_first_round(rt, state)
    debrief = rt.get_debrief(state, "g1")
    assert len(debrief["causal"]) == 1
    entry = debrief["causal"][0]
    assert entry["stage_id"] == "travesia"
    assert entry["decisions"]["data"] == "B"
    assert "estructura" in entry["capabilities"]
    assert entry["result"]["spend"] >= 0
    assert entry["debrief_question"]
    assert set(entry["narrative"]) == {
        "what_happened",
        "why",
        "key_decision",
        "reflection_question",
    }


def test_causal_debrief_can_be_disabled():
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "causal_debrief": False}
    rt = make_runtime(case)
    state = make_competition(rt)
    _resolve_first_round(rt, state)
    assert rt.get_debrief(state, "g1")["causal"] == []


def _go_to_vuelta(rt, state):
    guard = 0
    while state.rounds[-1].stage_id != "vuelta" and guard < 12:
        rt.advance_stage(state, force=True)
        guard += 1
    assert state.rounds[-1].stage_id == "vuelta"


def test_final_reflection_saved_with_badges():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    # Predicción para que exista insignia de calibración.
    rt.predict(state, "g1", "s1", "travesia", 8, 50.0, 40.0)
    _go_to_vuelta(rt, state)
    decisions = [
        {"decision": "Comprar menos al inicio", "why": "Me quedé sin colchón."},
        {"decision": "Invertir en comunicación", "why": "Perdimos la línea por corto."},
        {"decision": "Esperar a la ventana temprana", "why": "La puja no compensaba."},
    ]
    reflection = rt.submit_final_reflection(state, "g1", "s1", decisions)
    assert reflection["learner_id"] == "s1"
    assert len(reflection["decisions"]) == 3
    stored = rt.get_reflections(state)
    assert any(r["learner_id"] == "s1" for r in stored)
    # Insignias enlazadas si el estudiante tiene alguna.
    row = next(r for r in stored if r["learner_id"] == "s1")
    assert isinstance(row["badges"], list)
    # Evidencia registrada en el ledger.
    assert rt.ledger.filter(event_type="final_reflection_submitted")


def test_final_reflection_validation():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    _go_to_vuelta(rt, state)
    try:
        rt.submit_final_reflection(state, "g1", "s1", [{"decision": "x", "why": "y"}])
        raise AssertionError("faltan decisiones")
    except ValueError:
        pass
    try:
        rt.submit_final_reflection(
            state,
            "g1",
            "s9",
            [{"decision": "a", "why": "b"}] * 3,
        )
        raise AssertionError("estudiante ajeno")
    except ValueError:
        pass
