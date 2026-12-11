"""Servicio de competición: puente entre la API y el CompetitionRuntime.

Persiste cohorte, grupos y competición en PostgreSQL; el estado vivo de las
rondas se reconstruye desde `competition.state_json` (sobrevive a reinicios).
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..competition.runtime import (
    CompetitionRuntime,
    CompetitionState,
    GroupState,
    LineState,
    RoundState,
)
from ..competition.case import (
    COMPETITION_CASE,
    COMPETITION_CASE_ID,
    ROLE_IDS,
    initial_shared_state,
)
from ..db import (
    Cohort,
    Competition,
    Ecosystem,
    Experience,
    GroupMember,
    Learner,
    LearnerGroup,
    Round,
    RoundDecision,
    Teacher,
    get_session,
)
from ..evidence_engine.ledger import Ledger
from ..evidence_engine.mastery import MasteryParams


class CompetitionService:
    def __init__(self, ledger: Ledger, params: Optional[MasteryParams] = None) -> None:
        self.ledger = ledger
        self.params = params or MasteryParams()
        self.runtime = CompetitionRuntime(COMPETITION_CASE, ledger, params=self.params)
        # Un runtime por caso/experiencia (case-aware).
        self.runtimes: Dict[str, CompetitionRuntime] = {
            COMPETITION_CASE["id"]: self.runtime
        }
        self._cases: Dict[str, Dict[str, Any]] = {COMPETITION_CASE["id"]: COMPETITION_CASE}

    def _runtime_for_case(self, case: Dict[str, Any]) -> CompetitionRuntime:
        case_id = case.get("id") or COMPETITION_CASE["id"]
        if case_id not in self.runtimes:
            self.runtimes[case_id] = CompetitionRuntime(case, self.ledger, params=self.params)
        self._cases[case_id] = case
        return self.runtimes[case_id]

    def _rt(self, state: CompetitionState) -> CompetitionRuntime:
        return self.runtimes.get(state.case_id, self.runtime)

    def _case_by_id(self, case_id: Optional[str]) -> Dict[str, Any]:
        if case_id and case_id in self._cases:
            return self._cases[case_id]
        if case_id:
            with get_session() as session:
                exp = session.get(Experience, case_id)
            if exp is not None and exp.case_data:
                case = dict(exp.case_data)
                case.setdefault("id", case_id)
                self._cases[case_id] = case
                return case
        return COMPETITION_CASE

    # --- Cohorte y grupos ---

    def create_cohort(self, teacher_id: str, name: str, lo_id: str) -> Dict[str, Any]:
        cohort_id = f"coh_{uuid.uuid4().hex[:12]}"
        with get_session() as session:
            if not session.get(Teacher, teacher_id):
                session.add(Teacher(id=teacher_id, display_name=teacher_id))
                session.flush()
            session.add(Cohort(id=cohort_id, name=name, lo_id=lo_id, teacher_id=teacher_id))
            session.commit()
        return {"cohort_id": cohort_id, "name": name, "lo_id": lo_id}

    def list_cohorts(self) -> List[Dict[str, Any]]:
        with get_session() as session:
            return [
                {"cohort_id": c.id, "name": c.name, "lo_id": c.lo_id, "teacher_id": c.teacher_id}
                for c in session.query(Cohort).all()
            ]

    def assign_groups(
        self,
        cohort_id: str,
        learners: List[str],
        *,
        num_groups: int = 3,
        seed: Optional[int] = None,
        ai_fill: bool = True,
    ) -> Dict[str, Any]:
        """Asigna estudiantes a grupos de forma aleatoria (con semilla opcional)."""
        rng = random.Random(seed)
        shuffled = list(learners)
        rng.shuffle(shuffled)

        groups: List[List[str]] = [[] for _ in range(num_groups)]
        for i, learner_id in enumerate(shuffled):
            groups[i % num_groups].append(learner_id)

        created = []
        with get_session() as session:
            for learner_id in learners:
                if not session.get(Learner, learner_id):
                    session.add(Learner(id=learner_id))
            session.flush()

            group_ids: List[str] = []
            for i, members in enumerate(groups, start=1):
                group_id = f"grp_{uuid.uuid4().hex[:12]}"
                session.add(
                    LearnerGroup(
                        id=group_id,
                        cohort_id=cohort_id,
                        name=f"Grupo {i}",
                        is_ai=False,
                    )
                )
                group_ids.append(group_id)
                created.append({"group_id": group_id, "name": f"Grupo {i}", "members": members, "is_ai": False})
            session.flush()

            for group_id, members in zip(group_ids, groups):
                for member in members:
                    session.add(
                        GroupMember(
                            id=str(uuid.uuid4()),
                            group_id=group_id,
                            learner_id=member,
                            role="member",
                        )
                    )

            if ai_fill:
                ai_id = f"grp_{uuid.uuid4().hex[:12]}"
                session.add(
                    LearnerGroup(
                        id=ai_id,
                        cohort_id=cohort_id,
                        name="Grupo IA",
                        is_ai=True,
                        ai_strategy="cautious",
                    )
                )
                created.append({"group_id": ai_id, "name": "Grupo IA", "members": [], "is_ai": True})
            session.commit()

        return {"cohort_id": cohort_id, "groups": created, "seed": seed}

    # --- Competencia ---

    def start_competition(
        self,
        cohort_id: str,
        teacher_id: str,
        *,
        group_ids: Optional[List[str]] = None,
        deadline_minutes: int = 1440,
        lo_id: str = "lo_asteroid_01",
        ecosystem_id: str = "eco_1",
        stage_rounds: Optional[Dict[str, int]] = None,
        experience_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        with get_session() as session:
            db_groups = session.query(LearnerGroup).filter(LearnerGroup.cohort_id == cohort_id).all()
        if group_ids:
            db_groups = [g for g in db_groups if g.id in group_ids]
        if not db_groups:
            raise ValueError("No hay grupos en el cohorte")

        group_specs = []
        for g in db_groups:
            with get_session() as session:
                members = [
                    m.learner_id
                    for m in session.query(GroupMember)
                    .filter(GroupMember.group_id == g.id)
                    .all()
                ]
            group_specs.append(
                {
                    "group_id": g.id,
                    "name": g.name,
                    "members": members,
                    "is_ai": g.is_ai,
                    "ai_strategy": g.ai_strategy or "cautious",
                }
            )

        competition_id = f"comp_{uuid.uuid4().hex[:12]}"

        with get_session() as session:
            eco = session.get(Ecosystem, ecosystem_id)
            if eco is None:
                eco = session.query(Ecosystem).filter(Ecosystem.lo_id == lo_id).first()
            if eco is None:
                eco = Ecosystem(
                    id=ecosystem_id,
                    lo_id=lo_id,
                    mentor_persona={"name": "Mentor", "tone": "socrático"},
                    quiz_items=[],
                    case_config={"case_id": COMPETITION_CASE_ID},
                )
                session.add(eco)
                session.flush()
            ecosystem_id = eco.id

        case = self._case_by_id(experience_id)
        runtime = self._runtime_for_case(case)
        state = runtime.create_competition(
            competition_id=competition_id,
            cohort_id=cohort_id,
            lo_id=lo_id,
            ecosystem_id=ecosystem_id,
            teacher_id=teacher_id,
            groups=group_specs,
            shared=initial_shared_state(),
            deadline_minutes=deadline_minutes,
            stage_rounds=stage_rounds,
        )
        runtime.start(state)

        with get_session() as session:
            session.add(
                Competition(
                    id=competition_id,
                    cohort_id=cohort_id,
                    lo_id=lo_id,
                    case_id=case.get("id") or COMPETITION_CASE_ID,
                    ecosystem_id=ecosystem_id,
                    teacher_id=teacher_id,
                    status="active",
                    deadline_minutes=deadline_minutes,
                    started_at=datetime.now(timezone.utc),
                )
            )
            session.commit()

        if state.rounds:
            self._save_round(state, state.rounds[0])
        self._save_state(state)

        return {"competition_id": competition_id, "state": self._rt(state).get_status(state)}

    def get_competition(self, competition_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return self._rt(state).get_status(state)

    def get_learner_competition(self, learner_id: str) -> Dict[str, Any]:
        """Devuelve la competición en la que participa el estudiante."""
        for runtime in self.runtimes.values():
            for state in runtime.states.values():
                for group in state.groups.values():
                    if learner_id in group.members:
                        return runtime.get_status(state)
        raise ValueError("El estudiante no está en ninguna competición")

    def get_round(self, competition_id: str, learner_id: Optional[str] = None) -> Dict[str, Any]:
        """Paquete de la ronda actual: 10 líneas con opciones, propuestas y votos.

        Si se indica `learner_id`, la vista incluye su rol y su información
        privada, además del panel común.
        """
        state = self._state(competition_id)
        return self._rt(state).get_round(state, learner_id)

    # --- Propuestas y votación ---

    def choose(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        line_id: str,
        option_key: str,
        confidence: float = 0.8,
        justification: str = "",
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        line = self._rt(state).choose(
            state, group_id, learner_id, line_id, option_key, confidence, justification
        )
        self._save_round_decisions(state, state.rounds[-1])
        self._save_state(state)
        return line.to_dict()

    def dissent(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        line_id: str,
        reason: str,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        result = self._rt(state).dissent(state, group_id, learner_id, line_id, reason)
        self._save_round_decisions(state, state.rounds[-1])
        self._save_state(state)
        return result

    # --- Predicción, proyección, ranking y debrief ---

    def predict(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        stage_id: str,
        arrival_round: int,
        tons: float,
        npv: float,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        prediction = self._rt(state).predict(
            state, group_id, learner_id, stage_id, arrival_round, tons, npv
        )
        self._save_state(state)
        return prediction

    def get_projection(self, competition_id: str, group_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return self._rt(state).get_projection(state, group_id)

    def get_ranking(self, competition_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return self._rt(state).get_ranking(state)

    def get_debrief(self, competition_id: str, group_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return self._rt(state).get_debrief(state, group_id)

    def get_badges(self, competition_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return {"badges": self._rt(state).get_badges(state)}

    def submit_reflection(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        decisions: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        reflection = self._rt(state).submit_final_reflection(
            state, group_id, learner_id, decisions
        )
        self._save_state(state)
        return reflection

    def get_reflections(self, competition_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        return {"reflections": self._rt(state).get_reflections(state)}

    def set_withhold(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        withhold: bool,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        result = self._rt(state).set_withhold(state, group_id, learner_id, withhold)
        self._save_state(state)
        return result

    def place_bid(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        window_id: str,
        amount: float,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        result = self._rt(state).place_bid(state, group_id, learner_id, window_id, amount)
        self._save_state(state)
        return result

    def place_supply_bid(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        lot_id: str,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        result = self._rt(state).place_supply_bid(state, group_id, learner_id, lot_id)
        self._save_state(state)
        return result

    def propose_agreement(
        self,
        competition_id: str,
        from_group_id: str,
        learner_id: str,
        target_group_id: str,
        kind: str,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        agreement = self._rt(state).propose_agreement(
            state, from_group_id, learner_id, target_group_id, kind
        )
        self._save_state(state)
        return agreement

    def respond_agreement(
        self,
        competition_id: str,
        group_id: str,
        learner_id: str,
        agreement_id: str,
        accept: bool,
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        agreement = self._rt(state).respond_agreement(
            state, group_id, learner_id, agreement_id, accept
        )
        self._save_state(state)
        return agreement

    def assign_roles(
        self,
        competition_id: str,
        group_id: str,
        mapping: Dict[str, str],
    ) -> Dict[str, Any]:
        state = self._state(competition_id)
        group = state.groups.get(group_id)
        if group is None:
            raise ValueError("Grupo no encontrado")
        for learner_id, role in mapping.items():
            if learner_id in group.members and role in ROLE_IDS:
                group.roles[learner_id] = role
        self._save_state(state)
        return {"group_id": group_id, "roles": dict(group.roles)}

    # --- Gate de etapa ---

    def advance_stage(self, competition_id: str, teacher_id: str) -> Dict[str, Any]:
        state = self._state(competition_id)
        previous = state.rounds[-1] if state.rounds else None
        nxt = self._rt(state).advance_stage(state, force=True)
        if previous is not None:
            self._save_round(state, previous)
            self._save_round_decisions(state, previous)
        if nxt is not None:
            self._save_round(state, nxt)
        self._save_state(state)
        return {
            "competition_id": competition_id,
            "status": state.status,
            "stage_index": state.stage_index,
            "stage_round": state.stage_round,
            "next_round": nxt.to_dict() if nxt else None,
        }

    # --- Interno ---

    def _state(self, competition_id: str) -> CompetitionState:
        with get_session() as session:
            comp = session.get(Competition, competition_id)
            case_id = comp.case_id if comp else None
        runtime = self._runtime_for_case(self._case_by_id(case_id))
        state = runtime.states.get(competition_id)
        if state is None:
            state = self._load_into(runtime, competition_id)
        return state

    def _load_into(self, runtime: CompetitionRuntime, competition_id: str) -> CompetitionState:
        with get_session() as session:
            comp = session.get(Competition, competition_id)
        if comp is None:
            raise ValueError("Competición no encontrada")
        if not comp.state_json:
            raise ValueError("La competición no tiene estado serializado")
        state = self._state_from_dict(comp.state_json)
        runtime.states[competition_id] = state
        return state

    # --- Serialización / reconstrucción del estado ---

    def _state_to_dict(self, state: CompetitionState) -> Dict[str, Any]:
        return state.to_dict()

    def _state_from_dict(self, data: Dict[str, Any]) -> CompetitionState:
        groups: Dict[str, GroupState] = {}
        for gid, g in data.get("groups", {}).items():
            groups[gid] = GroupState(
                group_id=g["group_id"],
                name=g["name"],
                members=list(g.get("members", [])),
                is_ai=g.get("is_ai", False),
                ai_strategy=g.get("ai_strategy", "cautious"),
                variables=dict(g.get("variables", {})),
                last_winners=dict(g.get("last_winners", {})),
                flags=dict(g.get("flags", {})),
                roles=dict(g.get("roles", {})),
                predictions={
                    stage: dict(by_learner)
                    for stage, by_learner in g.get("predictions", {}).items()
                },
                cash_flows=list(g.get("cash_flows", [])),
                pending_shipments=list(g.get("pending_shipments", [])),
                first_arrival_round=g.get("first_arrival_round"),
                finished=g.get("finished", False),
                crew=list(g.get("crew", [])),
                withhold=g.get("withhold", False),
                withhold_votes=dict(g.get("withhold_votes", {})),
                withheld=list(g.get("withheld", [])),
                bids={k: dict(v) for k, v in g.get("bids", {}).items()},
                window=dict(g["window"]) if g.get("window") else None,
                supply_bids=dict(g.get("supply_bids", {})),
                supply_lot=g.get("supply_lot"),
            )

        rounds: List[RoundState] = []
        for r in data.get("rounds", []):
            lines: Dict[str, Dict[str, LineState]] = {}
            for gid, group_lines in r.get("lines", {}).items():
                lines[gid] = {
                    lid: LineState(
                        line_id=ls["line_id"],
                        proposals=list(ls.get("proposals", [])),
                        votes=dict(ls.get("votes", {})),
                        confidence=dict(ls.get("confidence", {})),
                        justifications=dict(ls.get("justifications", {})),
                        dissent=dict(ls.get("dissent", {})),
                        winner=ls.get("winner"),
                        majority=ls.get("majority", False),
                        is_carry_over=ls.get("is_carry_over", False),
                        trust_penalty_applied=ls.get("trust_penalty_applied", False),
                    )
                    for lid, ls in group_lines.items()
                }
            rounds.append(
                RoundState(
                    round_id=r["round_id"],
                    stage_id=r["stage_id"],
                    stage_round=r.get("stage_round", 0),
                    round_index=r.get("round_index", 0),
                    status=r.get("status", "open"),
                    deadline=(
                        datetime.fromisoformat(r["deadline"]) if r.get("deadline") else None
                    ),
                    opened_at=(
                        datetime.fromisoformat(r["opened_at"])
                        if r.get("opened_at")
                        else datetime.now(timezone.utc)
                    ),
                    resolved_at=(
                        datetime.fromisoformat(r["resolved_at"]) if r.get("resolved_at") else None
                    ),
                    lines=lines,
                )
            )

        return CompetitionState(
            competition_id=data["competition_id"],
            cohort_id=data["cohort_id"],
            lo_id=data["lo_id"],
            case_id=data.get("case_id", COMPETITION_CASE_ID),
            ecosystem_id=data.get("ecosystem_id", ""),
            teacher_id=data.get("teacher_id", ""),
            groups=groups,
            shared=dict(data.get("shared", {})),
            stage_index=data.get("stage_index", 0),
            stage_round=data.get("stage_round", 0),
            current_round=data.get("current_round", 0),
            status=data.get("status", "pending"),
            deadline_minutes=data.get("deadline_minutes", 1440),
            stage_rounds=dict(data.get("stage_rounds", {})),
            rounds=rounds,
            events=list(data.get("events", [])),
            seed=int(data.get("seed", 0)),
            agreements=list(data.get("agreements", [])),
            reflections=list(data.get("reflections", [])),
        )

    def _save_state(self, state: CompetitionState) -> None:
        with get_session() as session:
            comp = session.get(Competition, state.competition_id)
            if comp is not None:
                comp.state_json = self._state_to_dict(state)
                comp.status = state.status
                comp.current_round = state.current_round
                session.commit()

    def load_competition(self, competition_id: str) -> CompetitionState:
        """Reconstruye el estado vivo desde PostgreSQL (sobrevive a reinicios)."""
        return self._state(competition_id)

    # --- Persistencia de rondas y decisiones ---

    def _save_round(self, state: CompetitionState, round_state: RoundState) -> None:
        with get_session() as session:
            existing = session.get(Round, round_state.round_id)
            if existing is None:
                session.add(
                    Round(
                        id=round_state.round_id,
                        competition_id=state.competition_id,
                        decision_id=f"{round_state.stage_id}:{round_state.stage_round}",
                        act=state.stage_index + 1,
                        round_index=round_state.round_index,
                        status=round_state.status,
                        deadline=round_state.deadline,
                        opened_at=round_state.opened_at,
                        resolved_at=round_state.resolved_at,
                    )
                )
            else:
                existing.status = round_state.status
                existing.resolved_at = round_state.resolved_at
            session.commit()

    def _save_round_decisions(self, state: CompetitionState, round_state: RoundState) -> None:
        """Guarda una fila por (ronda, grupo, línea) con su ganadora y votos."""
        with get_session() as session:
            for group_id, group_lines in round_state.lines.items():
                for line_id, line in group_lines.items():
                    decision_id = f"{round_state.round_id}_{group_id}_{line_id}"
                    existing = session.get(RoundDecision, decision_id)
                    if existing is None:
                        session.add(
                            RoundDecision(
                                id=decision_id,
                                round_id=round_state.round_id,
                                group_id=group_id,
                                line_id=line_id,
                                winner=line.winner,
                                proposals=line.proposals,
                                votes=line.votes,
                                majority=line.majority,
                                is_carry_over=line.is_carry_over,
                            )
                        )
                    else:
                        existing.winner = line.winner
                        existing.proposals = line.proposals
                        existing.votes = line.votes
                        existing.majority = line.majority
                        existing.is_carry_over = line.is_carry_over
            session.commit()
