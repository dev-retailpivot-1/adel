"""Fase a · configuración por ronda: objetivo, evento y pregunta de debrief."""
from __future__ import annotations

import copy

from app.competition.case import (
    COMPETITION_CASE,
    FEATURES,
    ROUND_CONFIG,
    initial_shared_state,
    round_config,
)
from app.competition.experience import (
    build_round_narrative,
    generate_round_narrative,
    validate_narrative_numbers,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, stage_rounds=None):
    state = runtime.create_competition(
        competition_id="comp_a",
        cohort_id="coh_a",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_a",
        groups=[
            {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
            {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
        ],
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds=stage_rounds,
        seed=1,
    )
    runtime.start(state)
    return state


def test_round_config_content_per_stage():
    assert len(ROUND_CONFIG["travesia"]) == 5
    assert len(ROUND_CONFIG["minado"]) == 5
    assert len(ROUND_CONFIG["vuelta"]) == 3
    for stage in ("travesia", "minado", "vuelta"):
        for cfg in ROUND_CONFIG[stage]:
            assert cfg["learning_goal"]
            assert cfg["event"]
            assert cfg["debrief_question"]
    # Contenido concreto pedido por el diseño.
    assert "asimétrica" in ROUND_CONFIG["travesia"][0]["learning_goal"]
    assert "ruido" in ROUND_CONFIG["travesia"][1]["learning_goal"]
    assert "intertemporal" in ROUND_CONFIG["travesia"][2]["learning_goal"]
    assert "30 %" in ROUND_CONFIG["minado"][0]["learning_goal"]
    assert "cártel" in ROUND_CONFIG["vuelta"][1]["learning_goal"]


def test_round_config_out_of_range_reuses_last():
    cfg = round_config("vuelta", 99)
    assert cfg["stage_round"] == 99
    assert cfg["learning_goal"] == ROUND_CONFIG["vuelta"][-1]["learning_goal"]
    assert round_config("inexistente", 0)["learning_goal"] == ""


def test_get_round_exposes_learning_goal_event_debrief():
    rt = make_runtime()
    state = make_competition(rt)
    payload = rt.get_round(state, "s1")
    assert payload["learning_goal"] == ROUND_CONFIG["travesia"][0]["learning_goal"]
    assert payload["event"] == ROUND_CONFIG["travesia"][0]["event"]
    assert payload["debrief_question"] == ROUND_CONFIG["travesia"][0]["debrief_question"]
    assert payload["round_config"]["stage_id"] == "travesia"


def test_learning_goal_flag_can_be_disabled():
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "round_learning_goals": False}
    rt = make_runtime(case)
    state = make_competition(rt)
    payload = rt.get_round(state, "s1")
    assert payload["learning_goal"] == ""
    assert payload["event"] == ""
    assert payload["debrief_question"] == ""
    assert payload["round_config"] is None


def test_get_status_includes_current_round_config():
    rt = make_runtime()
    state = make_competition(rt)
    status = rt.get_status(state)
    assert status["current_round_config"]["stage_id"] == "travesia"
    assert status["current_round_config"]["learning_goal"]


def test_case_carries_features_and_round_config():
    assert COMPETITION_CASE["features"]["round_learning_goals"] is True
    assert COMPETITION_CASE["round_config"]["travesia"][0]["learning_goal"]


# --- Narrativa por ronda ----------------------------------------------------

SAMPLE_ROUND = {
    "stage_id": "travesia",
    "stage_round": 0,
    "learning_goal": "Decidir con información asimétrica.",
    "event": "Briefing de misión.",
    "debrief_question": "¿Qué dato te faltó?",
    "spend": 44.0,
    "variables": {
        "budget": 56.0,
        "debt": 0.0,
        "progress": 30.0,
        "production": 0.0,
        "sold": 0.0,
        "revenue": 0.0,
        "npv": -44.0,
        "reputation": 50.0,
        "deaths": 0.0,
    },
    "decisions": {"data": {"winner": "A", "capability": 22.0, "cost": 9.0}},
    "events": [
        {"type": "assembly_failed", "message": "El ensamblado falla.", "probability": 0.4, "roll": 0.2}
    ],
    "capabilities": {"estructura": 18.0, "talento": 22.0},
}


def test_build_round_narrative_is_deterministic_and_data_only():
    first = build_round_narrative(SAMPLE_ROUND)
    second = build_round_narrative(copy.deepcopy(SAMPLE_ROUND))
    assert first == second
    assert set(first) == {"what_happened", "why", "key_decision", "reflection_question"}
    assert "Briefing de misión." in first["what_happened"]
    assert "44.0 $M" in first["what_happened"]
    assert validate_narrative_numbers(first, SAMPLE_ROUND, extra_allowed=[1]) is True


def test_validate_narrative_numbers_rejects_invented_figures():
    bad = dict(build_round_narrative(SAMPLE_ROUND))
    bad["what_happened"] = "El grupo ganó 999 $Mextra."
    assert validate_narrative_numbers(bad, SAMPLE_ROUND, extra_allowed=[1]) is False


def test_generate_round_narrative_falls_back_without_llm():
    narrative = generate_round_narrative(SAMPLE_ROUND)
    assert narrative == build_round_narrative(SAMPLE_ROUND)
