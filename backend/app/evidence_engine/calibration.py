"""Módulo de calibración: brecha entre confianza declarada y exactitud."""
from __future__ import annotations

from typing import List, Optional

from .ledger import EvidenceEntry


def calibration_gap(
    entries: List[EvidenceEntry],
    *,
    learner_id: Optional[str] = None,
    skill_id: Optional[str] = None,
    window: int = 10,
) -> float:
    """Brecha media móvil |confianza − exactitud| en las últimas `window` respuestas clave."""
    relevant = [
        e
        for e in entries
        if e.confidence_declared is not None
        and e.result in {"correct", "incorrect", "partial"}
    ]
    if learner_id is not None:
        relevant = [e for e in relevant if e.learner_id == learner_id]
    if skill_id is not None:
        relevant = [e for e in relevant if e.skill_id == skill_id]

    relevant = relevant[-window:]
    if not relevant:
        return 0.0

    total = 0.0
    for e in relevant:
        accuracy = 1.0 if e.result == "correct" else (0.5 if e.result == "partial" else 0.0)
        total += abs(e.confidence_declared - accuracy)
    return total / len(relevant)


def high_confidence_errors(entries: List[EvidenceEntry], threshold: float = 0.8) -> List[EvidenceEntry]:
    """Respuestas con confianza alta y error: la señal de misconception más prioritaria."""
    return [
        e
        for e in entries
        if e.confidence_declared is not None
        and e.confidence_declared >= threshold
        and e.result == "incorrect"
    ]
