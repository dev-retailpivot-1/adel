"""Máquina de estados de la simulación.

Determinista: las variables críticas y las reglas son versionadas. El LLM
redacta diálogo y feedback; el motor valida antes de aplicar cambios.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import MasteryParams
from .cases import SIMULATION_CASE, INITIAL_VARIABLES


# Límites de las variables
BOUNDS = {
    "budget": (0.0, 200.0),
    "fuel_stock": (0.0, 200.0),
    "rocket_risk": (0.0, 1.0),
    "team_trust": (0.0, 100.0),
    "production": (0.0, 200.0),
    "transport_capacity": (0.0, 200.0),
    "relationships": (-100.0, 100.0),
    "mission_day": (0, 400),
    "launch_window": (0, 60),
}


@dataclass
class SimulationState:
    learner_id: str
    lo_id: str
    session_id: str
    case_id: str
    act: int = 1
    decision_index: int = 0
    variables: Dict[str, Any] = field(default_factory=lambda: dict(INITIAL_VARIABLES))
    decisions_made: List[Dict[str, Any]] = field(default_factory=list)
    predictions: List[Dict[str, Any]] = field(default_factory=list)
    completed: bool = False
    outcome: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "act": self.act,
            "decision_index": self.decision_index,
            "variables": self.variables,
            "decisions_made": len(self.decisions_made),
            "predictions": len(self.predictions),
            "completed": self.completed,
            "outcome": self.outcome,
        }


@dataclass
class DecisionResult:
    decision_id: str
    option_key: str
    effects_applied: Dict[str, Any]
    variables_after: Dict[str, Any]
    prediction: Optional[str]
    prediction_accuracy: Optional[str]
    act_completed: bool
    simulation_completed: bool
    next_decision: Optional[Dict[str, Any]]
    event_ids: List[str]


class SimulationRuntime:
    def __init__(self, case: Dict[str, Any], ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.case = case
        self.ledger = ledger
        self.params = params or MasteryParams()
        self.states: Dict[str, SimulationState] = {}

    # --- Utilidades ---

    def _get_act(self, state: SimulationState) -> Dict[str, Any]:
        for act in self.case["acts"]:
            if act["act"] == state.act:
                return act
        raise ValueError(f"Acto inválido: {state.act}")

    def _get_decision(self, state: SimulationState) -> Optional[Dict[str, Any]]:
        act = self._get_act(state)
        if state.decision_index >= len(act["decisions"]):
            return None
        return act["decisions"][state.decision_index]

    def _get_option(self, decision: Dict[str, Any], option_key: str) -> Dict[str, Any]:
        for option in decision["options"]:
            if option["key"] == option_key:
                return option
        raise ValueError(f"Opción inválida: {option_key}")

    @staticmethod
    def _apply_effects(variables: Dict[str, Any], effects: Dict[str, Any]) -> Dict[str, Any]:
        new_vars = dict(variables)
        for key, delta in effects.items():
            if key not in new_vars:
                new_vars[key] = 0
            new_vars[key] += delta
            low, high = BOUNDS.get(key, (float("-inf"), float("inf")))
            new_vars[key] = max(low, min(high, new_vars[key]))
        return new_vars

    @staticmethod
    def _evaluate_prediction(prediction: Optional[str], effects: Dict[str, Any]) -> Optional[str]:
        """Compara la predicción del estudiante con los efectos reales (heurística)."""
        if not prediction:
            return None
        lowered = prediction.lower()
        mentions_risk = any(w in lowered for w in ["riesgo", "risk", "peligro", "falla"])
        mentions_benefit = any(w in lowered for w in ["ganancia", "beneficio", "valor", "ganar"])
        mentions_reduce = any(w in lowered for w in ["reduc", "disminu", "menos", "baja", "mitig"])
        mentions_increase = any(w in lowered for w in ["aument", "increment", "más", "mas", "sube", "mayor"])

        risk_delta = effects.get("rocket_risk", 0)
        trust_delta = effects.get("team_trust", 0)
        budget_delta = effects.get("budget", 0)
        production_delta = effects.get("production", 0)

        if mentions_risk and risk_delta > 0:
            return "accurate" if mentions_increase else "inaccurate"
        if mentions_risk and risk_delta < 0:
            return "accurate" if mentions_reduce else "inaccurate"
        if mentions_benefit and (production_delta > 0 or budget_delta > 0):
            return "accurate"
        if mentions_reduce and (risk_delta < 0 or trust_delta > 0):
            return "accurate"
        if mentions_increase and (risk_delta > 0 or production_delta > 0):
            return "accurate"

        positive = sum(1 for v in effects.values() if v > 0)
        negative = sum(1 for v in effects.values() if v < 0)
        if positive > 0 and negative > 0:
            return "partial"
        return "inaccurate"

    # --- Ciclo de vida ---

    def start(self, learner_id: str, lo_id: str, session_id: str) -> SimulationState:
        state = SimulationState(
            learner_id=learner_id,
            lo_id=lo_id,
            session_id=session_id,
            case_id=self.case["id"],
        )
        self.states[session_id] = state
        return state

    def get_state(self, session_id: str) -> Optional[SimulationState]:
        return self.states.get(session_id)

    def get_current_decision(self, state: SimulationState) -> Optional[Dict[str, Any]]:
        decision = self._get_decision(state)
        if decision is None:
            return None
        return {
            "id": decision["id"],
            "text": decision["text"],
            "prediction_prompt": decision["prediction_prompt"],
            "options": [
                {"key": o["key"], "text": o["text"], "high_risk": o.get("high_risk", False)}
                for o in decision["options"]
            ],
        }

    def submit_decision(
        self,
        state: SimulationState,
        option_key: str,
        prediction: Optional[str] = None,
    ) -> DecisionResult:
        decision = self._get_decision(state)
        if decision is None:
            raise ValueError("No hay decisión activa")
        option = self._get_option(decision, option_key)
        effects = option.get("effects", {})

        # 1. Predicción (antes de revelar el resultado)
        prediction_accuracy = self._evaluate_prediction(prediction, effects)
        if prediction:
            state.predictions.append(
                {
                    "decision_id": decision["id"],
                    "prediction": prediction,
                    "accuracy": prediction_accuracy,
                }
            )

        # 2. Aplicar efectos (determinista)
        previous = dict(state.variables)
        state.variables = self._apply_effects(state.variables, effects)
        state.decisions_made.append(
            {
                "decision_id": decision["id"],
                "option_key": option_key,
                "effects": effects,
                "high_risk": option.get("high_risk", False),
                "prediction": prediction,
                "prediction_accuracy": prediction_accuracy,
            }
        )

        # 3. Registrar eventos
        event_ids: List[str] = []
        decision_skill = decision.get("skill_id", "skill_strategic_justification")
        if prediction:
            result_map = {"accurate": "correct", "partial": "partial", "inaccurate": "incorrect"}
            pred_entry = EvidenceEntry(
                event_type="simulation_prediction_made",
                learner_id=state.learner_id,
                lo_id=state.lo_id,
                skill_id=decision_skill,
                source="simulation",
                session_id=state.session_id,
                timestamp=datetime.now(timezone.utc),
                evidence_type=None,
                result=result_map.get(prediction_accuracy),
                context={"decision_id": decision["id"], "prediction": prediction[:200]},
            )
            self.ledger.append(pred_entry)
            event_ids.append(pred_entry.event_id)

        decision_entry = EvidenceEntry(
            event_type="simulation_decision_made",
            learner_id=state.learner_id,
            lo_id=state.lo_id,
            skill_id=decision_skill,
            source="simulation",
            session_id=state.session_id,
            timestamp=datetime.now(timezone.utc),
            evidence_type="aplicacion_guiada",
            help_level=0,
            result="correct",
            context={
                "act": state.act,
                "decision_id": decision["id"],
                "option_key": option_key,
                "effects": effects,
                "high_risk": option.get("high_risk", False),
                "variables_after": state.variables,
            },
            explanation=f"Decisión {decision['id']}: {option['text']}",
        )
        self.ledger.append(decision_entry)
        event_ids.append(decision_entry.event_id)

        # 4. Avanzar
        act = self._get_act(state)
        state.decision_index += 1
        act_completed = state.decision_index >= len(act["decisions"])

        simulation_completed = False
        if act_completed:
            if state.act >= len(self.case["acts"]):
                simulation_completed = True
                state.completed = True
                state.outcome = self._compute_outcome(state)
            else:
                state.act += 1
                state.decision_index = 0

        next_decision = None if simulation_completed else self.get_current_decision(state)

        return DecisionResult(
            decision_id=decision["id"],
            option_key=option_key,
            effects_applied=effects,
            variables_after=state.variables,
            prediction=prediction,
            prediction_accuracy=prediction_accuracy,
            act_completed=act_completed,
            simulation_completed=simulation_completed,
            next_decision=next_decision,
            event_ids=event_ids,
        )

    def _compute_outcome(self, state: SimulationState) -> Dict[str, Any]:
        """Resultado final de la misión, derivado de las variables."""
        v = state.variables
        score = (
            v["production"] * 1.0
            + v["team_trust"] * 0.5
            + v["budget"] * 0.2
            - v["rocket_risk"] * 50.0
        )
        if score >= 120:
            verdict = "Misión exitosa"
        elif score >= 60:
            verdict = "Misión parcialmente exitosa"
        else:
            verdict = "Misión fallida"
        return {
            "score": round(score, 1),
            "verdict": verdict,
            "production": v["production"],
            "team_trust": v["team_trust"],
            "budget": v["budget"],
            "rocket_risk": v["rocket_risk"],
            "decisions_count": len(state.decisions_made),
            "predictions_accuracy": self._predictions_summary(state.predictions),
        }

    @staticmethod
    def _predictions_summary(predictions: List[Dict[str, Any]]) -> Dict[str, int]:
        summary = {"accurate": 0, "partial": 0, "inaccurate": 0, "none": 0}
        for p in predictions:
            summary[p.get("accuracy") or "none"] += 1
        return summary

    def debrief(self, state: SimulationState) -> Dict[str, Any]:
        """Debrief al cierre de la simulación: qué cambió, por qué y alternativas."""
        return {
            "outcome": state.outcome,
            "decisions": state.decisions_made,
            "predictions": state.predictions,
            "final_variables": state.variables,
        }
