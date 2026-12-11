"""Fase d · interacción temprana entre grupos."""
from __future__ import annotations

from app.competition.agents import (
    ai_interchange_response,
    ai_supply_choice,
    ai_withhold,
)
from app.competition.case import (
    COMPETITION_CASE,
    INTERCHANGE_EFFECTS,
    SUPPLY_LOTS,
    initial_shared_state,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, stage_rounds=None, seed=1, group_specs=None):
    specs = group_specs or [
        {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
        {"group_id": "g2", "name": "Gupo 2", "members": ["s3", "s4"]},
    ]
    state = runtime.create_competition(
        competition_id="comp_d",
        cohort_id="coh_d",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_d",
        groups=specs,
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds=stage_rounds,
        seed=seed,
    )
    runtime.start(state)
    return state


def advance(rounds):
    def _advance(runtime, state):
        for _ in range(rounds):
            runtime.advance_stage(state, force=True)
        return state

    return _advance


# --- T3 · mercado de insumos ------------------------------------------------

def test_supply_bid_only_open_in_travesia_round_3():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 5, "minado": 1, "vuelta": 1})
    try:
        rt.place_supply_bid(state, "g1", "s1", SUPPLY_LOTS[0]["id"])
        raise AssertionError("no debería estar abierto")
    except ValueError:
        pass
    advance(2)(rt, state)
    result = rt.place_supply_bid(state, "g1", "s1", "lote_40")
    assert result["group_bid"] == "lote_40"


def test_supply_market_assigns_and_charges():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 5, "minado": 1, "vuelta": 1})
    advance(2)(rt, state)
    g1 = state.groups["g1"]
    budget_before = g1.variables["budget"]
    rt.place_supply_bid(state, "g1", "s1", "lote_40")
    assigned = rt.resolve_supply_market(state, state.rounds[-1])
    assert assigned.get("g1") == "lote_40"
    assert g1.flags.get("prebuy_insumos_strong") is True
    assert g1.variables["budget"] == budget_before - SUPPLY_LOTS[0]["price"]
    assert any(e["type"] == "supply_market_resolved" for e in state.events)


def test_supply_strong_discount_beats_prebuy():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 5, "minado": 1, "vuelta": 1})
    advance(2)(rt, state)
    g1 = state.groups["g1"]
    g1.flags["prebuy_insumos"] = True
    rt.place_supply_bid(state, "g1", "s1", "lote_20")
    rt.resolve_supply_market(state, state.rounds[-1])
    assert rt._prebuy_discount(g1) == 0.15


def test_ai_groups_participate_in_supply_market():
    lots = [
        {"id": "a", "units": 10, "price": 1.0},
        {"id": "b", "units": 20, "price": 2.0},
    ]
    assert ai_supply_choice("cautious", lots, {"group": {"budget": 100.0}}) == "a"
    assert ai_supply_choice("aggressive", lots, {"group": {"budget": 100.0}}) == "b"
    assert ai_supply_choice("opportunist", lots, {"group": {"budget": 10.0}}) == "a"
    assert ai_supply_choice("cautious", lots, {"group": {"budget": 0.5}}) is None


# --- M2 · intercambio entre rivales ----------------------------------------

def test_interchange_offers_created_in_minado_round_2():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 5, "vuelta": 1})
    advance(2)(rt, state)  # travesía -> minado r0 -> minado r1
    assert state.rounds[-1].stage_id == "minado"
    assert state.rounds[-1].stage_round == 1
    offers = [a for a in state.agreements if a["kind"] == "intercambio"]
    assert len(offers) >= 1
    assert all(a["status"] == "pending" for a in offers)
    assert {a["meta"]["offer_kind"] for a in offers} <= {"repuestos", "informacion"}


def test_accepting_interchange_applies_effects_to_both():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 5, "vuelta": 1})
    advance(2)(rt, state)
    offer = next(a for a in state.agreements if a["kind"] == "intercambio")
    g1, g2 = state.groups["g1"], state.groups["g2"]
    fuel_before = g1.variables["fuel_stock"]
    rt.respond_agreement(state, "g2", "s3", offer["id"], True)
    delta = INTERCHANGE_EFFECTS[offer["meta"]["offer_kind"]]["fuel_stock"]
    assert g1.variables["fuel_stock"] == fuel_before + delta
    assert g2.variables["fuel_stock"] == fuel_before + delta
    assert g1.flags.get(f"intel_{g2.group_id}") is True


def test_ai_interchange_strategy_is_auditable():
    repuestos = {"fuel_stock": 6.0}
    assert ai_interchange_response("cautious", "repuestos", {"group": {}}) is True
    assert ai_interchange_response("aggressive", "informacion", {"group": {}}) is False
    assert ai_interchange_response("aggressive", "repuestos", {"group": {"fuel_stock": 10.0}}) is True
    assert repuestos["fuel_stock"] > 0


# --- M4 · estimaciones de producción rival ---------------------------------

def test_production_estimates_visible_in_minado_round_4():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 5, "vuelta": 1})
    advance(4)(rt, state)  # -> minado r3
    assert state.rounds[-1].stage_round == 3
    payload = rt.get_round(state, "s1")
    rivals = {r["group_id"]: r for r in payload["rivals"]}
    assert "production_estimate" in rivals["g2"]
    assert rivals["g2"]["production_estimate_exact"] is False
    # Con información intercambiada, la estimación es exacta.
    state.groups["g1"].flags["intel_g2"] = True
    payload2 = rt.get_round(state, "s1")
    rival2 = next(r for r in payload2["rivals"] if r["group_id"] == "g2")
    actual = state.groups["g2"].variables["production"]
    assert rival2["production_estimate_exact"] is True
    assert abs(rival2["production_estimate"] - actual) < 0.15


# --- V2 · retención visible -------------------------------------------------

def test_rival_withhold_is_visible_in_vuelta():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 2})
    advance(3)(rt, state)
    assert state.rounds[-1].stage_id == "vuelta"
    state.groups["g2"].withhold = True
    payload = rt.get_round(state, "s1")
    rival = next(r for r in payload["rivals"] if r["group_id"] == "g2")
    assert rival["withhold"] is True


def test_ai_withhold_strategy():
    assert ai_withhold("aggressive", {"stage_round": 2}) is False
    # Nadie inicia solo: solo se suman a un cártel ya en marcha.
    assert ai_withhold("cautious", {"withholding": 0, "stage_round": 0}) is False
    assert ai_withhold("cautious", {"withholding": 1, "stage_round": 0}) is True
    assert ai_withhold("opportunist", {"withholding": 1, "market_price": 0.9, "stage_round": 0}) is True
    assert ai_withhold("opportunist", {"withholding": 0, "market_price": 1.0, "stage_round": 0}) is False
    assert ai_withhold("opportunist", {"withholding": 1, "market_price": 1.5, "stage_round": 0}) is False
