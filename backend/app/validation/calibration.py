"""Calibración del evaluador LLM contra jueces humanos.

Umbral inicial: kappa de Cohen >= 0.6. Se recomienda al menos dos jueces humanos
y muestreo humano continuo en producción.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from .statistics import cohen_kappa, accuracy


@dataclass
class EvaluatorCalibration:
    sample_size: int
    kappa: float
    agreement: float
    threshold_met: bool
    threshold: float
    disagreements: List[Dict[str, Any]] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sample_size": self.sample_size,
            "kappa": round(self.kappa, 3),
            "agreement": round(self.agreement, 3),
            "threshold_met": self.threshold_met,
            "threshold": self.threshold,
            "disagreements": self.disagreements,
            "notes": self.notes,
        }


def calibrate_evaluator(
    llm_scores: Sequence,
    human_scores: Sequence,
    *,
    threshold: float = 0.6,
    item_ids: Optional[Sequence[str]] = None,
) -> EvaluatorCalibration:
    """Calibra el evaluador LLM contra un juez humano (o el consenso de varios)."""
    if len(llm_scores) != len(human_scores):
        raise ValueError("Las puntuaciones deben tener la misma longitud")
    if not llm_scores:
        return EvaluatorCalibration(
            sample_size=0,
            kappa=0.0,
            agreement=0.0,
            threshold_met=False,
            threshold=threshold,
            notes="Muestra vacía.",
        )

    kappa = cohen_kappa(llm_scores, human_scores)
    agreement = accuracy(llm_scores, human_scores)

    disagreements = []
    for i, (llm, human) in enumerate(zip(llm_scores, human_scores)):
        if llm != human:
            disagreements.append(
                {
                    "index": i,
                    "item_id": item_ids[i] if item_ids and i < len(item_ids) else None,
                    "llm": llm,
                    "human": human,
                }
            )

    notes = (
        "Concordancia aceptable con el umbral inicial."
        if kappa >= threshold
        else "Concordancia por debajo del umbral; revisar la rúbrica y los desacuerdos."
    )

    return EvaluatorCalibration(
        sample_size=len(llm_scores),
        kappa=kappa,
        agreement=agreement,
        threshold_met=kappa >= threshold,
        threshold=threshold,
        disagreements=disagreements,
        notes=notes,
    )
