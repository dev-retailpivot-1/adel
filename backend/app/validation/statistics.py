"""Estadística para la validación: kappa de Cohen, exactitud, falsos positivos y correlación."""
from __future__ import annotations

from typing import List, Sequence, Tuple


def cohen_kappa(rater1: Sequence, rater2: Sequence) -> float:
    """Kappa de Cohen entre dos jueces (o entre el LLM y un juez humano)."""
    if len(rater1) != len(rater2):
        raise ValueError("Las secuencias deben tener la misma longitud")
    if not rater1:
        return 0.0

    n = len(rater1)
    observed = sum(1 for a, b in zip(rater1, rater2) if a == b) / n

    # Acuerdo esperado por azar
    labels = set(rater1) | set(rater2)
    expected = 0.0
    for label in labels:
        p1 = sum(1 for a in rater1 if a == label) / n
        p2 = sum(1 for b in rater2 if b == label) / n
        expected += p1 * p2

    if expected == 1.0:
        return 0.0
    return (observed - expected) / (1.0 - expected)


def accuracy(predicted: Sequence, actual: Sequence) -> float:
    if len(predicted) != len(actual):
        raise ValueError("Las secuencias deben tener la misma longitud")
    if not predicted:
        return 0.0
    return sum(1 for a, b in zip(predicted, actual) if a == b) / len(predicted)


def false_positive_rate(predicted: Sequence, actual: Sequence) -> float:
    """Proporción de positivos predichos que son negativos en la realidad."""
    fp = sum(1 for a, b in zip(predicted, actual) if a == 1 and b == 0)
    tp = sum(1 for a, b in zip(predicted, actual) if a == 1 and b == 1)
    if fp + tp == 0:
        return 0.0
    return fp / (fp + tp)


def correlation(x: Sequence[float], y: Sequence[float]) -> float:
    """Correlación de Pearson."""
    if len(x) != len(y):
        raise ValueError("Las secuencias deben tener la misma longitud")
    n = len(x)
    if n == 0:
        return 0.0
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    numerator = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    denom_x = sum((xi - mean_x) ** 2 for xi in x) ** 0.5
    denom_y = sum((yi - mean_y) ** 2 for yi in y) ** 0.5
    if denom_x == 0 or denom_y == 0:
        return 0.0
    return numerator / (denom_x * denom_y)
