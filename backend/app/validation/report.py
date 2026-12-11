"""Informe de validación del piloto.

Incluye resultados, limitaciones y decisiones de ajuste. No se inventan datos:
el informe se genera a partir de los datos reales del piloto.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

from .statistics import accuracy, false_positive_rate, correlation
from .calibration import EvaluatorCalibration
from .pilot import PilotStudy


@dataclass
class ValidationReport:
    title: str
    date: str
    pilot: Dict[str, Any]
    calibration: Dict[str, Any]
    predictive_validity: Dict[str, Any]
    false_positives: Dict[str, Any]
    limitations: List[str]
    decisions: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "date": self.date,
            "pilot": self.pilot,
            "calibration": self.calibration,
            "predictive_validity": self.predictive_validity,
            "false_positives": self.false_positives,
            "limitations": self.limitations,
            "decisions": self.decisions,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            "",
            f"**Fecha:** {self.date}",
            "",
            "## 1. Piloto",
            f"- Estudiantes pre/post: {self.pilot.get('n_pre_post', 'n/d')}",
            f"- Ganancia media: {self.pilot.get('mean_gain', 'n/d')}",
            f"- Retención a 30 días: {self.pilot.get('retention_rate', 'n/d')}",
            "",
            "## 2. Calibración del evaluador LLM",
            f"- Kappa de Cohen: {self.calibration.get('kappa', 'n/d')}",
            f"- Concordancia: {self.calibration.get('agreement', 'n/d')}",
            f"- Umbral cumplido: {self.calibration.get('threshold_met', 'n/d')}",
            f"- Notas: {self.calibration.get('notes', 'n/d')}",
            "",
            "## 3. Validez predictiva",
            f"- Exactitud: {self.predictive_validity.get('accuracy', 'n/d')}",
            f"- Correlación: {self.predictive_validity.get('correlation', 'n/d')}",
            "",
            "## 4. Falsos positivos de dominio",
            f"- Tasa: {self.false_positives.get('rate', 'n/d')}",
            "",
            "## 5. Limitaciones",
        ]
        for lim in self.limitations:
            lines.append(f"- {lim}")
        lines.append("")
        lines.append("## 6. Decisiones de ajuste")
        for dec in self.decisions:
            lines.append(f"- {dec}")
        return "\n".join(lines)


def analyze_predictive_validity(
    system_states: Sequence[str],
    teacher_evaluations: Sequence[int],
) -> Dict[str, Any]:
    """Compara los estados de dominio del sistema con la evaluación ciega del docente."""
    # Convertir estados a una escala ordinal
    state_order = ["Expuesto", "Practicado", "Demostrado", "Transferido", "Retenido", "Dominado"]
    system_numeric = [state_order.index(s) if s in state_order else 0 for s in system_states]
    corr = correlation(system_numeric, teacher_evaluations)
    return {
        "n": len(system_states),
        "correlation": round(corr, 3),
        "system_states": list(system_states),
        "teacher_evaluations": list(teacher_evaluations),
    }


def analyze_false_positives(
    system_dominated: Sequence[int],
    teacher_failed: Sequence[int],
) -> Dict[str, Any]:
    """Tasa de falsos positivos: marcados como Dominados por el sistema que fallan la evaluación ciega."""
    fp = sum(1 for s, t in zip(system_dominated, teacher_failed) if s == 1 and t == 1)
    total_dominated = sum(system_dominated)
    rate = fp / total_dominated if total_dominated else 0.0
    return {
        "false_positives": fp,
        "total_dominated": total_dominated,
        "rate": round(rate, 3),
    }


def generate_report(
    pilot: PilotStudy,
    calibration: EvaluatorCalibration,
    predictive_validity: Optional[Dict[str, Any]] = None,
    false_positives: Optional[Dict[str, Any]] = None,
    limitations: Optional[List[str]] = None,
    decisions: Optional[List[str]] = None,
) -> ValidationReport:
    """Genera el informe de validación a partir de los datos del piloto."""
    return ValidationReport(
        title="Informe de validación del MVP",
        date=datetime.now(timezone.utc).isoformat(),
        pilot=pilot.to_dict(),
        calibration=calibration.to_dict(),
        predictive_validity=predictive_validity or {},
        false_positives=false_positives or {},
        limitations=limitations or [],
        decisions=decisions or [],
    )
