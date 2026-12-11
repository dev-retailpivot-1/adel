"""Fase b · líneas por etapa y alternativas B/C con trade-offs."""
from __future__ import annotations

import copy

from app.competition.case import (
    ALTERNATIVE_OPTIONS,
    COMPETITION_CASE,
    FEATURES,
    LINE_IDS,
    STAGE_LINE_IDS,
    VISIBLE_STAGE_LINE_IDS,
    initial_shared_state,
    stage_line_ids,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, stage_rounds=None, seed=1):
    state = runtime.create_competition(
        competition_id="comp_b",
        cohort_id="coh_b",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_b",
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


def test_features_activated():
    assert FEATURES["stage_specific_lines"] is True
    assert FEATURES["alternative_tradeoffs"] is True
    assert set(STAGE_LINE_IDS["minado"]) == set(LINE_IDS) | {"energia", "logistica"}
    assert len(VISIBLE_STAGE_LINE_IDS["vuelta"]) == 5
    assert "energia" not in VISIBLE_STAGE_LINE_IDS["travesia"]


def test_initial_state_has_new_capabilities():
    rt = make_runtime()
    state = make_competition(rt)
    v = state.groups["g1"].variables
    assert v["energia"] == 20.0
    assert v["logistica"] == 20.0
    assert v["projection_noise"] == 0.0
    assert v["return_slippage"] == 0.0


def test_travesia_keeps_base_lines():
    rt = make_runtime()
    state = make_competition(rt)
    payload = rt.get_round(state, "s1")
    assert [line["line_id"] for line in payload["lines"]] == list(LINE_IDS)


def _advance_to_stage(runtime, state, target_stage):
    guard = 0
    while state.rounds[-1].stage_id != target_stage and guard < 12:
        runtime.advance_stage(state, force=True)
        guard += 1
    assert state.rounds[-1].stage_id == target_stage


def test_minado_has_twelve_visible_lines():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    _advance_to_stage(rt, state, "minado")
    payload = rt.get_round(state, "s1")
    ids = [line["line_id"] for line in payload["lines"]]
    assert ids == list(STAGE_LINE_IDS["minado"])
    assert "energia" in ids and "logistica" in ids


def test_vuelta_shows_five_lines_but_resolves_all_active():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    _advance_to_stage(rt, state, "vuelta")
    payload = rt.get_round(state, "s1")
    visible = [line["line_id"] for line in payload["lines"]]
    assert visible == list(VISIBLE_STAGE_LINE_IDS["vuelta"])
    result = rt.resolve_round(state, force=True)
    # Las ocultas quedan en piloto automático y también resuelven.
    assert set(result.winners["g1"]) == set(STAGE_LINE_IDS["vuelta"])
    hidden = next(lid for lid in STAGE_LINE_IDS["vuelta"] if lid not in VISIBLE_STAGE_LINE_IDS["vuelta"])
    assert result.winners["g1"][hidden] in {"A", "B", "C"}
    assert state.rounds[-1].lines["g1"][hidden].votes == {}


def test_alternative_tradeoffs_apply_when_enabled():
    rt = make_runtime()
    state = make_competition(rt)
    opts = rt._stage_options("travesia", "data")
    data_c = next(o for o in opts if o["key"] == "C")
    assert data_c["effects"].get("projection_noise") == 0.25
    nav_c = next(o for o in rt._stage_options("travesia", "navegacion") if o["key"] == "C")
    assert nav_c["effects"].get("return_slippage") == 2.0
    lider_b = next(o for o in rt._stage_options("travesia", "liderazgo") if o["key"] == "B")
    assert lider_b["effects"].get("consensus_bonus") == 1.0


def test_alternative_tradeoffs_can_be_disabled():
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "alternative_tradeoffs": False}
    rt = make_runtime(case)
    opts = rt._stage_options("travesia", "data")
    data_c = next(o for o in opts if o["key"] == "C")
    assert "projection_noise" not in data_c["effects"]


def test_tie_conflict_costs_trust_unless_consensus():
    rt = make_runtime()
    state = make_competition(rt)
    g = state.groups["g1"]
    before = g.variables["team_trust"]
    rt.choose(state, "g1", "s1", "data", "A")  # finanzas (experto en data)
    rt.choose(state, "g1", "s2", "data", "B")
    line = state.rounds[0].lines["g1"]["data"]
    assert line.winner == "A" and line.majority is False
    assert g.variables["team_trust"] == before - 2.0

    # Con consensus_bonus (Liderazgo B) el empate no cuesta cohesión.
    rt2 = make_runtime()
    state2 = make_competition(rt2)
    g2 = state2.groups["g1"]
    g2.variables["consensus_bonus"] = 1.0
    before2 = g2.variables["team_trust"]
    rt2.choose(state2, "g1", "s1", "data", "A")
    rt2.choose(state2, "g1", "s2", "data", "B")
    assert g2.variables["team_trust"] == before2


def test_return_slippage_delays_arrival():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 3})
    g = state.groups["g1"]
    _advance_to_stage(rt, state, "vuelta")
    g.variables["return_slippage"] = 0.0
    rt._schedule_shipments(state, g)
    base_arrive = min(s["arrive_round"] for s in g.pending_shipments)
    g.variables["return_slippage"] = 1.0
    rt._schedule_shipments(state, g)
    slipped_arrive = min(s["arrive_round"] for s in g.pending_shipments)
    assert slipped_arrive == base_arrive + 1


def test_hot_lines_use_stage_visible_ids():
    from app.competition.case import hot_lines

    ids = VISIBLE_STAGE_LINE_IDS["vuelta"]
    assert set(hot_lines(0, ids)) <= set(ids)
    assert len(hot_lines(0, ids)) == 4
    assert hot_lines(0, ids) != hot_lines(1, ids)


def test_stage_line_ids_helper_defaults():
    assert stage_line_ids("minado") == list(STAGE_LINE_IDS["minado"])
    assert stage_line_ids("vuelta", visible=True) == list(VISIBLE_STAGE_LINE_IDS["vuelta"])
    assert stage_line_ids("inexistente") == list(LINE_IDS)
    # Cada línea nueva tiene alternativa con trade-off.
    assert "energia" in ALTERNATIVE_OPTIONS
    assert "logistica" in ALTERNATIVE_OPTIONS
