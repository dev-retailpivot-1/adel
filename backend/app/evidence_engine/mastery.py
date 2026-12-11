"""Cálculo de mastery: puntaje continuo por skill y estado discreto de dominio.

Principio rector: el mastery se calcula siempre a partir del ledger; nunca se
edita directamente. El estado de dominio se deriva de la presencia de tipos de
evidencia, no del puntaje.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from .ledger import EvidenceEntry

# --- Pesos (parámetros iniciales a calibrar con datos) ---

HELP_FACTORS = {0: 1.0, 1: 0.6, 2: 0.3}
DEFAULT_HELP_FACTOR = 0.1

CONTEXT_MULTIPLIERS = {
    "transferencia": 1.5,
    "retencion": 1.3,
    "high_risk": 1.2,
}
DEFAULT_CONTEXT_MULTIPLIER = 1.0

STATES = ["Expuesto", "Practicado", "Demostrado", "Transferido", "Retenido", "Dominado"]


@dataclass
class MasteryParams:
    """Parámetros del motor de mastery. Versión inicial; se calibran con datos."""

    lam: float = 0.01  # decaimiento por recencia (vida media ~69 días)
    prior: float = 0.2  # creencia previa de dominio
    prior_strength: float = 2.0  # equivalente a 2 evidencias neutrales
    calibration_threshold: float = 0.2  # umbral de calibración aceptable


def help_factor(level: Optional[int]) -> float:
    if level is None:
        return DEFAULT_HELP_FACTOR
    return HELP_FACTORS.get(level, DEFAULT_HELP_FACTOR)


def context_multiplier(evidence_type: Optional[str], context: Optional[Dict[str, Any]]) -> float:
    if evidence_type == "transferencia":
        return CONTEXT_MULTIPLIERS["transferencia"]
    if evidence_type == "retencion":
        return CONTEXT_MULTIPLIERS["retencion"]
    if context and context.get("high_risk"):
        return CONTEXT_MULTIPLIERS["high_risk"]
    return DEFAULT_CONTEXT_MULTIPLIER


def evidence_weight(entry: EvidenceEntry) -> float:
    return help_factor(entry.help_level) * context_multiplier(entry.evidence_type, entry.context)


def recency_decay(entry: EvidenceEntry, now: datetime, lam: float) -> float:
    days = (now - entry.timestamp).total_seconds() / 86400.0
    if days < 0:
        days = 0.0
    return math.exp(-lam * days)


def _result_value(result: Optional[str]) -> float:
    if result == "correct":
        return 1.0
    if result == "partial":
        return 0.5
    return 0.0


def skill_score(
    entries: List[EvidenceEntry],
    skill_id: str,
    now: datetime,
    params: MasteryParams,
) -> float:
    """Puntaje continuo de dominio para una skill (0–1)."""
    relevant = [e for e in entries if e.skill_id == skill_id and e.evidence_type is not None]
    if not relevant:
        return params.prior

    numerator = 0.0
    denominator = 0.0
    for e in relevant:
        w = evidence_weight(e)
        r = recency_decay(e, now, params.lam)
        numerator += w * r * _result_value(e.result)
        denominator += w * r

    return (numerator + params.prior * params.prior_strength) / (
        denominator + params.prior_strength
    )


def _has_correct(entries: List[EvidenceEntry], predicate) -> bool:
    return any(e.result == "correct" and predicate(e) for e in entries)


def determine_state(
    entries: List[EvidenceEntry],
    skill_id: str,
    *,
    calibration_gap: float = 0.0,
    open_integrity_flags: int = 0,
    params: Optional[MasteryParams] = None,
) -> str:
    """Estado de dominio discreto por skill, con condiciones acumulativas."""
    params = params or MasteryParams()
    relevant = [e for e in entries if e.skill_id == skill_id]

    # Override docente: tiene precedencia sobre el cálculo basado en evidencia.
    overrides = [e for e in relevant if e.event_type == "teacher_override_applied"]
    if overrides:
        return overrides[-1].context.get("new_state", "Expuesto")

    # Expuesto: diagnóstico inicial realizado y contenido visto.
    diagnostic_done = any(e.event_type == "diagnostic_completed" for e in relevant)
    content_viewed = any(e.event_type == "content_viewed" for e in relevant)
    if not (diagnostic_done and content_viewed):
        return "Expuesto"

    correct = [e for e in relevant if e.result == "correct"]

    # Practicado: reconocimiento + aplicación guiada.
    has_recognition = _has_correct(correct, lambda e: e.evidence_type == "reconocimiento")
    has_guided = _has_correct(correct, lambda e: e.evidence_type == "aplicacion_guiada")
    if not (has_recognition and has_guided):
        return "Expuesto"

    # Demostrado: aplicación sin ayuda (o una pista) + explicación propia aprobada.
    has_unassisted = _has_correct(
        correct, lambda e: e.evidence_type == "aplicacion_guiada" and (e.help_level or 0) <= 1
    )
    has_explanation = _has_correct(
        correct,
        lambda e: e.evidence_type == "explicacion_propia"
        and bool(e.context and e.context.get("approved")),
    )
    if not (has_unassisted and has_explanation):
        return "Practicado"

    # Transferido: caso isomorfo inédito sin ayuda.
    has_transfer = _has_correct(
        correct, lambda e: e.evidence_type == "transferencia" and (e.help_level or 0) == 0
    )
    if not has_transfer:
        return "Demostrado"

    # Retenido: re-test diferido (mínimo +7 días) sin ayuda.
    def _is_retention(e: EvidenceEntry) -> bool:
        days = (e.context or {}).get("days_delayed", 0)
        return e.evidence_type == "retencion" and (e.help_level or 0) == 0 and days >= 7

    has_retention = _has_correct(correct, _is_retention)
    if not has_retention:
        return "Transferido"

    # Dominado: retenido + calibración dentro del umbral + sin alertas abiertas.
    if calibration_gap > params.calibration_threshold:
        return "Retenido"
    if open_integrity_flags > 0:
        return "Retenido"
    return "Dominado"


def state_explanation(previous: str, current: str, evidence_ids: List[str]) -> str:
    """Explicación en lenguaje natural del cambio de estado."""
    evidence_ref = ", ".join(evidence_ids) if evidence_ids else "sin evidencia adicional"
    if STATES.index(current) > STATES.index(previous):
        return f"Subiste a **{current}** respecto a **{previous}** con la evidencia: {evidence_ref}."
    if STATES.index(current) < STATES.index(previous):
        return f"Bajaste a **{current}** respecto a **{previous}** con la evidencia: {evidence_ref}."
    return f"Te mantuviste en **{current}**; evidencia reciente: {evidence_ref}."
