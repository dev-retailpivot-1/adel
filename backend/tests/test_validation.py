"""Pruebas de la validación: estadística, calibración y reporte."""
from __future__ import annotations

import pytest

from app.validation.statistics import cohen_kappa, accuracy, false_positive_rate, correlation
from app.validation.calibration import calibrate_evaluator
from app.validation.pilot import PilotStudy
from app.validation.report import (
    analyze_predictive_validity,
    analyze_false_positives,
    generate_report,
)


def test_cohen_kappa_perfect_agreement():
    assert cohen_kappa([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def test_cohen_kappa_no_agreement():
    assert cohen_kappa([1, 1, 2, 2], [2, 2, 1, 1]) < 0


def test_cohen_kappa_empty():
    assert cohen_kappa([], []) == 0.0


def test_accuracy():
    assert accuracy([1, 0, 1], [1, 0, 1]) == 1.0
    assert accuracy([1, 0, 1], [1, 1, 1]) == pytest.approx(2 / 3)


def test_false_positive_rate():
    assert false_positive_rate([1, 1, 0], [1, 0, 0]) == pytest.approx(0.5)


def test_correlation_perfect():
    assert correlation([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)


def test_calibration_threshold_met():
    result = calibrate_evaluator([1, 2, 3, 1, 2], [1, 2, 3, 1, 2], threshold=0.6)
    assert result.threshold_met is True
    assert result.kappa == pytest.approx(1.0)


def test_calibration_below_threshold():
    result = calibrate_evaluator([1, 1, 1, 2, 2], [2, 2, 2, 1, 1], threshold=0.6)
    assert result.threshold_met is False
    assert result.disagreements


def test_calibration_empty():
    result = calibrate_evaluator([], [], threshold=0.6)
    assert result.sample_size == 0
    assert result.threshold_met is False


def test_pilot_pre_post():
    study = PilotStudy()
    study.add_pre_post("stu_1", pre_score=0.3, post_score=0.7)
    assert study.mean_gain() == pytest.approx(0.4)


def test_pilot_retention():
    study = PilotStudy()
    study.add_retention("stu_1", "Dominado", "Dominado")
    study.add_retention("stu_2", "Dominado", "Transferido")
    assert study.retention_rate() == pytest.approx(0.5)


def test_pilot_survey():
    study = PilotStudy()
    study.add_survey_response("valor", 4)
    study.add_survey_response("valor", 5)
    assert study.surveys["valor"].mean == pytest.approx(4.5)


def test_predictive_validity():
    result = analyze_predictive_validity(
        ["Expuesto", "Demostrado", "Dominado"],
        [1, 3, 5],
    )
    assert result["correlation"] > 0


def test_false_positives():
    result = analyze_false_positives([1, 1, 1, 0], [0, 1, 0, 1])
    assert result["false_positives"] == 1
    assert result["total_dominated"] == 3
    assert result["rate"] == pytest.approx(1 / 3, abs=1e-3)


def test_generate_report():
    study = PilotStudy()
    study.add_pre_post("stu_1", 0.3, 0.7)
    calibration = calibrate_evaluator([1, 2, 3], [1, 2, 3])
    report = generate_report(study, calibration, limitations=["Muestra pequeña."], decisions=["Ajustar el umbral."])
    md = report.to_markdown()
    assert "Informe de validación" in md
    assert "Limitaciones" in md
    assert "Decisiones de ajuste" in md
