"""Fase c · semáforo de salud y daño recuperable."""
from __future__ import annotations

import copy

from app.competition.case import (
    COMPETITION_CASE,
    FEATURES,
    GRAVE_DAMAGE_PRODUCTION_LOSS,
    HEALTH_GREEN,
    HEALTH_YELLOW,
    capacity_risk,
    health_status,
    initial_shared_state,
    rocket_risk_probability,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, stage_rounds=None, seed=1, group_specs=None):
    specs = group_specs or [
        {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
        {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
    ]
    state = runtime.create_competition(
        competition_id="comp_c",
        cohort_id="coh_c",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_c",
        groups=specs,
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds=stage_rounds,
        seed=seed,
    )
    runtime.start(state)
    return state


def test_health_status_boundaries():
    assert health_status(HEALTH_GREEN) == "green"
    assert health_status(80.0) == "green"
    assert health_status(HEALTH_YELLOW) == "yellow"
    assert health_status(47.0) == "yellow"
    assert health_status(39.9) == "red"
    assert health_status(0.0) == "red"


def test_capacity_risk_gradual_yellow_then_red():
    assert capacity_risk(80.0) == 0.0
    yellow_low = capacity_risk(54.0)
    yellow_high = capacity_risk(40.0)
    assert 0.0 < yellow_low < yellow_high <= 0.25
    red = capacity_risk(0.0)
    assert red > yellow_high
    assert red <= 1.0


def test_rocket_risk_gradual():
    assert rocket_risk_probability(0.2) == 0.0
    yellow = rocket_risk_probability(0.40)
    assert 0.0 < yellow <= 0.25
    red = rocket_risk_probability(1.0)
    assert red > yellow


def test_round_payload_has_health_states():
    rt = make_runtime()
    state = make_competition(rt)
    state.groups["g1"].variables["estructura"] = 47.0
    payload = rt.get_round(state, "s1")
    health = payload["group"]["health"]
    assert health["estructura"]["status"] == "yellow"
    assert health["data"]["status"] in {"green", "yellow", "red"}
    assert health["energia"]["value"] == 20.0


def test_weak_signals_only_with_yellow_or_red():
    rt = make_runtime()
    state = make_competition(rt)
    g = state.groups["g1"]
    # Verde: sin señales.
    for lid in ("estructura", "talento"):
        g.variables[lid] = 90.0
    g.variables["rocket_risk"] = 0.10
    assert rt._weak_signals(g, "travesia") == []
    # Amarillo: aparece la señal de ensamblado.
    g.variables["estructura"] = 45.0
    signals = rt._weak_signals(g, "travesia")
    assert any(s["type"] == "assembly_failed" for s in signals)
    assert all(s["probability"] > 0.05 for s in signals)


def _force_grave_damage(seed=3):
    def setup(state):
        state.groups["g1"].variables["rocket_risk"] = 1.0
        state.groups["g1"].variables["production"] = 100.0
        state.groups["g1"].variables["budget"] = 50.0

    def check(state):
        return state.groups["g1"].flags.get("rocket_destroyed") is True

    for candidate in range(200):
        rt = make_runtime()
        state = make_competition(
            rt,
            stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
            seed=candidate,
        )
        setup(state)
        rt.advance_stage(state, force=True)
        if check(state):
            return rt, state
    raise AssertionError("ninguna semilla disparó el daño")


def test_grave_damage_keeps_group_in_play():
    rt, state = _force_grave_damage()
    g = state.groups["g1"]
    assert g.flags.get("grave_damage") is True
    assert g.finished is False
    assert g.variables["production"] == 50.0
    # 50 - 20 (baja) - 15 (daño) = 15
    assert g.variables["reputation"] == 15.0
    assert g.variables["deaths"] == 1.0
    # La reparación se cobró: 50 - 8 = 42.
    assert g.variables["budget"] == 42.0
    assert g.flags.get("investigation_rounds", 0) >= 1
    event = next(e for e in state.events if e["type"] == "rocket_exploded")
    assert event["recoverable"] is True
    assert event["production_loss"] == 50.0
    assert event["repair_cost"] == 8.0


def test_recoverable_damage_flag_can_be_disabled():
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "recoverable_damage": False}
    rt = make_runtime(case)
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1}, seed=7)
    g = state.groups["g1"]
    g.variables["rocket_risk"] = 1.0
    g.variables["production"] = 100.0
    rt.advance_stage(state, force=True)
    assert g.finished is True
    assert g.variables["production"] == 100.0
    assert g.variables["deaths"] == 4.0
