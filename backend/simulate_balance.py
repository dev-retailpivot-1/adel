"""Verificación de economía (Fase f, ampliada).

Simula partidas completas con grupos IA (cautelosa / agresiva / oportunista),
semillas fijas y sin base de datos, más **perfiles de estrés** (todo A, todo B,
todo C y aleatorio) jugados por jugadores humanos sintéticos con ruido en sus
predicciones.

Reporta por estrategia/perfil:
- deuda media, % de grupos con deuda y pico de deuda;
- % con explosión o daño grave y muertes medias;
- media y **varianza** de cada criterio del score;
- tasa de victoria con **intervalo de confianza Wilson 95 %**.

Uso:
    python simulate_balance.py --games 100 --seed 42
Salida:
    backend/reports/balance_latest.json y balance_latest.md
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import sys
from collections import defaultdict
from statistics import mean, pvariance
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.competition.case import COMPETITION_CASE, STAGES  # noqa: E402
from app.competition.runtime import CompetitionRuntime  # noqa: E402
from app.evidence_engine.ledger import Ledger  # noqa: E402
from app.evidence_engine.mastery import MasteryParams  # noqa: E402

STRATEGIES = ("cautious", "aggressive", "opportunist")
STRESS_PROFILES = ("todo_a", "todo_b", "todo_c", "random")
DEFAULT_STAGE_ROUNDS = {stage["id"]: stage["rounds"] for stage in STAGES}

# Jugadores sintéticos: error de predicción con semilla (calibración variable).
PREDICTION_NOISE = {
    "arrival_rounds": 2.0,   # desviación estándar en rondas
    "tons_pct": 0.30,        # error relativo en toneladas
    "npv": 25.0,             # desviación estándar en $M
}


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------

def wilson_interval(wins: int, games: int, z: float = 1.96) -> Tuple[float, float]:
    """Intervalo de confianza Wilson 95 % para una proporción (en %)."""
    if games <= 0:
        return (0.0, 0.0)
    p = wins / games
    denom = 1.0 + z * z / games
    center = (p + z * z / (2 * games)) / denom
    margin = z * math.sqrt(p * (1 - p) / games + z * z / (4 * games * games)) / denom
    return (round(max(0.0, center - margin) * 100.0, 1), round(min(1.0, center + margin) * 100.0, 1))


def _stats(values: List[float]) -> Dict[str, float]:
    if not values:
        return {"mean": 0.0, "min": 0.0, "max": 0.0, "variance": 0.0}
    return {
        "mean": round(mean(values), 2),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
        "variance": round(pvariance([float(v) for v in values]), 2),
    }


def _criteria_variance(rows: List[Dict[str, Any]]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for key in ("score", "npv", "seguridad", "reputacion", "calibracion"):
        values = [float(r[key]) for r in rows]
        out[key] = round(pvariance(values), 2) if values else 0.0
    return out


def _backfill_predictions(
    runtime: CompetitionRuntime,
    state,
    *,
    seed: int,
    noise: Dict[str, float],
) -> None:
    """Registra predicciones humanas sintéticas con ruido tras la partida.

    Así la calibración (y por tanto parte del score) varía entre partidas.
    """
    actual_npv = {
        gid: runtime._compute_npv(group) for gid, group in state.groups.items()
    }
    for gid, group in state.groups.items():
        for stage_id in DEFAULT_STAGE_ROUNDS:
            for member in group.members or [f"{gid}_syn"]:
                rng = random.Random(f"{seed}:prediction:{gid}:{member}:{stage_id}")
                arrival = group.first_arrival_round
                if arrival is None:
                    arrival = state.current_round + 5
                arrival = max(0, int(round(arrival + rng.gauss(0.0, noise["arrival_rounds"]))))
                tons = max(0.0, float(group.variables.get("sold", 0.0)) * (
                    1.0 + rng.gauss(0.0, noise["tons_pct"])
                ))
                npv = float(actual_npv[gid]) + rng.gauss(0.0, noise["npv"])
                runtime.predict(state, gid, member, stage_id, arrival, round(tons, 1), round(npv, 1))


def _row_from_ranking(state, runtime, row: Dict[str, Any], strategy: str) -> Dict[str, Any]:
    group = state.groups[row["group_id"]]
    return {
        "group_id": row["group_id"],
        "strategy": strategy,
        "rank": row["rank"],
        "score": row["score"],
        "npv": row["npv"],
        "seguridad": row["seguridad"],
        "reputacion": row["reputacion"],
        "calibracion": row["calibracion"],
        "debt": row["debt"],
        "budget": row["budget"],
        "revenue": row["revenue"],
        "sold": row["sold"],
        "deaths": row["deaths"],
        "finished": row["finished"],
        "grave_damage": bool(group.flags.get("grave_damage")),
        "cartel": bool(group.flags.get("cartel")),
        "production": group.variables.get("production", 0.0),
    }


def _final_metrics(state, runtime, strategy_of_group: Dict[str, str], winner_strategy: Optional[str]):
    ranking = runtime.get_ranking(state)["ranking"]
    rows = [_row_from_ranking(state, runtime, row, strategy_of_group[row["group_id"]]) for row in ranking]
    return {
        "status": state.status,
        "rounds_played": len(state.rounds),
        "winner_strategy": winner_strategy,
        "rows": rows,
        "explosion_groups": sum(1 for g in state.groups.values() if g.flags.get("rocket_destroyed")),
        "grave_groups": sum(1 for g in state.groups.values() if g.flags.get("grave_damage")),
        "damage_by_stage": {
            stage: sum(
                1 for e in state.events if e.get("type") == "rocket_exploded" and e.get("stage") == stage
            )
            for stage in DEFAULT_STAGE_ROUNDS
        },
    }


# ----------------------------------------------------------------------------
# Partidas
# ----------------------------------------------------------------------------

def run_game(
    seed: int,
    *,
    strategies=STRATEGIES,
    stage_rounds: Optional[Dict[str, int]] = None,
    case: Optional[Dict[str, Any]] = None,
    prediction_noise: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Partida mixta con grupos IA (cautelosa / agresiva / oportunista)."""
    noise = prediction_noise if prediction_noise is not None else PREDICTION_NOISE
    runtime = CompetitionRuntime(copy.deepcopy(case or COMPETITION_CASE), Ledger(), params=MasteryParams())
    rounds = dict(DEFAULT_STAGE_ROUNDS)
    if stage_rounds:
        rounds.update(stage_rounds)
    strategy_of_group: Dict[str, str] = {}
    groups = []
    for i in range(1, len(strategies) + 1):
        strategy = strategies[(i - 1) % len(strategies)]
        gid = f"g{i}"
        strategy_of_group[gid] = strategy
        groups.append(
            {
                "group_id": gid,
                "name": f"Grupo IA {i}",
                "members": [f"syn_{gid}"],
                "is_ai": True,
                "ai_strategy": strategy,
            }
        )
    state = runtime.create_competition(
        competition_id=f"sim_{seed}",
        cohort_id="sim_coh",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="sim_tea",
        groups=groups,
        deadline_minutes=1440,
        stage_rounds=rounds,
        seed=seed,
    )
    runtime.start(state)
    guard = 0
    while state.status == "active" and guard < 40:
        runtime.advance_stage(state, force=True)
        guard += 1
    _backfill_predictions(runtime, state, seed=seed, noise=noise)
    winner = runtime.get_ranking(state)["ranking"][0]
    winner_strategy = strategy_of_group.get(winner["group_id"])
    result = _final_metrics(state, runtime, strategy_of_group, winner_strategy)
    result["seed"] = seed
    return result


def _profile_choice(
    profile: str,
    options: List[Dict[str, Any]],
    context: Dict[str, Any],
    rng: random.Random,
) -> str:
    if profile == "todo_a":
        return "A"
    if profile == "todo_b":
        return "B"
    if profile == "todo_c":
        return "C"
    if profile == "random":
        return rng.choice(["A", "B", "C"])
    # Rivales cautelistas sintéticos
    from app.competition.agents import ai_decision

    return ai_decision("cautious", options, context)


def run_stress_game(
    profile: str,
    seed: int,
    *,
    case: Optional[Dict[str, Any]] = None,
    prediction_noise: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Un jugador sintético con el perfil de estrés contra dos rivales cautelosos."""
    if profile not in STRESS_PROFILES:
        raise ValueError(f"Perfil desconocido: {profile}")
    noise = prediction_noise if prediction_noise is not None else PREDICTION_NOISE
    runtime = CompetitionRuntime(copy.deepcopy(case or COMPETITION_CASE), Ledger(), params=MasteryParams())
    specs = [
        ("g1", profile, ["h1"]),
        ("g2", "cautious", ["h2"]),
        ("g3", "cautious", ["h3"]),
    ]
    groups = [
        {"group_id": gid, "name": name, "members": members, "is_ai": False}
        for gid, name, members in specs
    ]
    state = runtime.create_competition(
        competition_id=f"stress_{profile}_{seed}",
        cohort_id="sim_coh",
        lo_id="lo_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="sim_tea",
        groups=groups,
        deadline_minutes=1440,
        stage_rounds=dict(DEFAULT_STAGE_ROUNDS),
        seed=seed,
    )
    runtime.start(state)
    rng = random.Random(f"{seed}:{profile}")
    guard = 0
    while state.status == "active" and guard < 40:
        round_state = runtime._current_round(state)
        for gid, group_name, _members in specs:
            profile_for_group = group_name
            for line_id in runtime._visible_line_ids(round_state.stage_id):
                options = runtime._stage_options(round_state.stage_id, line_id)
                key = _profile_choice(
                    profile_for_group,
                    options,
                    {
                        "shared": state.shared,
                        "group": state.groups[gid].variables,
                        "line_id": line_id,
                        "stage_id": round_state.stage_id,
                        "seed": state.seed,
                        "group_id": gid,
                        "bid_scale": getattr(runtime, "cost_scale", 1.0),
                    },
                    rng,
                )
                try:
                    for member in state.groups[gid].members:
                        runtime.choose(state, gid, member, line_id, key)
                except ValueError:
                    pass
        runtime.advance_stage(state, force=True)
        guard += 1
    _backfill_predictions(runtime, state, seed=seed, noise=noise)
    ranking = runtime.get_ranking(state)["ranking"]
    winner = ranking[0]
    strategy_of_group = {gid: name for gid, name, _m in specs}
    result = _final_metrics(
        state,
        runtime,
        strategy_of_group,
        profile if winner["group_id"] == "g1" else "cautious",
    )
    result["seed"] = seed
    result["profile"] = profile
    result["profile_won"] = winner["group_id"] == "g1"
    return result


# ----------------------------------------------------------------------------
# Agregación
# ----------------------------------------------------------------------------

def _aggregate_rows(rows: List[Dict[str, Any]], wins: Dict[str, int], games: int) -> Dict[str, Any]:
    n = len(rows)
    debt_rows = [r for r in rows if r["debt"] > 0]
    grave_rows = [r for r in rows if r["grave_damage"]]
    return {
        "groups": n,
        "wins": wins,
        "win_pct": round(wins.get("__self__", 0) / games * 100.0, 1) if games else 0.0,
        "mean_debt": round(mean([float(r["debt"]) for r in rows]), 2) if rows else 0.0,
        "pct_with_debt": round(len(debt_rows) / n * 100.0, 1) if n else 0.0,
        "pct_with_grave_damage": round(len(grave_rows) / n * 100.0, 1) if n else 0.0,
        "mean_deaths": round(mean([float(r["deaths"]) for r in rows]), 2) if rows else 0.0,
        "mean_score": _stats([float(r["score"]) for r in rows])["mean"],
        "criteria_variance": _criteria_variance(rows),
        "score_distribution": {
            key: _stats([float(r[key]) for r in rows])
            for key in ("score", "npv", "seguridad", "reputacion", "calibracion")
        },
        "economy": {
            "mean_revenue": round(mean([float(r["revenue"]) for r in rows]), 2) if rows else 0.0,
            "mean_sold_tons": round(mean([float(r["sold"]) for r in rows]), 2) if rows else 0.0,
            "mean_production_tons": round(mean([float(r["production"]) for r in rows]), 2) if rows else 0.0,
        },
    }


def aggregate_mixed(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    all_rows = [row for result in results for row in result["rows"]]
    wins: Dict[str, int] = defaultdict(int)
    for result in results:
        if result["winner_strategy"]:
            wins[result["winner_strategy"]] += 1
    total_games = len(results)
    by_strategy: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in all_rows:
        by_strategy[row["strategy"]].append(row)

    strategy_stats = {}
    for strategy in STRATEGIES:
        rows = by_strategy.get(strategy, [])
        agg = _aggregate_rows(rows, {}, total_games)
        low, high = wilson_interval(wins[strategy], total_games)
        agg.update(
            {
                "wins": wins[strategy],
                "win_pct": round(wins[strategy] / total_games * 100.0, 1) if total_games else 0.0,
                "win_ci95": [low, high],
            }
        )
        strategy_stats[strategy] = agg

    debt_rows = [r for r in all_rows if r["debt"] > 0]
    total_groups = len(all_rows)
    max_win_pct = max((wins[s] / total_games * 100.0) for s in STRATEGIES) if total_games else 0.0
    by_stage_totals: Dict[str, int] = defaultdict(int)
    for result in results:
        for stage, count in result["damage_by_stage"].items():
            by_stage_totals[stage] += count

    return {
        "mode": "mixed_ai",
        "games": total_games,
        "strategy_stats": strategy_stats,
        "strategy_wins": {
            "counts": {s: wins[s] for s in STRATEGIES},
            "percent": {
                s: round(wins[s] / total_games * 100.0, 1) if total_games else 0.0
                for s in STRATEGIES
            },
            "ci95": {s: list(wilson_interval(wins[s], total_games)) for s in STRATEGIES},
            "max_pct": round(max_win_pct, 1),
            "balanced": max_win_pct <= 40.0,
        },
        "debt": {
            "groups_in_debt": len(debt_rows),
            "pct": round(len(debt_rows) / total_groups * 100.0, 1) if total_groups else 0.0,
            "mean_debt": round(mean([float(r["debt"]) for r in debt_rows]), 2) if debt_rows else 0.0,
        },
        "damage": {
            "explosion_groups": sum(r["explosion_groups"] for r in results),
            "grave_groups": sum(r["grave_groups"] for r in results),
            "events_by_stage": dict(by_stage_totals),
            "pct_groups_with_explosion": round(
                sum(r["explosion_groups"] for r in results) / total_groups * 100.0, 1
            )
            if total_groups
            else 0.0,
        },
        "score_distribution": {
            key: _stats([float(row[key]) for row in all_rows])
            for key in ("score", "npv", "seguridad", "reputacion", "calibracion")
        },
        "criteria_variance": _criteria_variance(all_rows),
        "economy": {
            "mean_revenue": round(mean([float(r["revenue"]) for r in all_rows]), 2) if all_rows else 0.0,
            "mean_sold_tons": round(mean([float(r["sold"]) for r in all_rows]), 2) if all_rows else 0.0,
            "mean_production_tons": round(mean([float(r["production"]) for r in all_rows]), 2) if all_rows else 0.0,
            "mean_budget": round(mean([float(r["budget"]) for r in all_rows]), 2) if all_rows else 0.0,
        },
        "rounds": _stats([float(r["rounds_played"]) for r in results]),
    }


def aggregate_stress(results_by_profile: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for profile, results in results_by_profile.items():
        rows = [row for result in results for row in result["rows"] if row["strategy"] == profile]
        wins = sum(1 for result in results if result.get("profile_won"))
        games = len(results)
        agg = _aggregate_rows(rows, {}, games)
        low, high = wilson_interval(wins, games)
        agg.update(
            {
                "wins": wins,
                "win_pct": round(wins / games * 100.0, 1) if games else 0.0,
                "win_ci95": [low, high],
            }
        )
        out[profile] = agg
    return out


# ----------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------

def to_markdown(mixed: Dict[str, Any], stress: Dict[str, Any]) -> str:
    lines = [
        "# Balance de economía · simulación ampliada",
        "",
        f"- Partidas mixtas IA: **{mixed['games']}** · perfiles de estrés: **{stress.get('todo_a', {}).get('groups', 0)}** cada uno",
        f"- Rondas por partida (media): {mixed['rounds']['mean']:.1f}",
        "",
        "## Estrategias IA (partidas mixtas)",
        "| Estrategia | Victorias | IC 95 % | Score | Deuda media | % con deuda | % daño grave | Var. NPV |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for strategy in STRATEGIES:
        s = mixed["strategy_stats"][strategy]
        lines.append(
            f"| {strategy} | {s['win_pct']} % | [{s['win_ci95'][0]}, {s['win_ci95'][1]}] | "
            f"{s['mean_score']} | {s['mean_debt']} $M | {s['pct_with_debt']} % | "
            f"{s['pct_with_grave_damage']} % | {s['criteria_variance']['npv']} |"
        )
    sw = mixed["strategy_wins"]
    lines += [
        f"- Máximo: **{sw['max_pct']} %** · equilibrado (≤40 %): {'sí' if sw['balanced'] else 'NO'}",
        "",
        "## Perfiles de estrés (humano sintético vs dos cautelosos)",
        "| Perfil | Victorias | IC 95 % | Score | Deuda media | % con deuda | % daño grave | Var. NPV |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for profile in STRESS_PROFILES:
        if profile not in stress:
            continue
        s = stress[profile]
        lines.append(
            f"| {profile} | {s['win_pct']} % | [{s['win_ci95'][0]}, {s['win_ci95'][1]}] | "
            f"{s['mean_score']} | {s['mean_debt']} $M | {s['pct_with_debt']} % | "
            f"{s['pct_with_grave_damage']} % | {s['criteria_variance']['npv']} |"
        )
    lines += [
        "",
        "## Deuda y daño globales (partidas mixtas)",
        f"- Grupos en deuda: {mixed['debt']['groups_in_debt']} ({mixed['debt']['pct']} %) · deuda media: {mixed['debt']['mean_debt']} $M",
        f"- Grupos con explosión: {mixed['damage']['explosion_groups']} ({mixed['damage']['pct_groups_with_explosion']} %)",
        f"- Eventos por etapa: {mixed['damage']['events_by_stage']}",
        "",
        "## Distribución del score por criterio (mixtas)",
        "| Criterio | Media | Varianza | Min | Max |",
        "|---|---|---|---|---|",
    ]
    for key, st in mixed["score_distribution"].items():
        lines.append(f"| {key} | {st['mean']} | {st['variance']} | {st['min']} | {st['max']} |")
    eco = mixed["economy"]
    lines += [
        "",
        "## Economía",
        f"- Ingresos medios: {eco['mean_revenue']} $M · toneladas medias: {eco['mean_sold_tons']} t",
        f"- Producción media: {eco['mean_production_tons']} t · presupuesto final medio: {eco['mean_budget']} $M",
    ]
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Simulación de balance de economía (ampliada)")
    parser.add_argument("--games", type=int, default=200, help="partidas mixtas IA")
    parser.add_argument("--stress-games", type=int, default=60, help="partidas por perfil de estrés")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cost-scale", type=float, default=None)
    parser.add_argument("--price-base", type=float, default=None)
    parser.add_argument("--outdir", default=os.path.join(os.path.dirname(__file__), "reports"))
    args = parser.parse_args()

    case = copy.deepcopy(COMPETITION_CASE)
    if args.cost_scale is not None:
        case["cost_scale"] = args.cost_scale
    if args.price_base is not None:
        case["price_base"] = args.price_base

    mixed_results = [run_game(args.seed + i, case=case) for i in range(args.games)]
    stress_results: Dict[str, List[Dict[str, Any]]] = {
        profile: [
            run_stress_game(profile, args.seed + 10000 + i, case=case)
            for i in range(args.stress_games)
        ]
        for profile in STRESS_PROFILES
    }

    mixed = aggregate_mixed(mixed_results)
    stress = aggregate_stress(stress_results)
    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "balance_latest.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {
                "report": {"mixed": mixed, "stress": stress},
                "mixed_games": mixed_results,
                "stress_games": stress_results,
            },
            fh,
            ensure_ascii=False,
            indent=2,
        )
    markdown = to_markdown(mixed, stress)
    with open(os.path.join(args.outdir, "balance_latest.md"), "w", encoding="utf-8") as fh:
        fh.write(markdown)
    print(markdown)
    print(f"\nJSON: {os.path.join(args.outdir, 'balance_latest.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
