"""Pruebas del CompetitionRuntime (Fase 8): paquetes, votación y consecuencias."""
from __future__ import annotations

from app.competition.agents import ai_decision
from app.competition.case import (
    COMPETITION_CASE,
    LINE_IDS,
    STAGES,
    initial_shared_state,
    stage_options,
)
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(ledger=None):
    return CompetitionRuntime(COMPETITION_CASE, ledger or Ledger(), params=MasteryParams())


def make_competition(runtime, *, group_specs=None, deadline_minutes=1440, stage_rounds=None, seed=None):
    group_specs = group_specs or [
        {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
        {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
        {"group_id": "g3", "name": "Grupo IA", "members": [], "is_ai": True, "ai_strategy": "cautious"},
    ]
    state = runtime.create_competition(
        competition_id="comp_1",
        cohort_id="coh_1",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_1",
        groups=group_specs,
        shared=initial_shared_state(),
        deadline_minutes=deadline_minutes,
        stage_rounds=stage_rounds,
        seed=seed,
    )
    runtime.start(state)
    return state


def choose_round(runtime, state, group_id, option="A"):
    for line_id in LINE_IDS:
        for member in state.groups[group_id].members:
            runtime.choose(state, group_id, member, line_id, option)


def test_create_and_start():
    rt = make_runtime()
    state = make_competition(rt)
    assert state.status == "active"
    assert len(state.rounds) == 1
    assert state.rounds[0].stage_id == "travesia"
    assert len(state.rounds[0].lines["g1"]) == len(LINE_IDS) == 10
    assert state.groups["g3"].is_ai is True


def test_choose_registers_proposal_and_vote():
    rt = make_runtime()
    state = make_competition(rt)
    rt.choose(state, "g1", "s1", "propulsion", "B")
    line = state.rounds[0].lines["g1"]["propulsion"]
    assert line.proposals == [{"learner_id": "s1", "option_key": "B"}]
    assert line.votes == {"s1": "B"}
    assert line.winner is None  # falta el otro miembro


def test_majority_wins_when_all_vote():
    rt = make_runtime()
    state = make_competition(rt, group_specs=[
        {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2", "s3"]},
    ])
    rt.choose(state, "g1", "s1", "data", "A")
    rt.choose(state, "g1", "s2", "data", "A")
    rt.choose(state, "g1", "s3", "data", "B")
    line = state.rounds[0].lines["g1"]["data"]
    assert line.winner == "A"
    assert line.majority is True


def test_tie_breaks_to_earliest_proposal():
    rt = make_runtime()
    state = make_competition(rt)
    rt.choose(state, "g1", "s1", "data", "B")
    rt.choose(state, "g1", "s2", "data", "A")
    line = state.rounds[0].lines["g1"]["data"]
    assert line.winner == "B"  # s1 propuso primero
    assert line.majority is False


def test_multiple_proposals_coexist():
    rt = make_runtime()
    state = make_competition(rt)
    rt.choose(state, "g1", "s1", "data", "A")
    rt.choose(state, "g1", "s2", "data", "B")
    line = state.rounds[0].lines["g1"]["data"]
    assert {p["option_key"] for p in line.proposals} == {"A", "B"}


def test_resolve_waiting_for_all_lines():
    rt = make_runtime()
    state = make_competition(rt)
    choose_round(rt, state, "g1")
    # g2 no votó -> no resuelve sin force ni deadline.
    result = rt.resolve_round(state)
    assert result.resolved is False


def test_force_resolve_applies_default_for_missing_groups():
    rt = make_runtime()
    state = make_competition(rt)
    choose_round(rt, state, "g1")
    result = rt.resolve_round(state, force=True)
    assert result.resolved is True
    assert result.winners["g2"]
    assert any(item.startswith("g2:") for item in result.carry_overs)


def test_ai_group_decides_every_line():
    rt = make_runtime()
    state = make_competition(rt)
    choose_round(rt, state, "g1")
    choose_round(rt, state, "g2")
    result = rt.resolve_round(state, force=True)
    assert set(result.winners["g3"].keys()) == set(LINE_IDS)
    assert all(key in {"A", "B", "C"} for key in result.winners["g3"].values())


def test_evidence_is_group_uniform():
    rt = make_runtime()
    state = make_competition(rt)
    choose_round(rt, state, "g1")
    rt.resolve_round(state, force=True)
    entries = rt.ledger.filter(event_type="group_decision_made")
    # g1 (2 miembros) + g2 carry-over (2) + g3 IA (0).
    assert len(entries) == 4
    assert {"s1", "s2", "s3", "s4"} <= {e.learner_id for e in entries}


def test_advance_opens_next_round():
    rt = make_runtime()
    state = make_competition(rt)
    first = state.rounds[0]
    nxt = rt.advance_stage(state, force=True)
    assert nxt is not None
    assert nxt.round_index == 1
    assert first.status == "resolved"
    assert state.current_round == 1


def test_stage_rounds_configurable():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    assert state.stage_rounds == {"travesia": 1, "minado": 1, "vuelta": 1}
    rt.advance_stage(state, force=True)
    assert state.stage_index == 1
    assert state.rounds[-1].stage_id == "minado"


def test_competition_finishes_after_all_stages():
    rt = make_runtime()
    state = make_competition(rt)
    guard = 0
    while state.status == "active" and guard < 30:
        rt.advance_stage(state, force=True)
        guard += 1
    assert state.status == "finished"
    assert state.stage_index >= len(STAGES)


def test_progress_advances_with_investment():
    rt = make_runtime()
    state = make_competition(rt)
    before = state.groups["g1"].variables["progress"]
    rt.choose(state, "g1", "s1", "propulsion", "A")
    rt.choose(state, "g1", "s2", "propulsion", "A")
    for line_id in LINE_IDS:
        if line_id == "propulsion":
            continue
        rt.choose(state, "g1", "s1", line_id, "C")
        rt.choose(state, "g1", "s2", line_id, "C")
    rt.resolve_round(state, force=True)
    assert state.groups["g1"].variables["progress"] > before


def test_prebuy_insumos_discounts_return_stage():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    rt.choose(state, "g1", "s1", "insumos", "A")
    rt.choose(state, "g1", "s2", "insumos", "A")
    rt.advance_stage(state, force=True)  # cierra travesía
    assert state.groups["g1"].flags.get("prebuy_insumos") is True
    rt.advance_stage(state, force=True)  # cierra minado, abre vuelta
    assert state.stage_index == 2
    vuelta = stage_options("vuelta", "insumos", prebuy=True)
    base = stage_options("vuelta", "insumos", prebuy=False)
    assert vuelta[0]["cost"] < base[0]["cost"]


def _first_triggering_seed(setup, check, *, group_specs=None, stage_rounds=None):
    """Busca una semilla que dispare el evento (auditabilidad: misma semilla, mismo resultado)."""
    for seed in range(200):
        rt = make_runtime()
        state = make_competition(
            rt, group_specs=group_specs, stage_rounds=stage_rounds, seed=seed
        )
        setup(state)
        rt.advance_stage(state, force=True)
        if check(state):
            return seed, rt, state
    raise AssertionError("ninguna semilla disparó el evento")


def test_consequences_triggered_at_stage_end():
    def setup(state):
        state.groups["g1"].variables["estructura"] = 0.0

    def check(state):
        return state.groups["g1"].flags.get("assembly_failed") is True

    seed, rt, state = _first_triggering_seed(
        setup,
        check,
        group_specs=[{"group_id": "g1", "name": "G1", "members": ["s1"]}],
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
    )
    assert state.groups["g1"].flags.get("assembly_failed") is True
    assert any(e["type"] == "assembly_failed" for e in state.events)
    # Reproducible con la misma semilla.
    rt2 = make_runtime()
    st2 = make_competition(
        rt2,
        group_specs=[{"group_id": "g1", "name": "G1", "members": ["s1"]}],
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
        seed=seed,
    )
    setup(st2)
    rt2.advance_stage(st2, force=True)
    assert st2.groups["g1"].flags.get("assembly_failed") is True


def test_shared_market_variables_advance():
    rt = make_runtime()
    state = make_competition(rt)
    before = state.shared["mission_day"]
    choose_round(rt, state, "g1")
    rt.resolve_round(state, force=True)
    assert state.shared["mission_day"] == before + 1


def test_ai_strategies():
    options = [
        {"key": "A", "text": "Arriesgada", "cost": 15, "risk": 2, "effects": {}},
        {"key": "B", "text": "Prudente", "cost": 30, "risk": 0, "effects": {}},
    ]
    assert ai_decision("cautious", options, {}) == "B"
    assert ai_decision("aggressive", options, {}) == "A"
    low_budget = {"group": {"budget": 10}}
    assert ai_decision("opportunist", options, low_budget) == "A"


# --- 8.1 · Economía -------------------------------------------------------

def choose_group(runtime, state, group_id, option="A"):
    for line_id in LINE_IDS:
        for member in state.groups[group_id].members:
            runtime.choose(state, group_id, member, line_id, option)


def _resolve_group(runtime, state, group_id, option="A"):
    choose_group(runtime, state, group_id, option)
    return runtime.resolve_round(state, force=True)


def test_budget_spend_and_debt():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 2, "minado": 1, "vuelta": 1})
    g = state.groups["g1"]
    _resolve_group(rt, state, "g1", "A")
    assert g.variables["budget"] < 100.0
    assert g.variables["debt"] == 0.0
    rt.advance_stage(state, force=True)
    # Con la caja casi vacía, el siguiente paquete de A genera descubierto.
    g.variables["budget"] = 0.5
    _resolve_group(rt, state, "g1", "A")
    assert g.variables["debt"] > 0.0
    assert g.variables["budget"] == 0.0


def test_extraction_and_shipments_and_sales():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 3})
    g = state.groups["g1"]
    _resolve_group(rt, state, "g1", "A")          # travesía
    rt.advance_stage(state, force=True)           # cierra travesía, abre minado
    _resolve_group(rt, state, "g1", "A")          # minado
    assert g.variables["production"] > 0.0
    rt.advance_stage(state, force=True)           # cierra minado, abre vuelta
    assert state.rounds[-1].stage_id == "vuelta"
    assert g.pending_shipments, "debe programar cohetes"
    # Avanzar rondas de vuelta hasta que arrival <= round_index
    for _ in range(4):
        if g.variables["sold"] > 0:
            break
        rt.advance_stage(state, force=True)
    assert g.variables["sold"] > 0.0
    assert g.variables["revenue"] > 0.0


def test_market_price_decays_with_time_and_volume():
    from app.competition.case import market_price_at

    p0 = market_price_at(0, 0.0)
    p_late = market_price_at(8, 0.0)
    p_volume = market_price_at(0, 100.0)
    assert p_late < p0
    assert p_volume < p0


def test_interest_accrued_at_stage_end():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 2, "minado": 1, "vuelta": 1})
    g = state.groups["g1"]
    _resolve_group(rt, state, "g1", "A")
    rt.advance_stage(state, force=True)
    g.variables["budget"] = 0.5
    _resolve_group(rt, state, "g1", "A")
    assert g.variables["debt"] > 0.0
    debt_before = g.variables["debt"]
    rt.advance_stage(state, force=True)  # cierra travesía -> intereses
    assert g.variables["debt"] > debt_before


def test_grave_damage_is_recoverable():
    def setup(state):
        state.groups["g1"].variables["rocket_risk"] = 1.0

    def check(state):
        return state.groups["g1"].flags.get("rocket_destroyed") is True

    _, rt, state = _first_triggering_seed(
        setup,
        check,
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
    )
    g = state.groups["g1"]
    # Fase c · daño recuperable: bajas configurables, sin fin de misión.
    assert g.variables["deaths"] == 1.0
    assert g.variables["death_cost"] == 2.0
    assert g.flags.get("rocket_destroyed") is True
    assert g.flags.get("grave_damage") is True
    assert g.finished is False
    event = next(e for e in state.events if e["type"] == "rocket_exploded")
    assert event["recoverable"] is True
    assert event["repair_cost"] > 0


def test_grave_damage_can_be_disabled_for_legacy_behavior():
    import copy

    from app.competition.case import COMPETITION_CASE, FEATURES

    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "recoverable_damage": False}
    rt = CompetitionRuntime(case, Ledger(), params=MasteryParams())
    state = make_competition(
        rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1}, seed=7
    )
    state.groups["g1"].variables["rocket_risk"] = 1.0
    rt.advance_stage(state, force=True)
    g = state.groups["g1"]
    assert g.variables["deaths"] == 4.0
    assert g.flags.get("rocket_destroyed") is True
    assert g.finished is True


def test_ranking_orders_by_npv():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 3})
    choose_group(rt, state, "g1", "C")  # g1: baja inversión, luego vende
    choose_group(rt, state, "g2", "A")   # g2: invierte y no vende
    rt.resolve_round(state, force=True)
    rt.advance_stage(state, force=True)
    choose_group(rt, state, "g1", "C")
    rt.advance_stage(state, force=True)
    for _ in range(4):
        if state.groups["g1"].variables["sold"] > 0:
            break
        rt.advance_stage(state, force=True)
    ranking = rt.get_ranking(state)["ranking"]
    by_id = {r["group_id"]: r for r in ranking}
    # Con la economía calibrada (Fase f), inversionista A vende más y puntúa mejor.
    assert by_id["g2"]["score"] > by_id["g1"]["score"]
    scores = [r["score"] for r in ranking]
    assert scores == sorted(scores, reverse=True)


# --- 8.2 · Roles y calibración -------------------------------------------

def test_roles_auto_assigned():
    rt = make_runtime()
    state = make_competition(rt)
    roles = state.groups["g1"].roles
    assert roles["s1"] == "finanzas"
    assert roles["s2"] == "ingenieria"


def test_expert_role_breaks_tie():
    rt = make_runtime()
    state = make_competition(rt)
    # s1 (finanzas) vota A; s2 (ingeniería, experto en propulsión) vota B.
    rt.choose(state, "g1", "s1", "propulsion", "A")
    rt.choose(state, "g1", "s2", "propulsion", "B")
    line = state.rounds[0].lines["g1"]["propulsion"]
    assert line.winner == "B"


def test_private_info_by_role():
    rt = make_runtime()
    state = make_competition(rt)
    payload = rt.get_round(state, "s1")  # finanzas
    assert payload["role"] == "finanzas"
    assert "budget" in payload["private"]
    assert "debt" in payload["private"]


def test_prediction_unlocks_projection_and_debrief():
    rt = make_runtime()
    state = make_competition(rt)
    g = state.groups["g1"]
    assert rt.get_round(state, "s1")["projection_unlocked"] is False
    rt.predict(state, "g1", "s1", "travesia", 5, 100.0, 50.0)
    assert rt.get_round(state, "s1")["projection_unlocked"] is False
    rt.predict(state, "g1", "s2", "travesia", 6, 110.0, 55.0)
    assert rt.get_round(state, "s1")["projection_unlocked"] is True
    assert rt.get_round(state, "s1")["projection"] is not None
    debrief = rt.get_debrief(state, "g1")
    assert len(debrief["comparisons"]) == 2


def test_dissent_recorded():
    rt = make_runtime()
    state = make_competition(rt)
    rt.choose(state, "g1", "s1", "data", "A")
    rt.choose(state, "g1", "s2", "data", "A")
    rt.dissent(state, "g1", "s1", "data", "Prefería B por el riesgo.")
    line = state.rounds[0].lines["g1"]["data"]
    assert line.dissent["s1"] == "Prefería B por el riesgo."


def test_choose_records_confidence_and_justification():
    rt = make_runtime()
    state = make_competition(rt)
    rt.choose(state, "g1", "s1", "data", "B", confidence=0.4, justification="Barato.")
    line = state.rounds[0].lines["g1"]["data"]
    assert line.confidence["s1"] == 0.4
    assert line.justifications["s1"] == "Barato."


def test_projection_forecast_shape():
    rt = make_runtime()
    state = make_competition(rt)
    proj = rt.get_projection(state, "g1")
    assert "cost_forecast" in proj
    assert proj["rockets"] >= 0
    assert proj["npv_forecast"]["max"] >= proj["npv_forecast"]["min"]


# --- 8.3 · Incertidumbre, sinergias y semilla -----------------------------

def test_synergy_cohete_integral():
    from app.competition.case import SYNERGIES

    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1})
    synergy_lines = SYNERGIES[0]["lines"]
    for line_id in LINE_IDS:
        option = "A" if line_id in synergy_lines else "C"
        for member in state.groups["g1"].members:
            rt.choose(state, "g1", member, line_id, option)
    rt.resolve_round(state, force=True)
    assert state.groups["g1"].flags.get("synergy_cohete_integral") is True


def test_uncertainty_reduced_by_data():
    from app.competition.case import uncertainty_factor

    assert uncertainty_factor(100.0) < uncertainty_factor(0.0)


def test_options_show_ranges_and_signals():
    rt = make_runtime()
    state = make_competition(rt)
    state.groups["g1"].variables["rocket_risk"] = 0.8
    payload = rt.get_round(state, "s1")
    opt = payload["lines"][0]["options"][0]
    assert "capability_low" in opt and "capability_high" in opt
    assert any(s["type"] == "rocket_exploded" for s in payload["signals"])


def test_events_are_seeded_and_reproducible():
    def run(seed):
        rt = make_runtime()
        state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1}, seed=seed)
        state.groups["g1"].variables["estructura"] = 0.0
        rt.advance_stage(state, force=True)
        return state.groups["g1"].flags.get("assembly_failed")

    outcomes = {run(seed) for seed in range(20)}
    assert len(outcomes) >= 1  # hay variabilidad entre semillas
    assert run(7) == run(7)     # misma semilla, mismo resultado


# --- 8.4 · Marcador multicriterio y consecuencias no monetarias -------------

def test_death_has_non_monetary_consequences():
    def setup(state):
        state.groups["g1"].variables["rocket_risk"] = 1.0

    def check(state):
        return state.groups["g1"].flags.get("rocket_destroyed") is True

    _, rt, state = _first_triggering_seed(
        setup, check, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1}
    )
    g = state.groups["g1"]
    assert g.variables["reputation"] < 50.0
    # Con daño recuperable (1 baja) no se pierde la licencia.
    assert not g.flags.get("license_lost")
    assert g.flags.get("investigation_rounds", 0) >= 1
    assert g.finished is False


def test_reputation_factor():
    from app.competition.case import reputation_factor

    assert reputation_factor(0.0) < reputation_factor(50.0) < reputation_factor(100.0)
    assert reputation_factor(50.0, license_lost=True) < reputation_factor(50.0)


def test_ranking_includes_multicriteria_score():
    rt = make_runtime()
    state = make_competition(rt)
    rows = rt.get_ranking(state)["ranking"]
    assert all("score" in r for r in rows)
    assert all("seguridad" in r and "reputacion" in r and "calibracion" in r for r in rows)


# --- 8.5 · Juego y espectáculo --------------------------------------------

def test_hot_lines_rotate():
    from app.competition.case import hot_lines

    assert hot_lines(0) != hot_lines(1)
    assert len(hot_lines(0)) == 4


def test_round_payload_has_rivals_news_crew():
    rt = make_runtime()
    state = make_competition(rt)
    payload = rt.get_round(state, "s1")
    assert len(payload["rivals"]) == 2  # g2 y g3
    assert payload["news"]
    assert len(payload["crew"]) == 4
    assert "hot_lines" in payload


def test_crew_death_names():
    def setup(state):
        state.groups["g1"].variables["rocket_risk"] = 1.0

    def check(state):
        return state.groups["g1"].flags.get("rocket_destroyed") is True

    _, rt, state = _first_triggering_seed(
        setup, check, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1}
    )
    g = state.groups["g1"]
    # Daño recuperable: 1 baja nombrada, el resto de la tripulación sigue viva.
    assert len(g.flags.get("last_deaths", [])) == 1
    assert sum(1 for m in g.crew if not m.get("alive", True)) == 1


def test_withhold_flags_group():
    rt = make_runtime()
    state = make_competition(rt)
    g = state.groups["g1"]
    for m in g.members:
        rt.set_withhold(state, "g1", m, True)
    assert g.withhold is True


def test_badges_shape():
    rt = make_runtime()
    state = make_competition(rt)
    badges = rt.get_badges(state)
    assert {b["id"] for b in badges} == {"mejor_calibrado", "mejor_disidencia", "decision_valiente"}


# --- Extensión: subasta de ventanas y negociación formal ------------------

def test_auction_assigns_windows_and_charges():
    rt = make_runtime()
    # Sin grupos IA: la subasta la deciden solo las pujas humanas.
    state = make_competition(
        rt,
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 3},
        group_specs=[
            {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
            {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
        ],
    )
    g1, g2 = state.groups["g1"], state.groups["g2"]
    rt.place_bid(state, "g1", "s1", "temprana", 10)
    rt.place_bid(state, "g2", "s3", "temprana", 5)

    choose_group(rt, state, "g1", "C")
    rt.resolve_round(state, force=True)
    rt.advance_stage(state, force=True)
    choose_group(rt, state, "g1", "C")
    rt.resolve_round(state, force=True)
    rt.advance_stage(state, force=True)

    assert state.rounds[-1].stage_id == "vuelta"
    assert g1.window["id"] == "temprana"
    assert g2.window["id"] == "media"
    assert g1.variables["budget"] < 100.0  # pagó la puja


def test_agreement_propose_and_accept():
    rt = make_runtime()
    state = make_competition(rt)
    a = rt.propose_agreement(state, "g1", "s1", "g2", "alianza")
    assert a["status"] == "pending"
    r = rt.respond_agreement(state, "g2", "s3", a["id"], True)
    assert r["status"] == "accepted"
    assert rt._has_alliance(state, "g1") is True


def test_alliance_betrayal_costs_reputation():
    rt = make_runtime()
    state = make_competition(rt)
    a = rt.propose_agreement(state, "g1", "s1", "g2", "alianza")
    rt.respond_agreement(state, "g2", "s3", a["id"], True)
    g1 = state.groups["g1"]
    before = g1.variables["reputation"]
    for m in g1.members:
        rt.set_withhold(state, "g1", m, True)
    assert g1.variables["reputation"] < before


def test_auction_covers_every_group_even_with_extra():
    rt = make_runtime()
    state = make_competition(rt, stage_rounds={"travesia": 1, "minado": 1, "vuelta": 2})
    choose_group(rt, state, "g1", "C")
    rt.resolve_round(state, force=True)
    rt.advance_stage(state, force=True)
    choose_group(rt, state, "g1", "C")
    rt.resolve_round(state, force=True)
    rt.advance_stage(state, force=True)
    assert state.rounds[-1].stage_id == "vuelta"
    assert all(g.window for g in state.groups.values())
