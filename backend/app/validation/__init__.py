"""Validación y piloto: estadística, calibración del evaluador y reporte."""
from .statistics import cohen_kappa, accuracy, false_positive_rate, correlation
from .calibration import EvaluatorCalibration, calibrate_evaluator
from .pilot import PilotStudy, PrePostResult, RetentionResult, SurveySummary
from .report import ValidationReport, generate_report

__all__ = [
    "cohen_kappa",
    "accuracy",
    "false_positive_rate",
    "correlation",
    "EvaluatorCalibration",
    "calibrate_evaluator",
    "PilotStudy",
    "PrePostResult",
    "RetentionResult",
    "SurveySummary",
    "ValidationReport",
    "generate_report",
]
