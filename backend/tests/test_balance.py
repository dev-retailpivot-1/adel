"""Fase f · verificación de economía (guarden) y invariantes del simulador."""
from __future__ import annotations

from simulate_balance import (
    STRATEGIES,
    STRESS_PROFILES,
    aggregate_mixed,
    aggregate_stress,
    run_game,
    run_stress_game,
    wilson_interval,
)


def test_run_game_is_deterministic():
    first = run_game(7)
    second = run_game(7)
    assert first["rows"] == second["rows"]
    assert first["winner_strategy"] == second["winner_strategy"]


def test_run_game_completes_and_reports_groups():
    result = run_game(3)
    assert result["status"] == "finished"
    assert result["rounds_played"] >= 10
    assert len(result["rows"]) == 3
    assert {row["strategy"] for row in result["rows"]} == set(STRATEGIES)


def test_stress_profiles_complete_and_are_labelled():
    for profile in STRESS_PROFILES:
        result = run_stress_game(profile, seed=9)
        assert result["profile"] == profile
        assert result["status"] == "finished"
        assert any(row["strategy"] == profile for row in result["rows"])
        assert len(result["rows"]) == 3


def test_aggregate_mixed_shape_has_new_metrics():
    results = [run_game(100 + i) for i in range(6)]
    report = aggregate_mixed(results)
    assert set(report["strategy_stats"]) == set(STRATEGIES)
    for stats in report["strategy_stats"].values():
        assert "pct_with_debt" in stats
        assert "pct_with_grave_damage" in stats
        assert "criteria_variance" in stats
        assert len(stats["win_ci95"]) == 2
    assert "criteria_variance" in report
    assert set(report["damage"]) >= {"explosion_groups", "grave_groups", "events_by_stage"}


def test_aggregate_stress_shape():
    by_profile = {
        profile: [run_stress_game(profile, seed=200 + i) for i in range(4)]
        for profile in STRESS_PROFILES
    }
    stress = aggregate_stress(by_profile)
    assert set(stress) == set(STRESS_PROFILES)
    for stats in stress.values():
        assert "pct_with_debt" in stats
        assert "pct_with_grave_damage" in stats
        assert "criteria_variance" in stats
        assert len(stats["win_ci95"]) == 2


def test_wilson_interval_sanity():
    low, high = wilson_interval(0, 100)
    assert low == 0.0 and high > 0.0
    low, high = wilson_interval(100, 100)
    assert low < 100.0 and high == 100.0
    mid_low, mid_high = wilson_interval(50, 100)
    assert mid_low < 50.0 < mid_high
