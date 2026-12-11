"""T2 · señal débil falsa (falso positivo determinista) y debrief que la revela."""
from __future__ import annotations

import copy

from app.competition.case import COMPETITION_CASE, FEATURES, FALSE_SIGNALS, initial_shared_state
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def make_runtime(case=None):
    return CompetitionRuntime(case or COMPETITION_CASE, Ledger(), params=MasteryParams())


def make_competition(runtime, *, seed):
    state = runtime.create_competition(
        competition_id=f"comp_fs_{seed}",
        cohort_id="coh_fs",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_fs",
        groups=[{"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]}],
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds={"travesia": 5, "minado": 5, "vuelta": 3},
        seed=seed,
    )
    runtime.start(state)
    return state


def _seed_with_false_signal():
    for seed in range(200):
        rt = make_runtime()
        state = make_competition(rt, seed=seed)
        rt.advance_stage(state, force=True)  # abre Travesía ronda 2 (índice 1)
        payload = rt.get_round(state, "s1")
        if any(s.get("type") == "false_signal" for s in payload["signals"]):
            return seed, rt, state, payload
    raise AssertionError("ninguna semilla generó la señal falsa de T2")


def test_t2_false_signal_is_deterministic_and_revealed_in_debrief():
    seed, rt, state, payload = _seed_with_false_signal()
    false = next(s for s in payload["signals"] if s.get("type") == "false_signal")
    assert false["signal"]
    assert false["assessment"] is None  # durante la ronda no se revela

    # Misma semilla -> misma señal.
    rt2 = make_runtime()
    state2 = make_competition(rt2, seed=seed)
    rt2.advance_stage(state2, force=True)
    payload2 = rt2.get_round(state2, "s1")
    false2 = next(s for s in payload2["signals"] if s.get("type") == "false_signal")
    assert false2["signal"] == false["signal"]

    # El debrief revela que era ruido.
    rt.resolve_round(state, force=True)
    causal = rt.get_debrief(state, "g1")["causal"]
    t2 = next(c for c in causal if c["stage_id"] == "travesia" and c["stage_round"] == 1)
    noises = [s for s in t2["signals"] if not s["was_real"]]
    assert noises and noises[0]["assessment"] == "ruido"


def test_other_rounds_do_not_invent_false_signals():
    rt = make_runtime()
    state = make_competition(rt, seed=5)
    payload = rt.get_round(state, "s1")  # T1
    assert all(s.get("type") != "false_signal" for s in payload["signals"])
    assert set(FALSE_SIGNALS) == {"travesia"}
    assert all(e["stage_round"] == 1 for e in FALSE_SIGNALS["travesia"])


def test_false_signal_can_be_disabled():
    case = copy.deepcopy(COMPETITION_CASE)
    case["features"] = {**FEATURES, "false_signals": False}
    rt = make_runtime(case)
    state = make_competition(rt, seed=42)
    rt.advance_stage(state, force=True)
    payload = rt.get_round(state, "s1")
    assert all(s.get("type") != "false_signal" for s in payload["signals"])
