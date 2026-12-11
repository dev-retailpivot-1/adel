"""Registro de misconceptions del LO Pack.

Cada misconception tiene: nombre, patrones de detección, skill asociada y
estrategia de remediación. El LLM propone; el runtime valida contra este registro.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Misconception:
    id: str
    name: str
    description: str
    skill_id: str
    patterns: List[str] = field(default_factory=list)
    remediation: str = "socratic"  # socratic | counterexample | analogy | explain
    escalation: str = "teacher_alert"  # teacher_alert | retry | move_on


MISCONCEPTION_REGISTRY: Dict[str, Misconception] = {
    "misc_first_mover": Misconception(
        id="misc_first_mover",
        name="El primero en llegar siempre gana",
        description="Absolutiza la ventaja del primero sin considerar costos ni riesgos.",
        skill_id="skill_orbital_timing",
        patterns=["primero", "llegar primero", "ventaja del primero", "first mover", "adelantarnos"],
        remediation="socratic",
    ),
    "misc_budget_wins": Misconception(
        id="misc_budget_wins",
        name="El mayor presupuesto gana",
        description="Atribuye el resultado solo al presupuesto, ignorando eficiencia, timing y riesgo.",
        skill_id="skill_risk_cost",
        patterns=["presupuesto", "más dinero", "más recursos", "budget", "inversión mayor"],
        remediation="counterexample",
    ),
    "misc_orbit_logistics": Misconception(
        id="misc_orbit_logistics",
        name="La ventana orbital es un detalle logístico",
        description="Trata la ventana orbital como un trámite sin costo de oportunidad.",
        skill_id="skill_orbital_timing",
        patterns=["ventana", "orbita", "orbital", "timing", "fecha de lanzamiento"],
        remediation="socratic",
    ),
    "misc_coop_always": Misconception(
        id="misc_coop_always",
        name="Cooperar siempre es mejor",
        description="Firma alianzas sin evaluar incentivos a desviarse.",
        skill_id="skill_negotiation_cooperation",
        patterns=["cooperar", "cooperación", "alianza", "colaborar", "juntos"],
        remediation="counterexample",
    ),
    "misc_fixed_value": Misconception(
        id="misc_fixed_value",
        name="El valor del asteroide es fijo y conocido",
        description="Usa una estimación puntual sin rango de incertidumbre.",
        skill_id="skill_risk_cost",
        patterns=["valor exacto", "valor fijo", "composición conocida", "500 millones"],
        remediation="socratic",
    ),
    "misc_info_eliminates": Misconception(
        id="misc_info_eliminates",
        name="Más información elimina la incertidumbre",
        description="Confunde riesgo (conocible) con ignorancia (no conocida).",
        skill_id="skill_strategic_justification",
        patterns=["más datos", "más información", "esperar a saber", "información completa"],
        remediation="analogy",
    ),
    "misc_leader_commands": Misconception(
        id="misc_leader_commands",
        name="Liderar es dar órdenes y mantener el control",
        description="Impone control sin escuchar al equipo.",
        skill_id="skill_leadership",
        patterns=["órdenes", "control", "mandar", "disciplina", "autoridad"],
        remediation="counterexample",
    ),
    "misc_negotiation_win": Misconception(
        id="misc_negotiation_win",
        name="Negociar es ganarle al otro",
        description="Busca maximizar su ganancia sin crear valor conjunto.",
        skill_id="skill_negotiation_cooperation",
        patterns=["ganar", "ganarle", "ganar la negociación", "imponer", "forzar"],
        remediation="analogy",
    ),
    "misc_survival_heroism": Misconception(
        id="misc_survival_heroism",
        name="El heroísmo individual salva la misión",
        description="Confía en actos individuales sobre la coordinación y la prevención.",
        skill_id="skill_leadership",
        patterns=["héroe", "heroísmo", "sacrificio", "salvar la misión", "esfuerzo individual"],
        remediation="counterexample",
    ),
}


class MisconceptionRegistry:
    def __init__(self, misconceptions: Dict[str, Misconception] = None) -> None:
        self._items = misconceptions or MISCONCEPTION_REGISTRY

    def get(self, misconception_id: str) -> Optional[Misconception]:
        return self._items.get(misconception_id)

    def detect_in_text(self, text: str) -> List[str]:
        """Detección simple por patrones (el LLM propone; esto es un apoyo)."""
        lowered = (text or "").lower()
        found = []
        for mid, misc in self._items.items():
            if any(pattern in lowered for pattern in misc.patterns):
                found.append(mid)
        return found

    def validate(self, misconception_id: Optional[str]) -> Optional[str]:
        """Valida que la misconception propuesta exista en el registro."""
        if misconception_id is None:
            return None
        if misconception_id not in self._items:
            return None
        return misconception_id

    @property
    def ids(self) -> List[str]:
        return list(self._items.keys())
