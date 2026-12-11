"""Competition Runtime: paquetes de decisión, votación, economía y calibración.

Principios:
- Cada ronda es un **paquete de 10 líneas fijas**; cambian montos y efectos por
  etapa, no el listado.
- Cada línea admite **varias propuestas**; gana la más votada. En empate, decide
  el **rol experto** en esa línea.
- Economía: un solo presupuesto (cash), descubierto con interés, NPV descontado
  y un mercado que castiga a los que llegan tarde.
- Calibración: cada rol predice antes de ver la proyección; la comparación
  predicción → proyección → realidad es el registro de calibración.
- La evidencia es grupal (mastery) y, además, individual por rol.
"""
from __future__ import annotations

import hashlib
import math
import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import MasteryParams
from .agents import (
    ai_decision,
    ai_interchange_response,
    ai_supply_choice,
    ai_window_bid,
    ai_withhold,
)
from .experience import build_round_narrative
from .case import (
    AGREEMENT_BONUS,
    AGREEMENT_KINDS,
    ALL_LINE_IDS,
    ALTERNATIVE_OPTIONS,
    BETRAYAL_HIT,
    CONSEQUENCE_RULES,
    CONSENSUS_BONUS_NEEDED,
    COST_SCALE,
    CREW,
    COMEBACK_BONUS,
    CARTEL_BONUS,
    CREW_NAMES,
    DEATH_COST,
    DEATH_REPUTATION_HIT,
    DEATH_RULES,
    DEBT_RATE,
    DISCOUNT_RATE,
    EXTRA_LINES,
    FALSE_SIGNALS,
    FEATURES,
    GRAVE_DAMAGE_AUTO_PILOT_ROUNDS,
    GRAVE_DAMAGE_DEATHS,
    GRAVE_DAMAGE_PRODUCTION_LOSS,
    GRAVE_DAMAGE_REPAIR_COST,
    GRAVE_DAMAGE_REPUTATION_HIT,
    HEALTH_GREEN,
    HEALTH_YELLOW,
    INTERCHANGE_EFFECTS,
    INTERCHANGE_KINDS,
    INTERCHANGE_ROUND,
    INTERCHANGE_STAGE,
    INVESTIGATION_ROUNDS,
    LINE_IDS,
    LINE_OPTIONS,
    LINES,
    NEWS_TEMPLATES,
    PRICE_BASE,
    PRICE_DECAY,
    PRICE_DROP_PER_TON,
    PRICE_FLOOR,
    PRODUCTION_ESTIMATE_DECIMALS,
    PRODUCTION_ESTIMATE_NOISE,
    PRODUCTION_ESTIMATE_ROUND,
    PRODUCTION_ESTIMATE_STAGE,
    RETURN_LAG,
    RETURN_WINDOWS,
    ROLES,
    ROUND_CONFIG,
    SCORE_WEIGHTS,
    STAGE_LINE_IDS,
    STAGE_SPECIALS,
    STAGES,
    SUPPLY_LOTS,
    SUPPLY_MARKET_ROUND,
    SUPPLY_MARKET_STAGE,
    SUPPLY_PREBUY_DISCOUNT,
    SYNERGIES,
    TIE_TRUST_HIT,
    VISIBLE_STAGE_LINE_IDS,
    active_score_weights,
    assign_roles,
    calibration_score,
    capacity_risk,
    health_status,
    extraction_per_round,
    expert_for_line,
    get_line,
    get_stage,
    hot_lines,
    initial_group_state,
    initial_shared_state,
    market_price_at,
    reputation_factor,
    rocket_capacity,
    round_config,
    stage_options,
    uncertainty_factor,
)

# Límites de las variables (capacidades 0-100)
BOUNDS: Dict[str, tuple] = {
    "budget": (0.0, 500.0),
    "debt": (0.0, 500.0),
    "revenue": (0.0, 5000.0),
    "deaths": (0.0, 100.0),
    "death_cost": (0.0, 1000.0),
    "npv": (-5000.0, 5000.0),
    "sold": (0.0, 10000.0),
    "material_returned": (0.0, 10000.0),
    "rockets": (0.0, 100.0),
    "fuel_stock": (0.0, 200.0),
    "progress": (0.0, 100.0),
    "team_trust": (0.0, 100.0),
    "rocket_risk": (0.0, 1.0),
    "production": (0.0, 2000.0),
    "transport_capacity": (0.0, 500.0),
    "relationships": (-100.0, 100.0),
    # Fase b · trade-offs no monetarios
    "projection_noise": (0.0, 0.6),
    "return_slippage": (0.0, 5.0),
    "consensus_bonus": (0.0, 2.0),
    "capacity_bonus": (-50.0, 100.0),
    "mission_day": (0, 400),
    "launch_window": (0, 60),
    **{line_id: (0.0, 100.0) for line_id in ALL_LINE_IDS},
}

DEFAULT_STAGE_ROUNDS: Dict[str, int] = {stage["id"]: stage["rounds"] for stage in STAGES}


@dataclass
class LineState:
    line_id: str
    proposals: List[Dict[str, str]] = field(default_factory=list)
    votes: Dict[str, str] = field(default_factory=dict)
    confidence: Dict[str, float] = field(default_factory=dict)
    justifications: Dict[str, str] = field(default_factory=dict)
    dissent: Dict[str, str] = field(default_factory=dict)
    winner: Optional[str] = None
    majority: bool = False
    is_carry_over: bool = False
    trust_penalty_applied: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "line_id": self.line_id,
            "proposals": list(self.proposals),
            "votes": dict(self.votes),
            "confidence": dict(self.confidence),
            "justifications": dict(self.justifications),
            "dissent": dict(self.dissent),
            "winner": self.winner,
            "majority": self.majority,
            "is_carry_over": self.is_carry_over,
            "trust_penalty_applied": self.trust_penalty_applied,
        }


@dataclass
class GroupState:
    group_id: str
    name: str
    members: List[str] = field(default_factory=list)
    is_ai: bool = False
    ai_strategy: str = "cautious"
    variables: Dict[str, Any] = field(default_factory=dict)
    last_winners: Dict[str, str] = field(default_factory=dict)
    flags: Dict[str, Any] = field(default_factory=dict)
    roles: Dict[str, str] = field(default_factory=dict)
    predictions: Dict[str, Dict[str, Dict[str, Any]]] = field(default_factory=dict)
    cash_flows: List[Dict[str, Any]] = field(default_factory=list)
    pending_shipments: List[Dict[str, Any]] = field(default_factory=list)
    first_arrival_round: Optional[int] = None
    finished: bool = False
    crew: List[Dict[str, Any]] = field(default_factory=list)
    withhold: bool = False
    withhold_votes: Dict[str, bool] = field(default_factory=dict)
    withheld: List[Dict[str, Any]] = field(default_factory=list)
    bids: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    window: Optional[Dict[str, Any]] = None
    supply_bids: Dict[str, str] = field(default_factory=dict)   # learner_id -> lot_id
    supply_lot: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_id": self.group_id,
            "name": self.name,
            "members": list(self.members),
            "is_ai": self.is_ai,
            "ai_strategy": self.ai_strategy,
            "variables": dict(self.variables),
            "last_winners": dict(self.last_winners),
            "flags": dict(self.flags),
            "roles": dict(self.roles),
            "predictions": {k: dict(v) for k, v in self.predictions.items()},
            "cash_flows": list(self.cash_flows),
            "pending_shipments": list(self.pending_shipments),
            "first_arrival_round": self.first_arrival_round,
            "finished": self.finished,
            "crew": list(self.crew),
            "withhold": self.withhold,
            "withhold_votes": dict(self.withhold_votes),
            "withheld": list(self.withheld),
            "bids": {k: dict(v) for k, v in self.bids.items()},
            "window": dict(self.window) if self.window else None,
            "supply_bids": dict(self.supply_bids),
            "supply_lot": self.supply_lot,
        }


@dataclass
class RoundState:
    round_id: str
    stage_id: str
    stage_round: int
    round_index: int
    status: str = "open"  # open | resolved
    deadline: Optional[datetime] = None
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None
    lines: Dict[str, Dict[str, LineState]] = field(default_factory=dict)
    # Fase e · instantánea causal por grupo (decisiones, capacidades, resultado).
    debrief: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round_id": self.round_id,
            "stage_id": self.stage_id,
            "stage_round": self.stage_round,
            "round_index": self.round_index,
            "status": self.status,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "lines": {
                gid: {lid: line.to_dict() for lid, line in group_lines.items()}
                for gid, group_lines in self.lines.items()
            },
            "debrief": dict(self.debrief),
        }


@dataclass
class CompetitionState:
    competition_id: str
    cohort_id: str
    lo_id: str
    case_id: str
    ecosystem_id: str
    teacher_id: str
    groups: Dict[str, GroupState] = field(default_factory=dict)
    shared: Dict[str, Any] = field(default_factory=dict)
    stage_index: int = 0
    stage_round: int = 0
    current_round: int = 0
    status: str = "pending"  # pending | active | finished
    deadline_minutes: int = 1440
    stage_rounds: Dict[str, int] = field(default_factory=lambda: dict(DEFAULT_STAGE_ROUNDS))
    rounds: List[RoundState] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    seed: int = 0
    agreements: List[Dict[str, Any]] = field(default_factory=list)
    # Fase e · reflexión final por estudiante (tres decisiones que cambiaría).
    reflections: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "competition_id": self.competition_id,
            "cohort_id": self.cohort_id,
            "lo_id": self.lo_id,
            "status": self.status,
            "stage_index": self.stage_index,
            "stage_round": self.stage_round,
            "current_round": self.current_round,
            "deadline_minutes": self.deadline_minutes,
            "stage_rounds": dict(self.stage_rounds),
            "seed": self.seed,
            "groups": {k: v.to_dict() for k, v in self.groups.items()},
            "shared": dict(self.shared),
            "rounds": [r.to_dict() for r in self.rounds],
            "events": list(self.events),
            "agreements": list(self.agreements),
            "reflections": list(self.reflections),
        }


@dataclass
class RoundResult:
    round_id: str
    stage_id: str
    stage_round: int
    resolved: bool
    winners: Dict[str, Dict[str, str]]
    carry_overs: List[str]
    events: List[Dict[str, Any]]
    shared_after: Dict[str, Any]
    event_ids: List[str]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _clamp(value: float, key: str) -> float:
    low, high = BOUNDS.get(key, (float("-inf"), float("inf")))
    return max(low, min(high, value))


class CompetitionRuntime:
    def __init__(self, case: Dict[str, Any], ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.case = case
        self.ledger = ledger
        self.params = params or MasteryParams()
        self.states: Dict[str, CompetitionState] = {}
        # Bandera por mejora: el caso puede sobrescribir el valor por defecto.
        self.features: Dict[str, bool] = {**FEATURES, **(case.get("features") or {})}
        # La experiencia puede redefinir líneas, opciones, etapas y consecuencias.
        raw_lines = case.get("lines")
        if raw_lines and isinstance(raw_lines[0], str):
            by_id = {line["id"]: line for line in LINES}
            self.lines = [by_id[lid] for lid in raw_lines]
        else:
            self.lines = raw_lines or LINES
        self.line_ids = [line["id"] for line in self.lines]

        # Fase b · líneas propias de etapa (Energía y Logística en Minado).
        raw_extra = case.get("extra_lines") if self.features.get("stage_specific_lines") else None
        if not raw_extra and self.features.get("stage_specific_lines"):
            raw_extra = EXTRA_LINES
        extras: List[Dict[str, Any]] = []
        for stage_extras in (raw_extra or {}).values():
            for line in stage_extras:
                if isinstance(line, str):
                    line = next((l for l in EXTRA_LINES.get("minado", []) if l["id"] == line), None)
                if line and line.get("id") not in {l["id"] for l in extras}:
                    extras.append(dict(line))
        self.extra_lines = extras
        self.all_lines = list(self.lines) + list(extras)
        self._line_map = {line["id"]: line for line in self.all_lines}
        self.stage_line_ids: Dict[str, List[str]] = {
            **STAGE_LINE_IDS,
            **(case.get("stage_line_ids") or {}),
        }
        self.visible_stage_line_ids: Dict[str, List[str]] = {
            **VISIBLE_STAGE_LINE_IDS,
            **(case.get("visible_stage_line_ids") or {}),
        }

        raw_stages = case.get("stages")
        if raw_stages and isinstance(raw_stages[0], str):
            by_id_stage = {stage["id"]: stage for stage in STAGES}
            self.stages = [by_id_stage[sid] for sid in raw_stages]
        else:
            self.stages = raw_stages or STAGES
        self.line_options = case.get("line_options") or LINE_OPTIONS
        self.alternative_options = case.get("alternative_options") or ALTERNATIVE_OPTIONS
        self.interchange_effects = case.get("interchange_effects") or INTERCHANGE_EFFECTS
        self.stage_specials = case.get("stage_specials") or STAGE_SPECIALS
        self.consequence_rules = case.get("consequence_rules") or CONSEQUENCE_RULES
        self.round_config = case.get("round_config") or ROUND_CONFIG
        self.score_weights = active_score_weights(
            self.features.get("score_rebalance", True)
        )
        self.cost_scale = float(case.get("cost_scale", COST_SCALE))
        self.return_windows = case.get("return_windows") or RETURN_WINDOWS
        self.false_signals = case.get("false_signals") or FALSE_SIGNALS
        self.market = {
            "price_base": case.get("price_base", PRICE_BASE),
            "price_decay": case.get("price_decay", PRICE_DECAY),
            "price_drop_per_ton": case.get("price_drop_per_ton", PRICE_DROP_PER_TON),
            "price_floor": case.get("price_floor", PRICE_FLOOR),
        }

    # --- Accesorios del caso ---

    def _stage(self, stage_id: str) -> Dict[str, Any]:
        for stage in self.stages:
            if stage["id"] == stage_id:
                return stage
        raise ValueError(f"Etapa inválida: {stage_id}")

    def _line(self, line_id: str) -> Dict[str, Any]:
        line = self._line_map.get(line_id)
        if line is None:
            raise ValueError(f"Línea inválida: {line_id}")
        return line

    def _active_line_ids(self, stage_id: str) -> List[str]:
        """Líneas que el motor ejecuta en una etapa (visibles + automáticas)."""
        if not self.features.get("stage_specific_lines"):
            return list(self.line_ids)
        ids = self.stage_line_ids.get(stage_id)
        if not ids:
            return list(self.line_ids)
        return [lid for lid in ids if lid in self._line_map]

    def _visible_line_ids(self, stage_id: str) -> List[str]:
        """Líneas que se muestran y se votan en una etapa."""
        if not self.features.get("stage_specific_lines"):
            return list(self.line_ids)
        ids = self.visible_stage_line_ids.get(stage_id)
        if not ids:
            return self._active_line_ids(stage_id)
        return [lid for lid in ids if lid in self._line_map]

    def _round_config(self, stage_id: str, stage_round: int) -> Dict[str, Any]:
        """Configuración de la ronda desde el caso (editable por el docente)."""
        rounds = self.round_config.get(stage_id, []) if isinstance(self.round_config, dict) else []
        if not rounds:
            return {
                "stage_id": stage_id,
                "stage_round": stage_round,
                "learning_goal": "",
                "event": "",
                "debrief_question": "",
            }
        idx = min(max(int(stage_round), 0), len(rounds) - 1)
        cfg = rounds[idx]
        return {
            "stage_id": stage_id,
            "stage_round": stage_round,
            "learning_goal": cfg.get("learning_goal", ""),
            "event": cfg.get("event", ""),
            "debrief_question": cfg.get("debrief_question", ""),
        }

    def _stage_options(
        self,
        stage_id: str,
        line_id: str,
        *,
        prebuy: bool = False,
        prebuy_discount: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        stage = self._stage(stage_id)
        specials = self.stage_specials.get(stage_id, {}).get(line_id, {})
        alternatives = (
            (self.alternative_options.get(line_id) or {})
            if self.features.get("alternative_tradeoffs")
            else {}
        )
        if prebuy_discount is None:
            discount = 0.20 if prebuy else 0.0
        else:
            discount = float(prebuy_discount)
        options: List[Dict[str, Any]] = []
        for base in self.line_options[line_id]:
            cost = base["cost"] * stage["cost_factor"] * self.cost_scale
            cap = base["cap"] * stage["cap_factor"]
            if discount and line_id == "insumos":
                cost *= 1.0 - discount
            opt = {
                "key": base["key"],
                "text": base["text"],
                "cost": round(cost, 1),
                "capability": round(cap, 1),
                "risk": base["risk"],
                "effects": dict(base.get("effects", {})),
            }
            override = alternatives.get(base["key"])
            if override:
                opt.update({k: v for k, v in override.items() if k != "effects"})
                if "effects" in override:
                    opt["effects"] = {**opt["effects"], **override["effects"]}
            if base["key"] in specials:
                opt.update(specials[base["key"]])
            options.append(opt)
        return options

    def _market_price(self, round_index: float, tons_sold: float) -> float:
        price = self.market["price_base"] * (
            (1.0 - self.market["price_decay"]) ** round_index
        ) - self.market["price_drop_per_ton"] * tons_sold
        return round(max(self.market["price_floor"], price), 3)

    def _default_rounds(self) -> Dict[str, int]:
        return {stage["id"]: stage["rounds"] for stage in self.stages}

    # --- Utilidades ---

    def _current_round(self, state: CompetitionState) -> RoundState:
        if not state.rounds:
            raise ValueError("La competición no tiene rondas abiertas")
        return state.rounds[-1]

    def _get_line_state(
        self, state: CompetitionState, group_id: str, line_id: str, *, create: bool = False
    ) -> Optional[LineState]:
        round_state = self._current_round(state)
        group_lines = round_state.lines.get(group_id)
        if group_lines is None:
            return None
        line = group_lines.get(line_id)
        if line is None and create:
            line = LineState(line_id=line_id)
            group_lines[line_id] = line
        return line

    def _option(
        self,
        stage_id: str,
        line_id: str,
        option_key: str,
        *,
        prebuy: bool = False,
        prebuy_discount: Optional[float] = None,
    ) -> Dict[str, Any]:
        for opt in self._stage_options(
            stage_id, line_id, prebuy=prebuy, prebuy_discount=prebuy_discount
        ):
            if opt["key"] == option_key:
                return opt
        raise ValueError(f"Opción inválida: {option_key}")

    def _prebuy_discount(self, group: GroupState) -> float:
        """Descuento de insumos de Vuelta: fuerte (T3) > prebuy individidual."""
        if not self.features.get("early_interaction"):
            return 0.20 if group.flags.get("prebuy_insumos") else 0.0
        if group.flags.get("prebuy_insumos_strong"):
            return SUPPLY_PREBUY_DISCOUNT
        if group.flags.get("prebuy_insumos"):
            return 0.20
        return 0.0

    def _group_for(self, state: CompetitionState, learner_id: str) -> Optional[GroupState]:
        for group in state.groups.values():
            if learner_id in group.members:
                return group
        return None

    # --- Ciclo de vida ---

    def create_competition(
        self,
        *,
        competition_id: str,
        cohort_id: str,
        lo_id: str,
        ecosystem_id: str,
        teacher_id: str,
        groups: List[Dict[str, Any]],
        shared: Optional[Dict[str, Any]] = None,
        deadline_minutes: int = 1440,
        stage_rounds: Optional[Dict[str, int]] = None,
        seed: Optional[int] = None,
    ) -> CompetitionState:
        rounds = self._default_rounds()
        if stage_rounds:
            for key, value in stage_rounds.items():
                if key in rounds and value and value > 0:
                    rounds[key] = int(value)
        if seed is None:
            seed = int.from_bytes(
                hashlib.md5(competition_id.encode("utf-8")).digest()[:4], "big"
            )
        state = CompetitionState(
            competition_id=competition_id,
            cohort_id=cohort_id,
            lo_id=lo_id,
            case_id=self.case["id"],
            ecosystem_id=ecosystem_id,
            teacher_id=teacher_id,
            shared=dict(shared or initial_shared_state()),
            deadline_minutes=deadline_minutes,
            stage_rounds=rounds,
            seed=int(seed),
        )
        for g in groups:
            members = list(g.get("members", []))
            state.groups[g["group_id"]] = GroupState(
                group_id=g["group_id"],
                name=g.get("name", g["group_id"]),
                members=members,
                is_ai=g.get("is_ai", False),
                ai_strategy=g.get("ai_strategy", "cautious"),
                variables=initial_group_state(),
                roles=assign_roles(members),
                crew=[dict(m) for m in CREW_NAMES],
            )
        self.states[competition_id] = state
        return state

    def start(self, state: CompetitionState) -> RoundState:
        state.status = "active"
        return self.open_round(state)

    def open_round(self, state: CompetitionState) -> Optional[RoundState]:
        if state.stage_index >= len(self.stages):
            state.status = "finished"
            return None
        stage = self.stages[state.stage_index]
        active_ids = self._active_line_ids(stage["id"])
        round_state = RoundState(
            round_id=str(uuid.uuid4()),
            stage_id=stage["id"],
            stage_round=state.stage_round,
            round_index=len(state.rounds),
            deadline=_now() + timedelta(minutes=state.deadline_minutes),
            lines={
                gid: {line_id: LineState(line_id=line_id) for line_id in active_ids}
                for gid in state.groups
            },
        )
        state.rounds.append(round_state)
        state.current_round = len(state.rounds) - 1
        self._create_interchange_offers(state, round_state)
        return round_state

    # --- Propuestas y votación ---

    def choose(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        line_id: str,
        option_key: str,
        confidence: float = 0.8,
        justification: str = "",
    ) -> LineState:
        """Un miembro elige una opción para una línea: propone y vota a la vez."""
        group = state.groups.get(group_id)
        if group is None:
            raise ValueError("Grupo no encontrado")
        if learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        self._line(line_id)
        round_state = self._current_round(state)
        if line_id not in self._visible_line_ids(round_state.stage_id):
            raise ValueError(f"La línea {line_id} no está activa en esta etapa")
        self._option(
            round_state.stage_id,
            line_id,
            option_key,
            prebuy=bool(group.flags.get("prebuy_insumos")),
            prebuy_discount=self._prebuy_discount(group),
        )

        line = self._get_line_state(state, group_id, line_id, create=True)
        assert line is not None
        existing = next((p for p in line.proposals if p["learner_id"] == learner_id), None)
        if existing is None:
            line.proposals.append({"learner_id": learner_id, "option_key": option_key})
        else:
            existing["option_key"] = option_key
        line.votes[learner_id] = option_key
        line.confidence[learner_id] = max(0.0, min(1.0, float(confidence)))
        line.justifications[learner_id] = (justification or "").strip()
        self._maybe_decide(group, line, line_id)
        return line

    def dissent(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        line_id: str,
        reason: str,
    ) -> Dict[str, Any]:
        """La minoría registra su razón después del resultado de la línea."""
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        line = self._get_line_state(state, group_id, line_id, create=True)
        assert line is not None
        line.dissent[learner_id] = (reason or "").strip()
        self._record_individual_evidence(
            state,
            learner_id,
            "role_dissent_recorded",
            line_id,
            {"line_id": line_id, "reason": reason[:200]},
            f"Disidencia en {line_id}: {reason[:80]}",
        )
        return {"ok": True, "line_id": line_id}

    def set_withhold(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        withhold: bool,
    ) -> Dict[str, Any]:
        """El grupo decide retener la venta esta ronda (posible cártel)."""
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        group.withhold_votes[learner_id] = bool(withhold)
        yes = sum(1 for v in group.withhold_votes.values() if v)
        group.withhold = bool(group.members) and yes > len(group.members) / 2
        self._apply_withhold_consequences(state, group)
        return {"withhold": group.withhold, "votes": dict(group.withhold_votes)}

    def _apply_withhold_consequences(self, state: CompetitionState, group: GroupState) -> None:
        """Retener estando aliado cuesta reputación (también para IA)."""
        if group.withhold and self._has_alliance(state, group.group_id):
            group.variables["reputation"] = _clamp(
                group.variables.get("reputation", 50.0) - BETRAYAL_HIT, "reputation"
            )

    # --- T3 · mercado de insumos con oferta limitada ---

    def _supply_lots(self) -> List[Dict[str, Any]]:
        lots = self.case.get("supply_lots") or SUPPLY_LOTS
        return [dict(lot) for lot in lots]

    def _group_supply_bid(self, group: GroupState) -> Optional[str]:
        best: Optional[tuple] = None
        for learner_id, lot_id in group.supply_bids.items():
            lot = next((l for l in self._supply_lots() if l["id"] == lot_id), None)
            if lot is None:
                continue
            key = (float(lot["price"]), learner_id)
            if best is None or key > best[0]:
                best = (key, lot_id)
        return best[1] if best else None

    def place_supply_bid(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        lot_id: str,
    ) -> Dict[str, Any]:
        """Puja por un lote del mercado de insumos (T3)."""
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        round_state = self._current_round(state)
        if not self.features.get("early_interaction"):
            raise ValueError("El mercado de insumos está desactivado")
        if (
            round_state.stage_id != SUPPLY_MARKET_STAGE
            or round_state.stage_round != SUPPLY_MARKET_ROUND
        ):
            raise ValueError("El mercado de insumos solo está abierto en la ronda indicada")
        valid = {lot["id"]: lot for lot in self._supply_lots()}
        if lot_id not in valid:
            raise ValueError(f"Lote inválido: {lot_id}")
        if float(valid[lot_id]["price"]) > float(group.variables.get("budget", 0.0)):
            raise ValueError("No tienes presupuesto para ese lote")
        group.supply_bids[learner_id] = lot_id
        return {
            "supply_bids": dict(group.supply_bids),
            "group_bid": self._group_supply_bid(group),
        }

    def resolve_supply_market(
        self, state: CompetitionState, round_state: RoundState
    ) -> Dict[str, str]:
        """Asigna los lotes por precio y orden de grupo; cobra y fija descuento."""
        if not self.features.get("early_interaction"):
            return {}
        if (
            round_state.stage_id != SUPPLY_MARKET_STAGE
            or round_state.stage_round != SUPPLY_MARKET_ROUND
        ):
            return {}
        lots = self._supply_lots()
        by_id = {lot["id"]: lot for lot in lots}
        available = {lot["id"]: dict(lot) for lot in lots}
        requests: List[tuple] = []
        for gid in sorted(state.groups):
            group = state.groups[gid]
            lot_id = self._group_supply_bid(group)
            if lot_id is None and group.is_ai:
                lot_id = ai_supply_choice(
                    group.ai_strategy,
                    list(available.values()),
                    {"shared": state.shared, "group": group.variables},
                )
                if lot_id:
                    group.supply_bids["__ai__"] = lot_id
            if lot_id:
                requests.append((gid, lot_id))
        requests.sort(
            key=lambda item: (-float(by_id[item[1]]["price"]), item[0])
        )
        assigned: Dict[str, str] = {}
        for gid, lot_id in requests:
            if lot_id not in available:
                continue
            lot = available.pop(lot_id)
            group = state.groups[gid]
            group.supply_lot = lot["id"]
            group.flags["prebuy_insumos_strong"] = True
            self._resolve_spend(group, float(lot["price"]), round_state)
            assigned[gid] = lot["id"]
        if assigned:
            state.events.append(
                {
                    "type": "supply_market_resolved",
                    "stage": SUPPLY_MARKET_STAGE,
                    "assigned": assigned,
                    "at": _now().isoformat(),
                }
            )
        return assigned

    # --- Subasta de ventanas de lanzamiento ---

    def place_bid(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        window_id: str,
        amount: float,
    ) -> Dict[str, Any]:
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        valid = {w["id"] for w in RETURN_WINDOWS}
        if window_id not in valid:
            raise ValueError(f"Ventana inválida: {window_id}")
        group.bids[learner_id] = {"window_id": window_id, "amount": round(float(amount), 1)}
        return {"bids": dict(group.bids), "group_bid": self._group_bid(group)}

    def _group_bid(self, group: GroupState) -> Optional[Dict[str, Any]]:
        best: Optional[Dict[str, Any]] = None
        for bid in group.bids.values():
            if best is None or bid["amount"] > best["amount"]:
                best = bid
        return dict(best) if best else None

    def resolve_auction(self, state: CompetitionState, round_state: RoundState) -> Dict[str, Any]:
        """Asigna ventanas por puja: la más alta se lleva la ventana que pidió."""
        # Los grupos IA también pujan (auditable y determinista).
        for gid, group in state.groups.items():
            if group.is_ai and self._group_bid(group) is None:
                auto = ai_window_bid(
                    group.ai_strategy,
                    {
                        "shared": state.shared,
                        "group": group.variables,
                        "windows": self.return_windows,
                        "seed": state.seed,
                        "group_id": gid,
                        "bid_scale": self.cost_scale,
                    },
                )
                if auto:
                    group.bids["__ai__"] = dict(auto)
        requests = [(gid, self._group_bid(g)) for gid, g in state.groups.items()]
        # Empates y sin puja: orden determinista con semilla (auditabilidad),
        # para que la posición del grupo no regale la mejor ventana.
        rng = random.Random(f"{state.seed}:auction")
        requests.sort(
            key=lambda r: (
                r[1] is not None,
                (r[1]["amount"] if r[1] else 0.0),
                rng.random(),
            ),
            reverse=True,
        )
        available = {w["id"]: dict(w) for w in self.return_windows}
        assigned: Dict[str, Dict[str, Any]] = {}
        for gid, bid in requests:
            if bid and bid["window_id"] in available:
                assigned[gid] = available.pop(bid["window_id"])
        for gid, _ in requests:
            if gid in assigned:
                continue
            if available:
                best_id = max(available, key=lambda k: available[k]["price_multiplier"])
                assigned[gid] = available.pop(best_id)
            else:
                # Más grupos que ventanas: se repite la ventana por defecto.
                default_window = next(
                    (w for w in self.return_windows if w["id"] == "media"),
                    self.return_windows[-1],
                )
                assigned[gid] = dict(default_window)
        for gid, window in assigned.items():
            group = state.groups[gid]
            group.window = dict(window)
            bid = self._group_bid(group)
            if bid:
                self._resolve_spend(group, float(bid["amount"]), round_state)
        result = {gid: assigned[gid]["id"] for gid in assigned}
        state.events.append(
            {
                "type": "auction_resolved",
                "stage": "vuelta",
                "windows": result,
                "at": _now().isoformat(),
            }
        )
        return {"windows": result, "assigned": {gid: assigned[gid] for gid in assigned}}

    # --- Negociación formal entre grupos ---

    def propose_agreement(
        self,
        state: CompetitionState,
        from_group_id: str,
        learner_id: str,
        target_group_id: str,
        kind: str,
    ) -> Dict[str, Any]:
        if kind not in AGREEMENT_KINDS:
            raise ValueError(f"Tipo de acuerdo inválido: {kind}")
        if from_group_id not in state.groups or target_group_id not in state.groups:
            raise ValueError("Grupo no encontrado")
        if learner_id not in state.groups[from_group_id].members:
            raise ValueError("El estudiante no pertenece al grupo")
        agreement = {
            "id": uuid.uuid4().hex[:12],
            "kind": kind,
            "from": from_group_id,
            "to": target_group_id,
            "status": "pending",
            "proposed_by": learner_id,
            "responded_by": None,
            "at": _now().isoformat(),
        }
        state.agreements.append(agreement)
        return agreement

    def respond_agreement(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        agreement_id: str,
        accept: bool,
    ) -> Dict[str, Any]:
        agreement = next((a for a in state.agreements if a["id"] == agreement_id), None)
        if agreement is None:
            raise ValueError("Acuerdo no encontrado")
        if group_id != agreement["to"]:
            raise ValueError("Solo el grupo destino puede responder")
        if learner_id not in state.groups[group_id].members:
            raise ValueError("El estudiante no pertenece al grupo")
        return self._apply_agreement_decision(state, agreement, accept, responder=learner_id)

    def _apply_agreement_decision(
        self,
        state: CompetitionState,
        agreement: Dict[str, Any],
        accept: bool,
        *,
        responder: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Aplica la respuesta a un acuerdo (también usado por grupos IA)."""
        agreement["status"] = "accepted" if accept else "rejected"
        agreement["responded_by"] = responder
        agreement["responded_at"] = _now().isoformat()
        if accept and agreement.get("kind") == "intercambio":
            self._apply_interchange(state, agreement)
        return agreement

    def _apply_interchange(self, state: CompetitionState, agreement: Dict[str, Any]) -> None:
        """Efectos de un intercambio aceptado (M2): repuestos o información."""
        offer_kind = (agreement.get("meta") or {}).get("offer_kind", "repuestos")
        effects = self.interchange_effects.get(offer_kind, {})
        for gid in (agreement["from"], agreement["to"]):
            group = state.groups.get(gid)
            if group is None:
                continue
            for key, delta in effects.items():
                group.variables[key] = _clamp(
                    group.variables.get(key, 0.0) + float(delta), key
                )
            other = agreement["to"] if gid == agreement["from"] else agreement["from"]
            group.flags[f"intel_{other}"] = True
        state.events.append(
            {
                "type": "interchange_accepted",
                "stage": INTERCHANGE_STAGE,
                "from": agreement["from"],
                "to": agreement["to"],
                "offer_kind": offer_kind,
                "at": _now().isoformat(),
            }
        )

    def _create_interchange_offers(self, state: CompetitionState, round_state: RoundState) -> None:
        """M2 · genera ofertas de intercambio entre rivales (deterministas)."""
        if not self.features.get("early_interaction"):
            return
        if (
            round_state.stage_id != INTERCHANGE_STAGE
            or round_state.stage_round != INTERCHANGE_ROUND
        ):
            return
        group_ids = sorted(state.groups)
        if len(group_ids) < 2:
            return
        existing = {
            (a.get("from"), a.get("to"))
            for a in state.agreements
            if a.get("kind") == "intercambio"
        }
        rng = random.Random(f"{state.seed}:interchange:{round_state.round_index}")
        for i, from_id in enumerate(group_ids):
            to_id = group_ids[(i + 1) % len(group_ids)]
            if (from_id, to_id) in existing:
                continue
            offer_kind = INTERCHANGE_KINDS[rng.randrange(len(INTERCHANGE_KINDS))]
            state.agreements.append(
                {
                    "id": uuid.uuid4().hex[:12],
                    "kind": "intercambio",
                    "from": from_id,
                    "to": to_id,
                    "status": "pending",
                    "proposed_by": None,
                    "responded_by": None,
                    "meta": {"offer_kind": offer_kind, "round_index": round_state.round_index},
                    "at": _now().isoformat(),
                }
            )

    def _resolve_ai_interchanges(self, state: CompetitionState, round_state: RoundState) -> None:
        """Los grupos IA responden las ofertas de intercambio de su ronda."""
        for agreement in list(state.agreements):
            if agreement.get("kind") != "intercambio" or agreement.get("status") != "pending":
                continue
            target = state.groups.get(agreement.get("to"))
            if target is None or not target.is_ai:
                continue
            offer_kind = (agreement.get("meta") or {}).get("offer_kind", "repuestos")
            accept = ai_interchange_response(
                target.ai_strategy,
                offer_kind,
                {"shared": state.shared, "group": target.variables},
            )
            self._apply_agreement_decision(state, agreement, accept)

    def _has_alliance(self, state: CompetitionState, group_id: str) -> bool:
        for a in state.agreements:
            if a["status"] != "accepted" or a["kind"] != "alianza":
                continue
            if a["from"] == group_id or a["to"] == group_id:
                return True
        return False

    def vote(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        line_id: str,
        option_key: str,
        confidence: float = 0.8,
        justification: str = "",
    ) -> LineState:
        return self.choose(state, group_id, learner_id, line_id, option_key, confidence, justification)

    def _maybe_decide(self, group: GroupState, line: LineState, line_id: str) -> None:
        if not group.members:
            return
        if len(line.votes) >= len(group.members):
            self._decide(group, line, line_id)

    def _tally(self, group: GroupState, line: LineState, line_id: str) -> tuple[Optional[str], bool]:
        if not line.votes:
            return None, False
        counts: Dict[str, int] = {}
        for option_key in line.votes.values():
            counts[option_key] = counts.get(option_key, 0) + 1
        best = max(counts.values())
        top = [key for key, n in counts.items() if n == best]
        if len(top) == 1:
            winner = top[0]
        else:
            # Desempate transparente: el rol experto en esa línea.
            expert = expert_for_line(line_id)
            winner = None
            if expert:
                for option_key in top:
                    if any(
                        line.votes.get(member) == option_key and group.roles.get(member) == expert
                        for member in line.votes
                    ):
                        winner = option_key
                        break
            if winner is None:
                for proposal in line.proposals:
                    if proposal["option_key"] in top:
                        winner = proposal["option_key"]
                        break
            if winner is None:
                winner = sorted(top)[0]
        return winner, best > sum(counts.values()) / 2

    def _decide(self, group: GroupState, line: LineState, line_id: str) -> None:
        winner, majority = self._tally(group, line, line_id)
        if winner is None:
            return
        line.winner = winner
        line.majority = majority
        # Fase b · un empate conflictivo cuesta cohesión; Liderazgo B lo evita.
        if not majority and not line.trust_penalty_applied:
            consensus = float(group.variables.get("consensus_bonus", 0.0))
            if consensus < CONSENSUS_BONUS_NEEDED:
                group.variables["team_trust"] = _clamp(
                    group.variables.get("team_trust", 70.0) - TIE_TRUST_HIT,
                    "team_trust",
                )
            line.trust_penalty_applied = True

    # --- Economía interna ---

    def _record_flow(
        self,
        group: GroupState,
        round_state: RoundState,
        *,
        cost: float = 0.0,
        revenue: float = 0.0,
        interest: float = 0.0,
        death_cost: float = 0.0,
    ) -> None:
        net = revenue - cost - interest - death_cost
        group.cash_flows.append(
            {
                "round_index": round_state.round_index,
                "stage_id": round_state.stage_id,
                "stage_index": self._stage_index_of(round_state.stage_id),
                "cost": round(cost, 2),
                "revenue": round(revenue, 2),
                "interest": round(interest, 2),
                "death_cost": round(death_cost, 2),
                "net": round(net, 2),
            }
        )

    def _stage_index_of(self, stage_id: str) -> int:
        for i, stage in enumerate(self.stages):
            if stage["id"] == stage_id:
                return i
        return 0

    def _resolve_spend(self, group: GroupState, amount: float, round_state: RoundState) -> None:
        v = group.variables
        new_budget = v.get("budget", 0.0) - amount
        if new_budget < 0:
            v["debt"] = _clamp(v.get("debt", 0.0) + (-new_budget), "debt")
            new_budget = 0.0
        v["budget"] = _clamp(new_budget, "budget")
        self._record_flow(group, round_state, cost=amount)

    def _accrue_interest(self, group: GroupState, round_state: RoundState) -> None:
        v = group.variables
        debt = v.get("debt", 0.0)
        interest = round(debt * DEBT_RATE, 2)
        if interest > 0:
            v["debt"] = _clamp(debt + interest, "debt")
            self._record_flow(group, round_state, interest=interest)

    def _sell(self, state: CompetitionState, group: GroupState, tons: float, round_state: RoundState) -> None:
        if tons <= 0:
            return
        base_price = self._market_price(round_state.round_index, state.shared.get("tons_sold", 0.0))
        factor = reputation_factor(
            group.variables.get("reputation", 50.0),
            license_lost=bool(group.flags.get("license_lost")),
        )
        if group.flags.get("cartel"):
            factor *= 1.0 + CARTEL_BONUS
        if group.flags.get("comeback"):
            factor *= 1.0 + COMEBACK_BONUS
        if group.window:
            factor *= float(group.window.get("price_multiplier", 1.0))
        if self._has_alliance(state, group.group_id):
            factor *= 1.0 + AGREEMENT_BONUS
        price = max(PRICE_FLOOR, base_price * factor)
        revenue = round(tons * price, 2)
        v = group.variables
        v["revenue"] = _clamp(v.get("revenue", 0.0) + revenue, "revenue")
        v["sold"] = _clamp(v.get("sold", 0.0) + tons, "sold")
        v["material_returned"] = _clamp(v.get("material_returned", 0.0) + tons, "material_returned")
        state.shared["tons_sold"] = state.shared.get("tons_sold", 0.0) + tons
        # La primera llegada paga la deuda.
        debt = v.get("debt", 0.0)
        pay = min(debt, revenue)
        v["debt"] = round(debt - pay, 2)
        v["budget"] = _clamp(v.get("budget", 0.0) + (revenue - pay), "budget")
        if group.first_arrival_round is None:
            group.first_arrival_round = round_state.round_index
        self._record_flow(group, round_state, revenue=revenue)

    def _process_arrivals(self, state: CompetitionState, round_state: RoundState) -> None:
        # Orden de venta determinista con semilla: sin posición privilegiada.
        rng = random.Random(f"{state.seed}:{round_state.round_index}:arrivals")
        order = sorted(state.groups)
        rng.shuffle(order)
        # Primero, lo retenido en rondas anteriores (si no hay retención activa).
        for group_id in order:
            group = state.groups[group_id]
            if group.withhold:
                continue
            if group.withheld:
                for shipment in group.withheld:
                    self._sell(state, group, shipment["tons"], round_state)
                group.withheld = []
        # Ahora, los arribos de esta ronda.
        for group_id in order:
            group = state.groups[group_id]
            if not group.pending_shipments:
                continue
            remaining: List[Dict[str, Any]] = []
            for shipment in group.pending_shipments:
                if shipment["arrive_round"] <= round_state.round_index:
                    if group.withhold:
                        group.withheld.append(shipment)
                    else:
                        self._sell(state, group, shipment["tons"], round_state)
                else:
                    remaining.append(shipment)
            group.pending_shipments = remaining

    def _schedule_shipments(self, state: CompetitionState, group: GroupState) -> None:
        v = group.variables
        production = v.get("production", 0.0)
        capacity = self._capacity(group)
        v["transport_capacity"] = _clamp(capacity, "transport_capacity")
        if production <= 0 or capacity <= 0:
            v["rockets"] = 0.0
            group.pending_shipments = []
            return
        rockets = int(math.ceil(production / capacity))
        v["rockets"] = float(rockets)
        start = state.current_round
        offset = int(group.window.get("arrival_offset", 0)) if group.window else 0
        shipments: List[Dict[str, Any]] = []
        remaining = production
        slippage = int(round(float(v.get("return_slippage", 0.0))))
        # La ventana y el deslizamiento cambian el precio del arribo, pero no
        # dejan carga sin vender: todo se coloca como muy tarde en la última
        # ronda de Vuelta (calibración de economía, Fase f).
        total_rounds = sum(
            int(state.stage_rounds.get(s["id"], s["rounds"])) for s in self.stages
        )
        last_round = max(start, total_rounds - 1)
        for i in range(rockets):
            tons = round(min(capacity, remaining), 2)
            arrive = min(
                last_round,
                max(start, start + i + RETURN_LAG + offset + slippage),
            )
            shipments.append(
                {
                    "depart_round": start + i,
                    "arrive_round": arrive,
                    "tons": tons,
                }
            )
            remaining -= tons
        group.pending_shipments = shipments

    def _compute_npv(self, group: GroupState) -> float:
        npv = 0.0
        for flow in group.cash_flows:
            stage_index = flow.get("stage_index", 0)
            npv += flow.get("net", 0.0) / ((1.0 + DISCOUNT_RATE) ** stage_index)
        npv = round(npv, 2)
        group.variables["npv"] = npv
        return npv

    # --- Resolución ---

    def resolve_round(self, state: CompetitionState, *, force: bool = False) -> RoundResult:
        round_state = self._current_round(state)
        deadline_expired = round_state.deadline is not None and _now() >= round_state.deadline
        all_decided = all(
            line.winner is not None
            for group_lines in round_state.lines.values()
            for line in group_lines.values()
        )
        if not (all_decided or deadline_expired or force):
            return RoundResult(
                round_id=round_state.round_id,
                stage_id=round_state.stage_id,
                stage_round=round_state.stage_round,
                resolved=False,
                winners={},
                carry_overs=[],
                events=[],
                shared_after=dict(state.shared),
                event_ids=[],
            )

        for group in state.groups.values():
            group.flags["cartel"] = False

        winners: Dict[str, Dict[str, str]] = {}
        carry_overs: List[str] = []
        for group_id, group in state.groups.items():
            group_lines = round_state.lines.get(group_id, {})
            winners[group_id] = {}
            prebuy = bool(group.flags.get("prebuy_insumos"))
            discount = self._prebuy_discount(group)
            spend = 0.0
            if group.flags.get("investigation_rounds", 0) > 0 and not group.is_ai:
                # Una investigación frena la ronda: todo en piloto automático.
                group.flags["investigation_rounds"] = group.flags.get("investigation_rounds", 0) - 1
                for line in group_lines.values():
                    line.votes = {}
                    line.winner = None
            hot_ids = set(
                hot_lines(round_state.round_index, self._visible_line_ids(round_state.stage_id))
            )
            for line_id in self._active_line_ids(round_state.stage_id):
                line = group_lines.get(line_id) or LineState(line_id=line_id)
                if line.winner is None:
                    self._decide(group, line, line_id)
                winner = line.winner
                if winner is None:
                    winner = group.last_winners.get(line_id)
                if group.is_ai and line_id in hot_ids:
                    # Los IA re-deciden las líneas calientes cada ronda (como
                    # haría un grupo humano): su estrategia puede adaptarse.
                    winner = ai_decision(
                        group.ai_strategy,
                        self._stage_options(
                            round_state.stage_id,
                            line_id,
                            prebuy=prebuy,
                            prebuy_discount=discount,
                        ),
                        {
                            "shared": state.shared,
                            "group": group.variables,
                            "line_id": line_id,
                            "stage_id": round_state.stage_id,
                            "seed": state.seed,
                            "group_id": group_id,
                        },
                    )
                elif winner is None:
                    if group.is_ai:
                        winner = ai_decision(
                            group.ai_strategy,
                            self._stage_options(
                                round_state.stage_id,
                                line_id,
                                prebuy=prebuy,
                                prebuy_discount=discount,
                            ),
                            {
                                "shared": state.shared,
                                "group": group.variables,
                                "line_id": line_id,
                                "stage_id": round_state.stage_id,
                                "seed": state.seed,
                                "group_id": group_id,
                            },
                        )
                    else:
                        winner = "C"
                    line.is_carry_over = True
                    carry_overs.append(f"{group_id}:{line_id}")
                option = self._option(
                    round_state.stage_id,
                    line_id,
                    winner,
                    prebuy=prebuy,
                    prebuy_discount=discount,
                )
                self._apply_option(group, line_id, option)
                spend += option["cost"]
                line.winner = winner
                group.last_winners[line_id] = winner
                winners[group_id][line_id] = winner

            self._resolve_spend(group, spend, round_state)

            if round_state.stage_id == "minado":
                v = group.variables
                extraction = extraction_per_round(
                    v.get("talento", 0.0), v.get("insumos", 0.0), v.get("estructura", 0.0)
                )
                v["production"] = _clamp(v.get("production", 0.0) + extraction, "production")

            self._apply_synergies(group)
            round_state.debrief[group_id] = {
                "winners": dict(winners[group_id]),
                "spend": round(spend, 2),
                "capabilities": {
                    lid: round(group.variables.get(lid, 0.0), 1)
                    for lid in self._active_line_ids(round_state.stage_id)
                },
                "variables_after": {
                    key: group.variables.get(key, 0.0)
                    for key in (
                        "budget",
                        "production",
                        "progress",
                        "revenue",
                        "sold",
                        "fuel_stock",
                        "team_trust",
                        "rocket_risk",
                    )
                },
            }

        # Fase d · interacciones tempranas.
        self.resolve_supply_market(state, round_state)
        self._resolve_ai_interchanges(state, round_state)

        if round_state.stage_id == "vuelta":
            # Los grupos IA también deciden si retienen (V2).
            for group in state.groups.values():
                if group.is_ai:
                    withholding = sum(
                        1
                        for other in state.groups.values()
                        if other.group_id != group.group_id and other.withhold
                    )
                    group.withhold = ai_withhold(
                        group.ai_strategy,
                        {
                            "withholding": withholding,
                            "stage_round": round_state.stage_round,
                            "market_price": self._market_price(
                                round_state.round_index, state.shared.get("tons_sold", 0.0)
                            ),
                        },
                    )
                    self._apply_withhold_consequences(state, group)
            cartel = [g for g in state.groups.values() if g.withhold]
            if len(cartel) >= 2:
                for g in cartel:
                    g.flags["cartel"] = True
            self._process_arrivals(state, round_state)

        shared = dict(state.shared)
        shared["mission_day"] = shared.get("mission_day", 0) + 1
        shared["launch_window"] = max(0, shared.get("launch_window", 0) - 1)
        state.shared = shared

        for group in state.groups.values():
            self._compute_npv(group)

        round_state.status = "resolved"
        round_state.resolved_at = _now()

        event_ids = self._record_evidence(state, round_state, winners)

        return RoundResult(
            round_id=round_state.round_id,
            stage_id=round_state.stage_id,
            stage_round=round_state.stage_round,
            resolved=True,
            winners=winners,
            carry_overs=carry_overs,
            events=[],
            shared_after=dict(shared),
            event_ids=event_ids,
        )

    def _apply_option(self, group: GroupState, line_id: str, option: Dict[str, Any]) -> None:
        variables = group.variables
        variables[line_id] = _clamp(variables.get(line_id, 0.0) + option["capability"], line_id)
        for key, delta in option.get("effects", {}).items():
            variables[key] = _clamp(variables.get(key, 0.0) + delta, key)
        if option.get("prebuy"):
            group.flags["prebuy_insumos"] = True

    def _apply_synergies(self, group: GroupState) -> List[str]:
        """Bonos por combinar líneas; evitan la opción dominante por línea."""
        hits: List[str] = []
        for syn in SYNERGIES:
            if all(group.variables.get(lid, 0.0) >= syn["threshold"] for lid in syn["lines"]):
                for key, delta in syn.get("effects", {}).items():
                    group.variables[key] = _clamp(group.variables.get(key, 0.0) + delta, key)
                group.flags[f"synergy_{syn['id']}"] = True
                hits.append(syn["id"])
        return hits

    def _capacity(self, group: GroupState) -> float:
        v = group.variables
        capacity = rocket_capacity(v.get("propulsion", 0.0), v.get("estructura", 0.0))
        bonus = 0.0
        for syn in SYNERGIES:
            if syn.get("capacity_bonus") and group.flags.get(f"synergy_{syn['id']}"):
                bonus = max(bonus, float(syn["capacity_bonus"]))
        # Fase b · logística y estructura pueden quitar o sumar toneladas.
        return max(1.0, capacity * (1.0 + bonus) + float(v.get("capacity_bonus", 0.0)))

    # --- Consecuencias y gate de etapa ---

    def _stage_complete(self, state: CompetitionState, stage: Dict[str, Any]) -> bool:
        max_rounds = state.stage_rounds.get(stage["id"], stage["rounds"])
        if state.stage_round + 1 >= max_rounds:
            return True
        human = [g for g in state.groups.values() if not g.is_ai and g.members]
        if human:
            avg = sum(g.variables.get("progress", 0.0) for g in human) / len(human)
            if avg >= stage["progress_target"]:
                return True
        return False

    def _apply_consequences(
        self,
        state: CompetitionState,
        group: GroupState,
        stage_id: str,
        round_state: RoundState,
    ) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []
        recoverable = bool(self.features.get("recoverable_damage"))
        rng = random.Random(f"{state.seed}:{stage_id}:{group.group_id}")
        for rule in self.consequence_rules:
            if rule["stage"] != stage_id:
                continue
            if group.flags.get(rule["id"]):
                continue
            probability = float(rule["probability"](group.variables, group.variables))
            roll = rng.random()
            if roll >= probability:
                continue
            group.flags[rule["id"]] = True
            if rule.get("flag"):
                group.flags[rule["flag"]] = True

            is_grave = rule["id"] == "rocket_exploded" and recoverable
            effects = (
                {"progress": -30.0}
                if is_grave
                else rule.get("effects", {})
            )
            for key, delta in effects.items():
                if key == "returned_early":
                    group.flags["returned_early"] = True
                else:
                    group.variables[key] = _clamp(group.variables.get(key, 0.0) + delta, key)

            deaths = GRAVE_DAMAGE_DEATHS if is_grave else DEATH_RULES.get(rule["id"], 0)
            death_cost = 0.0
            dead_names: List[str] = []
            if deaths:
                group.variables["deaths"] = _clamp(group.variables.get("deaths", 0.0) + deaths, "deaths")
                death_cost = round(deaths * DEATH_COST, 2)
                group.variables["death_cost"] = _clamp(
                    group.variables.get("death_cost", 0.0) + death_cost, "death_cost"
                )
                group.variables["reputation"] = _clamp(
                    group.variables.get("reputation", 50.0) - DEATH_REPUTATION_HIT, "reputation"
                )
                group.flags["investigation_rounds"] = (
                    group.flags.get("investigation_rounds", 0) + INVESTIGATION_ROUNDS
                )
                if group.variables["deaths"] >= CREW:
                    group.flags["license_lost"] = True
                dead_names = []
                for member in group.crew:
                    if len(dead_names) >= deaths:
                        break
                    if member.get("alive", True):
                        member["alive"] = False
                        dead_names.append(member["name"])
                group.flags["last_deaths"] = dead_names
                self._record_flow(group, round_state, death_cost=death_cost)

            repair_cost = 0.0
            production_loss = 0.0
            if rule["id"] == "lost_on_return":
                group.pending_shipments = []
                group.variables["production"] = _clamp(
                    group.variables.get("production", 0.0) * 0.5, "production"
                )
            if rule["id"] == "rocket_exploded":
                group.pending_shipments = []
                if is_grave:
                    production_loss = round(
                        group.variables.get("production", 0.0) * GRAVE_DAMAGE_PRODUCTION_LOSS, 2
                    )
                    group.variables["production"] = _clamp(
                        group.variables.get("production", 0.0) - production_loss, "production"
                    )
                    group.variables["reputation"] = _clamp(
                        group.variables.get("reputation", 50.0) - GRAVE_DAMAGE_REPUTATION_HIT,
                        "reputation",
                    )
                    repair_cost = GRAVE_DAMAGE_REPAIR_COST
                    self._resolve_spend(group, repair_cost, round_state)
                    if deaths == 0:
                        group.flags["investigation_rounds"] = (
                            group.flags.get("investigation_rounds", 0)
                            + GRAVE_DAMAGE_AUTO_PILOT_ROUNDS
                        )
                    group.flags["grave_damage"] = True
                else:
                    group.finished = True

            message = rule["message"]
            severity = rule["severity"]
            if is_grave:
                message = (
                    "El cohete sufre daño grave: pierde parte de la producción y reputación; "
                    "toca reparar y la misión continúa."
                )
                severity = "high"
            events.append(
                {
                    "stage": stage_id,
                    "group_id": group.group_id,
                    "type": rule["id"],
                    "severity": severity,
                    "message": message,
                    "deaths": deaths,
                    "death_cost": death_cost,
                    "dead_names": dead_names,
                    "repair_cost": repair_cost,
                    "production_loss": production_loss,
                    "recoverable": is_grave,
                    "round_index": round_state.round_index,
                    "probability": round(probability, 3),
                    "roll": round(roll, 3),
                    "seed": state.seed,
                    "at": _now().isoformat(),
                }
            )
        return events

    def advance_stage(self, state: CompetitionState, *, force: bool = True) -> Optional[RoundState]:
        """El docente pulsa 'Avanzar': resuelve la ronda, cobra intereses y abre la siguiente."""
        if state.stage_index >= len(self.stages) or state.status == "finished":
            return None
        previous = self._current_round(state)
        result = self.resolve_round(state, force=force)
        if not result.resolved:
            return None

        stage = self.stages[state.stage_index]
        events: List[Dict[str, Any]] = []
        if self._stage_complete(state, stage):
            for group in state.groups.values():
                self._accrue_interest(group, previous)
            for group in state.groups.values():
                events.extend(self._apply_consequences(state, group, stage["id"], previous))
            state.stage_index += 1
            state.stage_round = 0
            if state.stage_index < len(self.stages):
                for group in state.groups.values():
                    group.variables["progress"] = 0.0
        else:
            state.stage_round += 1

        for group in state.groups.values():
            self._compute_npv(group)

        nxt = self.open_round(state)
        if nxt is not None and nxt.stage_id == "vuelta" and stage["id"] == "minado":
            self.resolve_auction(state, nxt)
            for group in state.groups.values():
                self._schedule_shipments(state, group)
            human = [g for g in state.groups.values() if not g.is_ai and g.members]
            if human:
                last = min(human, key=lambda g: self._score(state, g)["score"])
                last.flags["comeback"] = True

        if events:
            state.events.extend(events)
            result.events.extend(events)
        return nxt

    # --- Evidencia ---

    def _record_evidence(
        self,
        state: CompetitionState,
        round_state: RoundState,
        winners: Dict[str, Dict[str, str]],
    ) -> List[str]:
        event_ids: List[str] = []
        for group_id, group in state.groups.items():
            group_winners = winners.get(group_id, {})
            if not group_winners:
                continue
            active_ids = [lid for lid in self._active_line_ids(round_state.stage_id) if lid in group_winners]
            best_line = max(
                active_ids or list(group_winners),
                key=lambda lid: self._option(
                    round_state.stage_id, lid, group_winners[lid], prebuy=bool(group.flags.get("prebuy_insumos"))
                )["capability"],
            )
            skill_id = self._line(best_line)["skill_id"]
            for member_id in group.members:
                entry = EvidenceEntry(
                    event_type="group_decision_made",
                    learner_id=member_id,
                    lo_id=state.lo_id,
                    skill_id=skill_id,
                    source="competition",
                    session_id=state.competition_id,
                    timestamp=_now(),
                    evidence_type="aplicacion_guiada",
                    help_level=0,
                    result="correct",
                    context={
                        "group_id": group_id,
                        "round_id": round_state.round_id,
                        "stage_id": round_state.stage_id,
                        "stage_round": round_state.stage_round,
                        "winners": group_winners,
                    },
                    explanation=(
                        f"Ronda {round_state.stage_round + 1} de {round_state.stage_id}: "
                        f"paquete de {len(group_winners)} líneas."
                    ),
                )
                self.ledger.append(entry)
                event_ids.append(entry.event_id)
        return event_ids

    def _record_individual_evidence(
        self,
        state: CompetitionState,
        learner_id: str,
        event_type: str,
        skill_id: str,
        context: Dict[str, Any],
        explanation: str,
    ) -> None:
        entry = EvidenceEntry(
            event_type=event_type,
            learner_id=learner_id,
            lo_id=state.lo_id,
            skill_id=skill_id,
            source="competition",
            session_id=state.competition_id,
            timestamp=_now(),
            evidence_type="calibracion",
            result="correct",
            context=context,
            explanation=explanation,
        )
        self.ledger.append(entry)

    # --- Predicción y calibración ---

    def predict(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        stage_id: str,
        arrival_round: int,
        tons: float,
        npv: float,
    ) -> Dict[str, Any]:
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        if stage_id not in [stage["id"] for stage in self.stages]:
            raise ValueError(f"Etapa inválida: {stage_id}")
        prediction = {
            "arrival_round": int(arrival_round),
            "tons": round(float(tons), 2),
            "npv": round(float(npv), 2),
            "at": _now().isoformat(),
        }
        group.predictions.setdefault(stage_id, {})[learner_id] = prediction
        self._record_individual_evidence(
            state,
            learner_id,
            "role_prediction_made",
            "skill_strategic_justification",
            {"group_id": group_id, "stage_id": stage_id, **prediction},
            f"Predicción de {learner_id} para {stage_id}: NPV {prediction['npv']}.",
        )
        return prediction

    def _projection_unlocked(self, group: GroupState, stage_id: str) -> bool:
        preds = group.predictions.get(stage_id, {})
        humans = [m for m in group.members if not group.is_ai]
        return bool(humans) and all(m in preds for m in humans)

    def get_debrief(self, state: CompetitionState, group_id: str) -> Dict[str, Any]:
        group = state.groups.get(group_id)
        if group is None:
            raise ValueError("Grupo no encontrado")
        v = group.variables
        actual = {
            "arrival_round": group.first_arrival_round,
            "tons": v.get("sold", 0.0),
            "npv": self._compute_npv(group),
            "revenue": v.get("revenue", 0.0),
            "deaths": v.get("deaths", 0.0),
            "death_cost": v.get("death_cost", 0.0),
            "debt": v.get("debt", 0.0),
        }
        comparisons: List[Dict[str, Any]] = []
        for stage_id, by_learner in group.predictions.items():
            for learner_id, pred in by_learner.items():
                comparisons.append(
                    {
                        "learner_id": learner_id,
                        "stage_id": stage_id,
                        "predicted": pred,
                        "actual": actual,
                        "error": {
                            "arrival_round": (
                                (pred["arrival_round"] - actual["arrival_round"])
                                if actual["arrival_round"] is not None
                                else None
                            ),
                            "tons": round(pred["tons"] - actual["tons"], 2),
                            "npv": round(pred["npv"] - actual["npv"], 2),
                        },
                    }
                )
        comparisons.sort(key=lambda c: abs(c["error"]["npv"]) if c["error"]["npv"] is not None else 0)
        timeline: List[Dict[str, Any]] = []
        for r in state.rounds:
            lines = r.lines.get(group_id, {})
            timeline.append(
                {
                    "round_index": r.round_index,
                    "stage_id": r.stage_id,
                    "winners": {lid: line.winner for lid, line in lines.items()},
                }
            )
        for event in state.events:
            if event.get("group_id") == group_id:
                timeline.append({"event": event})

        causal: List[Dict[str, Any]] = []
        if self.features.get("causal_debrief"):
            for r in state.rounds:
                snap = r.debrief.get(group_id)
                if not snap:
                    continue
                cfg = self._round_config(r.stage_id, r.stage_round)
                risks = [
                    {
                        "type": e.get("type"),
                        "probability": e.get("probability"),
                        "roll": e.get("roll"),
                        "message": e.get("message"),
                    }
                    for e in state.events
                    if e.get("group_id") == group_id
                    and e.get("round_index") == r.round_index
                    and "probability" in e
                ]
                entry = {
                    "round_index": r.round_index,
                    "stage_id": r.stage_id,
                    "stage_round": r.stage_round,
                    "learning_goal": cfg["learning_goal"],
                    "event": cfg["event"],
                    "debrief_question": cfg["debrief_question"],
                    "decisions": snap["winners"],
                    "capabilities": snap["capabilities"],
                    "risks": risks,
                    "signals": self._assess_signals(state, group, r),
                    "result": {"spend": snap["spend"], **snap["variables_after"]},
                }
                if self.features.get("llm_narrative"):
                    entry["narrative"] = self._round_narrative(state, group, r)
                causal.append(entry)

        return {
            "group_id": group_id,
            "actual": actual,
            "comparisons": comparisons,
            "timeline": timeline,
            "events": [e for e in state.events if e.get("group_id") == group_id],
            "causal": causal,
        }

    def _round_narrative(
        self, state: CompetitionState, group: GroupState, round_state: RoundState
    ) -> Dict[str, str]:
        """Narrativa de una ronda resuelta usando solo datos reales del motor."""
        snap = round_state.debrief.get(group.group_id, {})
        cfg = self._round_config(round_state.stage_id, round_state.stage_round)
        events = [
            e
            for e in state.events
            if e.get("group_id") == group.group_id
            and e.get("round_index") == round_state.round_index
        ]
        decisions = {
            lid: {"winner": winner}
            for lid, winner in snap.get("winners", {}).items()
        }
        # Añadimos la capacidad real de cada alternativa para la atribución.
        for lid, info in decisions.items():
            try:
                opt = self._option(
                    round_state.stage_id,
                    lid,
                    info["winner"],
                    prebuy=bool(group.flags.get("prebuy_insumos")),
                    prebuy_discount=self._prebuy_discount(group),
                )
                info["capability"] = opt.get("capability", 0.0)
            except ValueError:
                info["capability"] = 0.0
        return build_round_narrative(
            {
                "stage_id": round_state.stage_id,
                "stage_round": round_state.stage_round,
                "learning_goal": cfg["learning_goal"],
                "event": cfg["event"],
                "debrief_question": cfg["debrief_question"],
                "spend": snap.get("spend", 0.0),
                "decisions": decisions,
                "capabilities": snap.get("capabilities", {}),
                "variables": snap.get("variables_after", {}),
                "events": events,
            }
        )

    def get_badges(self, state: CompetitionState) -> List[Dict[str, Any]]:
        """Insignias de aprendizaje (no solo plata)."""
        calibration: Dict[str, List[float]] = {}
        dissent: Dict[str, int] = {}
        brave: Dict[str, List[float]] = {}
        for group in state.groups.values():
            actual_npv = self._compute_npv(group)
            for by_learner in group.predictions.values():
                for learner, pred in by_learner.items():
                    calibration.setdefault(learner, []).append(abs(pred["npv"] - actual_npv))
            for r in state.rounds:
                for line in r.lines.get(group.group_id, {}).values():
                    for learner in line.dissent:
                        dissent[learner] = dissent.get(learner, 0) + 1
                    if line.winner:
                        for learner, opt in line.votes.items():
                            if opt != line.winner:
                                brave.setdefault(learner, []).append(line.confidence.get(learner, 0.5))
        best_cal = (
            min(calibration, key=lambda l: sum(calibration[l]) / len(calibration[l]))
            if calibration
            else None
        )
        best_dissent = max(dissent, key=dissent.get) if dissent else None
        best_brave = (
            max(brave, key=lambda l: sum(brave[l]) / len(brave[l])) if brave else None
        )
        return [
            {"id": "mejor_calibrado", "label": "Mejor calibrado", "learner_id": best_cal},
            {"id": "mejor_disidencia", "label": "Mejor disidencia", "learner_id": best_dissent},
            {"id": "decision_valiente", "label": "Decisión más valiente", "learner_id": best_brave},
        ]

    # --- Fase e · reflexión final e insignias enlazadas ---

    def _badges_by_learner(self, state: CompetitionState) -> Dict[str, List[Dict[str, str]]]:
        out: Dict[str, List[Dict[str, str]]] = {}
        for badge in self.get_badges(state):
            learner = badge.get("learner_id")
            if not learner:
                continue
            out.setdefault(learner, []).append(
                {"id": badge["id"], "label": badge["label"]}
            )
        return out

    def submit_final_reflection(
        self,
        state: CompetitionState,
        group_id: str,
        learner_id: str,
        decisions: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Guarda las tres decisiones que el estudiante cambiaría y por qué."""
        if not self.features.get("final_reflection"):
            raise ValueError("La reflexión final está desactivada")
        group = state.groups.get(group_id)
        if group is None or learner_id not in group.members:
            raise ValueError("El estudiante no pertenece al grupo")
        current_stage = self.stages[state.stage_index]["id"] if state.stage_index < len(self.stages) else None
        if state.status != "finished" and current_stage != "vuelta":
            raise ValueError("La reflexión final se registra al cerrar la Vuelta")
        cleaned: List[Dict[str, str]] = []
        for item in decisions:
            text = str(item.get("decision") or item.get("change") or "").strip()
            why = str(item.get("why") or item.get("reason") or "").strip()
            if not text or not why:
                raise ValueError("Cada decisión necesita qué cambiar y por qué")
            cleaned.append({"decision": text[:300], "why": why[:500]})
        if len(cleaned) != 3:
            raise ValueError("Se esperan exactamente tres decisiones")
        reflection = {
            "learner_id": learner_id,
            "group_id": group_id,
            "decisions": cleaned,
            "at": _now().isoformat(),
        }
        state.reflections = [
            r for r in state.reflections if r.get("learner_id") != learner_id
        ]
        state.reflections.append(reflection)
        self._record_individual_evidence(
            state,
            learner_id,
            "final_reflection_submitted",
            "skill_strategic_justification",
            {"group_id": group_id, "decisions": cleaned},
            f"Reflexión final de {learner_id}: tres decisiones que cambiaría.",
        )
        return reflection

    def get_reflections(self, state: CompetitionState) -> List[Dict[str, Any]]:
        """Reflexiones finales con las insignias de cada estudiante enlazadas."""
        badges = self._badges_by_learner(state)
        out: List[Dict[str, Any]] = []
        for reflection in state.reflections:
            learner = reflection.get("learner_id")
            out.append({**reflection, "badges": badges.get(learner, [])})
        out.sort(key=lambda r: r.get("learner_id", ""))
        return out

    # --- Proyección ---

    def get_projection(self, state: CompetitionState, group_id: str) -> Dict[str, Any]:
        group = state.groups.get(group_id)
        if group is None:
            raise ValueError("Grupo no encontrado")
        v = group.variables
        stage_idx = min(state.stage_index, len(self.stages) - 1)
        stage_id = self.stages[stage_idx]["id"]
        discount = self._prebuy_discount(group)

        def stage_cost(stage_id: str, n_rounds: int) -> tuple[float, float]:
            low = high = 0.0
            for _ in range(n_rounds):
                for line_id in self._active_line_ids(stage_id):
                    opts = self._stage_options(stage_id, line_id, prebuy_discount=discount)
                    low += min(o["cost"] for o in opts)
                    high += max(o["cost"] for o in opts)
            return low, high

        rounds_left = state.stage_rounds.get(stage_id, self.stages[stage_idx]["rounds"]) - state.stage_round
        cost_low, cost_high = stage_cost(stage_id, rounds_left)
        rounds_to_end = rounds_left
        for j in range(stage_idx + 1, len(self.stages)):
            sid = self.stages[j]["id"]
            n = state.stage_rounds.get(sid, self.stages[j]["rounds"])
            low, high = stage_cost(sid, n)
            cost_low += low
            cost_high += high
            rounds_to_end += n

        production = v.get("production", 0.0)
        if stage_id in ("travesia", "minado"):
            if stage_id == "minado":
                minado_rounds = rounds_left
            else:
                minado_rounds = state.stage_rounds.get("minado", self._stage("minado")["rounds"])
            extraction = extraction_per_round(
                v.get("talento", 0.0), v.get("insumos", 0.0), v.get("estructura", 0.0)
            )
            production += extraction * minado_rounds

        capacity = self._capacity(group)
        rockets = int(math.ceil(production / capacity)) if production > 0 and capacity > 0 else 0
        arrival_round = (
            state.current_round
            + rounds_to_end
            + RETURN_LAG
            + int(round(float(v.get("return_slippage", 0.0))))
        )

        revenue_low = revenue_high = 0.0
        tons = production
        for i in range(rockets):
            arr = arrival_round + i
            t = min(capacity, tons)
            price = self._market_price(arr, state.shared.get("tons_sold", 0.0) + (production - tons))
            revenue_low += t * price
            revenue_high += t * price
            tons -= t

        debt = v.get("debt", 0.0)
        return {
            "stage_id": stage_id,
            "round": state.current_round,
            "cost_forecast": {"min": round(cost_low, 1), "max": round(cost_high, 1)},
            "production_forecast": round(production, 1),
            "capacity": round(capacity, 1),
            "rockets": rockets,
            "arrival_round": arrival_round,
            "price_forecast": round(
                self._market_price(arrival_round, state.shared.get("tons_sold", 0.0)), 3
            ),
            "revenue_forecast": {"min": round(revenue_low, 1), "max": round(revenue_high, 1)},
            "npv_forecast": {
                "min": round(revenue_low - cost_high - debt, 1),
                "max": round(revenue_high - cost_low - debt, 1),
            },
            "debt": debt,
        }

    def _calibration(self, state: CompetitionState, group: GroupState) -> float:
        debrief = self.get_debrief(state, group.group_id)
        errors = [
            abs(c["error"]["npv"])
            for c in debrief["comparisons"]
            if c["error"]["npv"] is not None
        ]
        if not errors:
            return 50.0
        return calibration_score(sum(errors) / len(errors))

    def _score(self, state: CompetitionState, group: GroupState) -> Dict[str, Any]:
        v = group.variables
        npv = self._compute_npv(group)
        npv_norm = max(0.0, min(100.0, 50.0 + npv / 4.0))
        seguridad = max(0.0, 100.0 - (v.get("deaths", 0.0) / CREW) * 100.0)
        reputacion = max(0.0, min(100.0, v.get("reputation", 50.0)))
        calibracion = self._calibration(state, group)
        weights = self.score_weights
        score = (
            weights["npv"] * npv_norm
            + weights["seguridad"] * seguridad
            + weights["reputacion"] * reputacion
            + weights["calibracion"] * calibracion
        )
        return {
            "npv": npv,
            "seguridad": round(seguridad, 1),
            "reputacion": round(reputacion, 1),
            "calibracion": calibracion,
            "weights": dict(weights),
            "score": round(score, 1),
        }

    # --- Ranking ---

    def get_ranking(self, state: CompetitionState) -> Dict[str, Any]:
        rows: List[Dict[str, Any]] = []
        for group_id, group in state.groups.items():
            v = group.variables
            score = self._score(state, group)
            rows.append(
                {
                    "group_id": group_id,
                    "name": group.name,
                    "npv": score["npv"],
                    "score": score["score"],
                    "seguridad": score["seguridad"],
                    "reputacion": score["reputacion"],
                    "calibracion": score["calibracion"],
                    "weights": score.get("weights", dict(self.score_weights)),
                    "revenue": v.get("revenue", 0.0),
                    "budget": v.get("budget", 0.0),
                    "debt": v.get("debt", 0.0),
                    "deaths": v.get("deaths", 0.0),
                    "sold": v.get("sold", 0.0),
                    "material_returned": v.get("material_returned", 0.0),
                    "finished": group.finished,
                    "progress": v.get("progress", 0.0),
                }
            )
        rows.sort(key=lambda r: r["score"], reverse=True)
        for i, row in enumerate(rows, start=1):
            row["rank"] = i
        return {
            "ranking": rows,
            "market_price": self._market_price(state.current_round, state.shared.get("tons_sold", 0.0)),
            "tons_sold": state.shared.get("tons_sold", 0.0),
        }

    # --- Vista ---

    def _private_info(self, state: CompetitionState, group: GroupState, role: Optional[str]) -> Dict[str, Any]:
        v = group.variables
        if role == "finanzas":
            return {
                "budget": v.get("budget", 0.0),
                "debt": v.get("debt", 0.0),
                "cost_forecast": self.get_projection(state, group.group_id).get("cost_forecast"),
            }
        if role == "ingenieria":
            return {
                "rocket_risk": v.get("rocket_risk", 0.0),
                "capacity": self._capacity(group),
                "propulsion": v.get("propulsion", 0.0),
                "estructura": v.get("estructura", 0.0),
                "navegacion": v.get("navegacion", 0.0),
            }
        if role == "operaciones":
            return {
                "production": v.get("production", 0.0),
                "fuel_stock": v.get("fuel_stock", 0.0),
                "transport_capacity": v.get("transport_capacity", 0.0),
                "extraction_next": extraction_per_round(
                    v.get("talento", 0.0), v.get("insumos", 0.0), v.get("estructura", 0.0)
                ),
            }
        if role == "seguridad":
            return {
                "deaths": v.get("deaths", 0.0),
                "death_probability": v.get("rocket_risk", 0.0),
                "crew": CREW,
                "license": not group.flags.get("license_lost"),
                "reputation": v.get("reputation", 50.0),
                "investigation_rounds": group.flags.get("investigation_rounds", 0),
            }
        if role == "comunicaciones":
            return {
                "market_price": self._market_price(state.current_round, state.shared.get("tons_sold", 0.0)),
                "tons_sold": state.shared.get("tons_sold", 0.0),
                "rival_hints": "Aún no disponible (8.5).",
            }
        return {}

    def get_round(self, state: CompetitionState, learner_id: Optional[str] = None) -> Dict[str, Any]:
        round_state = self._current_round(state)
        stage = self._stage(round_state.stage_id)

        group = self._group_for(state, learner_id) if learner_id else None
        role = group.roles.get(learner_id) if group else None
        prebuy = bool(group.flags.get("prebuy_insumos")) if group else False
        prebuy_discount = self._prebuy_discount(group) if group else 0.0

        lines: List[Dict[str, Any]] = []
        base_uncertainty = (
            uncertainty_factor(group.variables.get("data", 0.0)) if group else 0.30
        )
        # Fase b · Data C puede ensanchar los rangos mostrados.
        uncertainty = min(
            1.0,
            base_uncertainty + float(group.variables.get("projection_noise", 0.0)) if group else base_uncertainty,
        )
        visible_ids = self._visible_line_ids(round_state.stage_id)
        for line_id in visible_ids:
            line = self._line(line_id)
            options = self._stage_options(
                round_state.stage_id, line_id, prebuy=prebuy, prebuy_discount=prebuy_discount
            )
            for opt in options:
                opt["capability_low"] = round(opt["capability"] * (1 - uncertainty), 1)
                opt["capability_high"] = round(opt["capability"] * (1 + uncertainty), 1)
            group_lines = round_state.lines.get(group.group_id, {}) if group else {}
            line_state = group_lines.get(line_id) or LineState(line_id=line_id)
            lines.append(
                {
                    "line_id": line_id,
                    "label": line["label"],
                    "category": line["category"],
                    "skill_id": line["skill_id"],
                    "question": line["question"],
                    "options": options,
                    "proposals": line_state.proposals,
                    "votes": line_state.votes,
                    "confidence": line_state.confidence,
                    "justifications": line_state.justifications,
                    "dissent": line_state.dissent,
                    "winner": line_state.winner,
                    "majority": line_state.majority,
                    "is_carry_over": line_state.is_carry_over,
                }
            )

        human = [g for g in state.groups.values() if not g.is_ai and g.members]
        avg_progress = (
            sum(g.variables.get("progress", 0.0) for g in human) / len(human) if human else 0.0
        )
        cfg = self._round_config(round_state.stage_id, round_state.stage_round)
        payload: Dict[str, Any] = {
            "round_id": round_state.round_id,
            "stage_id": round_state.stage_id,
            "stage_title": stage["title"],
            "stage_unit": stage["unit"],
            "stage_round": round_state.stage_round,
            "stage_rounds_total": state.stage_rounds.get(round_state.stage_id, stage["rounds"]),
            "round_index": round_state.round_index,
            "status": round_state.status,
            "deadline": round_state.deadline.isoformat() if round_state.deadline else None,
            "progress_target": stage["progress_target"],
            "stage_progress": round(avg_progress, 1),
            "learning_goal": cfg["learning_goal"] if self.features.get("round_learning_goals") else "",
            "event": cfg["event"] if self.features.get("round_learning_goals") else "",
            "debrief_question": (
                cfg["debrief_question"] if self.features.get("round_learning_goals") else ""
            ),
            "round_config": cfg if self.features.get("round_learning_goals") else None,
            "lines": lines,
            "shared": {
                "tons_sold": state.shared.get("tons_sold", 0.0),
                "market_price": self._market_price(
                    state.current_round, state.shared.get("tons_sold", 0.0)
                ),
            },
            "prebuy_insumos": prebuy,
        }
        if group is not None:
            v = group.variables
            payload["group"] = {
                "group_id": group.group_id,
                "name": group.name,
                "members": group.members,
                "roles": group.roles,
                "progress": v.get("progress", 0.0),
                "flags": group.flags,
                "npv": self._compute_npv(group),
                "score": self._score(state, group)["score"],
                "reputation": v.get("reputation", 50.0),
                "revenue": v.get("revenue", 0.0),
                "sold": v.get("sold", 0.0),
                "deaths": v.get("deaths", 0.0),
                "health": self._health_states(group),
                "supply_bids": dict(group.supply_bids),
                "supply_lot": group.supply_lot,
            }
            payload["role"] = role
            payload["role_label"] = next((r["label"] for r in ROLES if r["id"] == role), None)
            payload["private"] = self._private_info(state, group, role)
            payload["predictions"] = group.predictions
            payload["projection_unlocked"] = self._projection_unlocked(group, round_state.stage_id)
            payload["projection"] = (
                self.get_projection(state, group.group_id) if payload["projection_unlocked"] else None
            )
            payload["uncertainty"] = round(uncertainty, 3)
            signals = self._weak_signals(group, round_state.stage_id)
            signals.extend(
                self._false_signals_for(state, round_state.stage_id, round_state.stage_round)
            )
            payload["signals"] = signals
            payload["hot_lines"] = hot_lines(round_state.round_index, visible_ids)
            payload["rivals"] = self._rival_hints(state, group)
            payload["news"] = self._news(state, round_state)
            payload["crew"] = group.crew
            payload["withhold"] = group.withhold
            payload["window"] = group.window
            payload["bids"] = group.bids
            payload["windows"] = self.return_windows
            payload["agreements"] = [
                a
                for a in state.agreements
                if a["from"] == group.group_id or a["to"] == group.group_id
            ]
        payload["supply_market"] = {
            "active": bool(
                self.features.get("early_interaction")
                and round_state.stage_id == SUPPLY_MARKET_STAGE
                and round_state.stage_round == SUPPLY_MARKET_ROUND
            ),
            "lots": self._supply_lots(),
        }
        return payload

    def _rival_hints(self, state: CompetitionState, viewer: GroupState) -> List[Dict[str, Any]]:
        """Información parcial del rival: pistas, retención y estimaciones."""
        current = state.rounds[-1] if state.rounds else None
        stage_id = current.stage_id if current else ""
        stage_round = current.stage_round if current else -1
        show_estimates = (
            self.features.get("early_interaction")
            and stage_id == PRODUCTION_ESTIMATE_STAGE
            and stage_round == PRODUCTION_ESTIMATE_ROUND
        )
        noise = float(self.case.get("production_estimate_noise", PRODUCTION_ESTIMATE_NOISE))
        decimals = int(self.case.get("production_estimate_decimals", PRODUCTION_ESTIMATE_DECIMALS))
        rng = random.Random(f"{state.seed}:estimate:{viewer.group_id}")
        hints: List[Dict[str, Any]] = []
        for group in sorted(state.groups.values(), key=lambda g: g.group_id):
            if group.group_id == viewer.group_id:
                continue
            v = group.variables
            clue = None
            if v.get("debt", 0.0) > 20:
                clue = "endeudado"
            elif v.get("deaths", 0.0) > 0:
                clue = "con bajas"
            elif v.get("production", 0.0) > 40:
                clue = "con alta producción"
            elif group.flags.get("license_lost"):
                clue = "sin licencia"
            hint: Dict[str, Any] = {
                "group_id": group.group_id,
                "name": group.name,
                "clue": clue or "sin pistas claras",
                "sold": round(v.get("sold", 0.0), 1),
                # Fase d · V2: la retención es visible para todos.
                "withhold": bool(group.withhold) if stage_id == "vuelta" else False,
            }
            if show_estimates:
                exact = bool(viewer.flags.get(f"intel_{group.group_id}"))
                factor = 1.0 if exact else 1.0 + rng.uniform(-noise, noise)
                hint["production_estimate"] = round(
                    float(v.get("production", 0.0)) * factor, decimals
                )
                hint["production_estimate_exact"] = exact
            hints.append(hint)
        return hints

    def _news(self, state: CompetitionState, round_state: RoundState) -> List[str]:
        stage = self._stage(round_state.stage_id)
        templates = NEWS_TEMPLATES.get(round_state.stage_id, [])
        news: List[str] = []
        for i, template in enumerate(templates):
            signal = ""
            for rule in self.consequence_rules:
                if rule["stage"] != round_state.stage_id:
                    continue
                probs = [
                    float(rule["probability"](g.variables, g.variables))
                    for g in state.groups.values()
                ]
                if probs and max(probs) >= 0.3:
                    signal = rule.get("signal", "")
                    break
            news.append(
                template.format(
                    signal=signal or "actividad rutinaria",
                    tons=round(sum(g.variables.get("production", 0.0) for g in state.groups.values()), 1),
                )
            )
        return news

    def _health_states(self, group: GroupState) -> Dict[str, Dict[str, Any]]:
        """Semáforo por capacidad: verde (>=55), amarillo (40-54), rojo (<40)."""
        v = group.variables
        states: Dict[str, Dict[str, Any]] = {}
        for line_id in self._line_map:
            value = float(v.get(line_id, 0.0))
            states[line_id] = {
                "value": round(value, 1),
                "status": health_status(value),
            }
        return states

    def _false_signals_for(
        self, state: CompetitionState, stage_id: str, stage_round: int
    ) -> List[Dict[str, Any]]:
        """Falso positivo determinista por semilla (sin causa real).

        Solo se configuran en T2; el debrief revela que era ruido.
        """
        if not self.features.get("false_signals"):
            return []
        out: List[Dict[str, Any]] = []
        for entry in (self.false_signals or {}).get(stage_id, []):
            if int(entry.get("stage_round", 0)) != int(stage_round):
                continue
            rng = random.Random(f"{state.seed}:false_signal:{stage_id}:{stage_round}")
            if rng.random() >= float(entry.get("probability", 1.0)):
                continue
            texts = entry.get("signals") or ["Se reporta una señal débil."]
            out.append(
                {
                    "type": "false_signal",
                    "signal": rng.choice(texts),
                    "probability": None,
                    "assessment": None,
                }
            )
        return out

    def _assess_signals(
        self, state: CompetitionState, group: GroupState, round_state: RoundState
    ) -> List[Dict[str, Any]]:
        """Para el debrief: cada señal mostrada era ruido o tenía causa real."""
        out: List[Dict[str, Any]] = []
        for false_signal in self._false_signals_for(
            state, round_state.stage_id, round_state.stage_round
        ):
            out.append(
                {
                    "signal": false_signal["signal"],
                    "was_real": False,
                    "assessment": "ruido",
                }
            )
        for rule in self.consequence_rules:
            if rule["stage"] != round_state.stage_id:
                continue
            probability = float(rule["probability"](group.variables, group.variables))
            if probability > 0.05:
                out.append(
                    {
                        "type": rule["id"],
                        "signal": rule.get("signal", ""),
                        "probability": round(probability, 3),
                        "was_real": True,
                        "assessment": "señal",
                    }
                )
        return out

    def _weak_signals(self, group: GroupState, stage_id: str) -> List[Dict[str, Any]]:
        """Señales débiles antes de un evento; ¿suerte o decisión?

        Fase c: solo aparecen si la probabilidad es > 0, es decir, si alguna
        capacidad está en amarillo o rojo (nunca en verde).
        """
        signals: List[Dict[str, Any]] = []
        for rule in self.consequence_rules:
            if rule["stage"] != stage_id:
                continue
            probability = float(rule["probability"](group.variables, group.variables))
            if probability > 0.05:
                signals.append(
                    {
                        "type": rule["id"],
                        "probability": round(probability, 3),
                        "signal": rule.get("signal", ""),
                    }
                )
        signals.sort(key=lambda s: s["probability"], reverse=True)
        return signals

    def get_status(self, state: CompetitionState) -> Dict[str, Any]:
        data = state.to_dict()
        if state.rounds:
            last = state.rounds[-1]
            data["current_round_config"] = (
                self._round_config(last.stage_id, last.stage_round)
                if self.features.get("round_learning_goals")
                else None
            )
        return data
