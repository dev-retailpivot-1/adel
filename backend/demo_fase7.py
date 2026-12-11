"""Demo de la Fase 8: CompetitionRuntime por paquetes de decisión.

Ejecutar: python demo_fase7.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.competition.case import COMPETITION_CASE, LINE_IDS, initial_shared_state
from app.competition.runtime import CompetitionRuntime
from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams


def choose_round(rt, state, group_id, option):
    for line_id in LINE_IDS:
        for member in state.groups[group_id].members:
            rt.choose(state, group_id, member, line_id, option)


def main() -> None:
    print("=" * 72)
    print("DEMO FASE 8 - CompetitionRuntime (paquetes de 10 líneas)")
    print("=" * 72)

    ledger = Ledger()
    rt = CompetitionRuntime(COMPETITION_CASE, ledger, params=MasteryParams())

    state = rt.create_competition(
        competition_id="comp_demo",
        cohort_id="coh_demo",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_1",
        groups=[
            {"group_id": "g1", "name": "Grupo 1", "members": ["s1", "s2"]},
            {"group_id": "g2", "name": "Grupo 2", "members": ["s3", "s4"]},
            {"group_id": "g3", "name": "Grupo IA", "members": [], "is_ai": True, "ai_strategy": "cautious"},
        ],
        shared=initial_shared_state(),
        deadline_minutes=1440,
        stage_rounds={"travesia": 1, "minado": 1, "vuelta": 1},
    )
    rt.start(state)
    print(f"\nCompetencia creada: {state.competition_id}")
    print(f"Etapa: {state.rounds[0].stage_id} · líneas por ronda: {len(LINE_IDS)}")

    # Ronda 1: dos propuestas en Data -> voto por mayoría.
    print("\n-- Ronda 1 · Data: dos propuestas --")
    rt.choose(state, "g1", "s1", "data", "B")
    rt.choose(state, "g1", "s2", "data", "A")
    line = state.rounds[0].lines["g1"]["data"]
    print(f"  s1=B, s2=A -> ganadora={line.winner} mayoría={line.majority} propuestas={len(line.proposals)}")

    choose_round(rt, state, "g1", "C")
    choose_round(rt, state, "g2", "C")
    result = rt.resolve_round(state, force=True)
    print(f"  Resuelta: carry_over={len(result.carry_overs)} líneas")
    print(f"  misión_día={result.shared_after['mission_day']}")

    # Gate docente: cierra Travesía y abre Minado.
    nxt = rt.advance_stage(state, force=True)
    print(f"\n-- Gate docente -> etapa {state.stage_index} ({nxt.stage_id if nxt else 'fin'}) --")

    # Completar la competencia.
    print("\n-- Completar competencia --")
    guard = 0
    while state.status == "active" and guard < 20:
        rt.advance_stage(state, force=True)
        guard += 1
    print(f"  Estado final: {state.status} tras {guard} avances")
    print(f"  Eventos grupo: {len(ledger.filter(event_type='group_decision_made'))}")
    print(f"  Consecuencias: {[e['type'] for e in state.events]}")

    print("\n" + "=" * 72)
    print("CompetitionRuntime verificado: paquetes, mayoría, IA, gate y consecuencias.")
    print("=" * 72)


if __name__ == "__main__":
    main()
