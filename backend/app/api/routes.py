"""Rutas de la API. Contrato JSON versionado; validación en servidor."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import settings
from ..evidence_engine.ledger import Ledger
from ..evidence_engine.mastery import (
    MasteryParams,
    determine_state,
    skill_score,
)
from ..evidence_engine.calibration import calibration_gap
from ..quiz.runtime import QuizRuntime
from ..quiz.items import QUIZ_ITEMS
from ..llm.wrapper import (
    LLMWrapper,
    MockLLMClient,
    TUTOR_OUTPUT_SCHEMA,
    EVALUATOR_OUTPUT_SCHEMA,
)
from ..llm.clients import build_llm_client
from ..llm.guardrails import SYSTEM_PROMPT_TUTOR, SYSTEM_PROMPT_EVALUATOR, check_user_input
from ..tutor.runtime import TutorRuntime
from ..tutor.teachback import run_teachback
from ..panels.passport import PassportService, passport_to_dict
from ..panels.teacher import TeacherPanelService
from ..competition.service import CompetitionService
from ..simulation.cases import SIMULATION_CASE, TRANSFER_CASES
from ..simulation.runtime import SimulationRuntime
from ..simulation.transfer import TransferRuntime

router = APIRouter(prefix="/api")

# --- Contenedor de estado de la aplicación ---
# Si DATABASE_URL está definido, el ledger es PostgreSQL; si no, es en memoria.

if settings.database_url:
    from ..db import init_db
    from ..db_ledger import PostgresLedger

    init_db(settings.database_url)
    ledger = PostgresLedger()
else:
    ledger = Ledger()

quiz_runtime = QuizRuntime(QUIZ_ITEMS, ledger, lo_id="lo_asteroid_01")
mastery_params = MasteryParams()

# Para el MVP usamos un cliente simulado. En producción, se reemplaza por un
# cliente real (OpenAI u otro) cuando `settings.llm_api_key` esté configurado.
_DEFAULT_TUTOR_REPLY = (
    '{"reply_text": "Cuéntame más sobre tu decisión.", '
    '"scaffold_level": 1, "detected_misconception": null}'
)
_DEFAULT_EVALUATION = (
    '{"scores": {"criteria_1": 0, "criteria_2": 0, "criteria_3": 0, "criteria_4": 0, "criteria_5": 0}, '
    '"overall": "not_approved", "justification": "Sin evidencia.", '
    '"detected_misconception": null, "confidence": 0.5}'
)

# Cliente LLM según el proveedor configurado (longcat | openai | anthropic | mock).
try:
    _llm_client = build_llm_client(
        settings.llm_provider,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )
except ValueError:
    _llm_client = MockLLMClient(default=_DEFAULT_TUTOR_REPLY)

tutor_llm = LLMWrapper(_llm_client, TUTOR_OUTPUT_SCHEMA)
evaluator_llm = LLMWrapper(_llm_client, EVALUATOR_OUTPUT_SCHEMA)
tutor_runtime = TutorRuntime(tutor_llm, ledger, params=mastery_params)
passport_service = PassportService(ledger, params=mastery_params)
teacher_panel = TeacherPanelService(ledger, params=mastery_params)
simulation_runtime = SimulationRuntime(SIMULATION_CASE, ledger, params=mastery_params)
transfer_runtime = TransferRuntime(TRANSFER_CASES, ledger, params=mastery_params)
competition_service = CompetitionService(ledger, params=mastery_params)


# --- Modelos de request/response ---

class QuizAnswerRequest(BaseModel):
    learner_id: str
    session_id: str
    item_id: str
    answer_key: str = Field(..., pattern="^[A-D]$")
    confidence_declared: float = Field(..., ge=0.0, le=1.0)
    help_level: int = Field(0, ge=0)


class TutorMessageRequest(BaseModel):
    learner_id: str
    message: str = Field(..., min_length=1, max_length=2000)


class TutorSessionRequest(BaseModel):
    learner_id: str
    lo_id: str
    skill_id: Optional[str] = None


class TeachBackRequest(BaseModel):
    learner_id: str
    explanation: str = Field(..., min_length=1, max_length=4000)


class DiagnosticRequest(BaseModel):
    learner_id: str
    session_id: str
    skill_id: str


class ContentViewedRequest(BaseModel):
    learner_id: str
    session_id: str
    skill_id: str


class ReflectionRequest(BaseModel):
    learner_id: str
    lo_id: str
    strategy: str = Field(..., min_length=1)
    worked: str = Field(..., min_length=1)
    change: str = Field(..., min_length=1)


class ChallengeRequest(BaseModel):
    learner_id: str
    lo_id: str


class OverrideRequest(BaseModel):
    teacher_id: str
    learner_id: str
    lo_id: str
    skill_id: Optional[str] = None
    new_state: str
    justification: str = Field(..., min_length=5)


class SimulationStartRequest(BaseModel):
    learner_id: str
    lo_id: str
    session_id: str


class SimulationDecisionRequest(BaseModel):
    learner_id: str
    option_key: str
    prediction: Optional[str] = None


class TransferStartRequest(BaseModel):
    learner_id: str
    lo_id: str
    case_id: str


class TransferSubmitRequest(BaseModel):
    learner_id: str
    decisions: List[Dict[str, str]]


class CohortRequest(BaseModel):
    teacher_id: str
    name: str
    lo_id: str = "lo_asteroid_01"


class AssignGroupsRequest(BaseModel):
    cohort_id: str
    learners: List[str]
    num_groups: int = 3
    seed: Optional[int] = None
    ai_fill: bool = True


class StartCompetitionRequest(BaseModel):
    cohort_id: str
    teacher_id: str
    group_ids: Optional[List[str]] = None
    deadline_minutes: int = 1440
    lo_id: str = "lo_asteroid_01"
    ecosystem_id: str = "eco_1"
    stage_rounds: Optional[Dict[str, int]] = None
    experience_id: Optional[str] = None


class ChooseRequest(BaseModel):
    group_id: str
    learner_id: str
    line_id: str
    option_key: str
    confidence: float = 0.8
    justification: str = ""


class DissentRequest(BaseModel):
    group_id: str
    learner_id: str
    line_id: str
    reason: str


class PredictRequest(BaseModel):
    group_id: str
    learner_id: str
    stage_id: str
    arrival_round: int
    tons: float
    npv: float


class FinalReflectionRequest(BaseModel):
    group_id: str
    learner_id: str
    decisions: List[Dict[str, str]]


class RoleAssignRequest(BaseModel):
    group_id: str
    mapping: Dict[str, str]


class WithholdRequest(BaseModel):
    group_id: str
    learner_id: str
    withhold: bool


class BidRequest(BaseModel):
    group_id: str
    learner_id: str
    window_id: str
    amount: float


class SupplyBidRequest(BaseModel):
    group_id: str
    learner_id: str
    lot_id: str


class AgreementRequest(BaseModel):
    from_group_id: str
    learner_id: str
    target_group_id: str
    kind: str


class AgreementRespondRequest(BaseModel):
    group_id: str
    learner_id: str
    agreement_id: str
    accept: bool


class AdvanceStageRequest(BaseModel):
    teacher_id: str


# --- Rutas ---

@router.get("/lo")
def list_los() -> Dict[str, Any]:
    return {
        "lo": {
            "id": "lo_asteroid_01",
            "title": "Minería de asteroide cercano",
            "skills": [
                {"id": "skill_orbital_timing", "name": "Restricciones orbitales y de combustible"},
                {"id": "skill_risk_cost", "name": "Trade-offs costo-riesgo-beneficio"},
                {"id": "skill_leadership", "name": "Liderazgo bajo presión"},
                {"id": "skill_negotiation_cooperation", "name": "Negociación y cooperación"},
                {"id": "skill_strategic_justification", "name": "Justificar decisiones bajo incertidumbre"},
            ],
        }
    }


@router.get("/learner/{learner_id}/state")
def learner_state(learner_id: str) -> Dict[str, Any]:
    entries = ledger.filter(learner_id=learner_id)
    states = []
    for skill_id in [
        "skill_orbital_timing",
        "skill_risk_cost",
        "skill_leadership",
        "skill_negotiation_cooperation",
        "skill_strategic_justification",
    ]:
        skill_entries = [e for e in entries if e.skill_id == skill_id]
        gap = calibration_gap(entries, learner_id=learner_id, skill_id=skill_id)
        states.append(
            {
                "skill_id": skill_id,
                "state": determine_state(skill_entries, skill_id, calibration_gap=gap, params=mastery_params),
                "score": round(skill_score(skill_entries, skill_id, datetime.now(timezone.utc), mastery_params), 3),
                "calibration_gap": round(gap, 3),
            }
        )
    return {"learner_id": learner_id, "states": states}


@router.post("/quiz/{lo_id}/answer")
def submit_quiz_answer(lo_id: str, payload: QuizAnswerRequest) -> Dict[str, Any]:
    if lo_id != quiz_runtime.lo_id:
        raise HTTPException(status_code=404, detail="LO no encontrado")
    try:
        result = quiz_runtime.submit(
            learner_id=payload.learner_id,
            session_id=payload.session_id,
            item_id=payload.item_id,
            answer_key=payload.answer_key,
            confidence_declared=payload.confidence_declared,
            help_level=payload.help_level,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    # Integración: si se detectó una misconception en el quiz, el tutor la aborda.
    if result.misconception_detected:
        for session in tutor_runtime.sessions.values():
            if session.learner_id == payload.learner_id:
                session.active_misconceptions.append(result.misconception_detected)

    return result.__dict__


@router.get("/quiz/{lo_id}/items")
def list_quiz_items(lo_id: str) -> Dict[str, Any]:
    return {"items": quiz_runtime.list_items()}


@router.post("/quiz/{lo_id}/diagnostic")
def mark_diagnostic(lo_id: str, payload: DiagnosticRequest) -> Dict[str, Any]:
    entry = quiz_runtime.mark_diagnostic_done(payload.learner_id, payload.session_id, payload.skill_id)
    return {"event_id": entry.event_id, "event_type": entry.event_type}


@router.post("/quiz/{lo_id}/content-viewed")
def mark_content_viewed(lo_id: str, payload: ContentViewedRequest) -> Dict[str, Any]:
    entry = quiz_runtime.mark_content_viewed(payload.learner_id, payload.session_id, payload.skill_id)
    return {"event_id": entry.event_id, "event_type": entry.event_type}


# --- Tutor ---

@router.post("/tutor/session/start")
def start_tutor_session(payload: TutorSessionRequest) -> Dict[str, Any]:
    session = tutor_runtime.start_session(payload.learner_id, payload.lo_id, payload.skill_id)
    return {"session_id": session.session_id, "state": session.to_dict()}


@router.post("/tutor/{session_id}/message")
def tutor_message(session_id: str, payload: TutorMessageRequest) -> Dict[str, Any]:
    session = tutor_runtime.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Sesión de tutor no encontrada")
    result = tutor_runtime.handle_message(session, payload.message)
    return {
        "reply_text": result.reply_text,
        "scaffold_level": result.scaffold_level,
        "detected_misconception": result.detected_misconception,
        "integrity_flag": result.integrity_flag,
        "session_state": result.session_state,
        "event_ids": result.event_ids,
    }


@router.post("/tutor/{session_id}/teachback")
def tutor_teachback(session_id: str, payload: TeachBackRequest) -> Dict[str, Any]:
    session = tutor_runtime.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Sesión de tutor no encontrada")
    result = run_teachback(tutor_runtime, session, payload.explanation, evaluator_llm)
    return {
        "reply_text": result.reply_text,
        "evaluated": result.evaluated,
        "approved": result.approved,
        "evaluation": result.evaluation,
        "event_ids": result.event_ids,
    }


@router.post("/evaluator/evaluate")
def evaluate_explanation(payload: Dict[str, Any]) -> Dict[str, Any]:
    text = payload.get("text", "")
    return evaluator_llm.complete(SYSTEM_PROMPT_EVALUATOR, text)


# --- Simulación ---

@router.post("/simulation/{lo_id}/start")
def start_simulation(lo_id: str, payload: SimulationStartRequest) -> Dict[str, Any]:
    state = simulation_runtime.start(payload.learner_id, payload.lo_id, payload.session_id)
    decision = simulation_runtime.get_current_decision(state)
    return {"session_id": payload.session_id, "state": state.to_dict(), "decision": decision}


@router.get("/simulation/{session_id}/decision")
def get_simulation_decision(session_id: str) -> Dict[str, Any]:
    state = simulation_runtime.get_state(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Simulación no encontrada")
    return {"decision": simulation_runtime.get_current_decision(state), "state": state.to_dict()}


@router.post("/simulation/{session_id}/decision")
def submit_simulation_decision(session_id: str, payload: SimulationDecisionRequest) -> Dict[str, Any]:
    state = simulation_runtime.get_state(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Simulación no encontrada")
    try:
        result = simulation_runtime.submit_decision(state, payload.option_key, payload.prediction)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "decision_id": result.decision_id,
        "option_key": result.option_key,
        "effects_applied": result.effects_applied,
        "variables_after": result.variables_after,
        "prediction": result.prediction,
        "prediction_accuracy": result.prediction_accuracy,
        "act_completed": result.act_completed,
        "simulation_completed": result.simulation_completed,
        "next_decision": result.next_decision,
        "event_ids": result.event_ids,
    }


# --- Transferencia ---

@router.post("/transfer/{lo_id}/start")
def start_transfer(lo_id: str, payload: TransferStartRequest) -> Dict[str, Any]:
    session_id = f"transfer_{payload.learner_id}_{payload.case_id}"
    state = transfer_runtime.start(payload.learner_id, payload.case_id, session_id)
    case = transfer_runtime.get_case(payload.case_id)
    return {"session_id": session_id, "case": case, "state": {"case_id": state.case_id}}


@router.post("/transfer/{session_id}/submit")
def submit_transfer(session_id: str, payload: TransferSubmitRequest) -> Dict[str, Any]:
    state = transfer_runtime.states.get(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Caso de transferencia no encontrado")
    result = transfer_runtime.submit(state, session_id, payload.decisions)
    return {
        "case_id": result.case_id,
        "passed": result.passed,
        "score": result.score,
        "correct_count": result.correct_count,
        "total": result.total,
        "feedback": result.feedback,
        "event_ids": result.event_ids,
    }


# --- Pasaporte de evidencia (estudiante) ---

@router.get("/learner/{learner_id}/passport")
def get_passport(learner_id: str, lo_id: str = "lo_asteroid_01") -> Dict[str, Any]:
    passport = passport_service.get_passport(learner_id, lo_id)
    checklist = passport_service.get_checklist(learner_id, lo_id)
    return passport_to_dict(passport, checklist)


@router.post("/learner/reflection")
def submit_reflection(payload: ReflectionRequest) -> Dict[str, Any]:
    return passport_service.submit_reflection(
        payload.learner_id,
        payload.lo_id,
        payload.strategy,
        payload.worked,
        payload.change,
    )


@router.post("/learner/challenge")
def request_challenge(payload: ChallengeRequest) -> Dict[str, Any]:
    return passport_service.request_challenge(payload.learner_id, payload.lo_id)


# --- Panel docente ---

@router.get("/teacher/cohort")
def get_cohort(teacher_id: Optional[str] = None) -> Dict[str, Any]:
    return teacher_panel.get_cohort(teacher_id).to_dict()


@router.get("/teacher/alerts")
def get_alerts(teacher_id: Optional[str] = None) -> Dict[str, Any]:
    return {"alerts": teacher_panel.get_alerts(teacher_id)}


@router.get("/teacher/student/{learner_id}")
def get_student_detail(learner_id: str) -> Dict[str, Any]:
    return teacher_panel.get_student_detail(learner_id)


@router.post("/teacher/override")
def apply_override(payload: OverrideRequest) -> Dict[str, Any]:
    try:
        return teacher_panel.apply_override(
            payload.teacher_id,
            payload.learner_id,
            payload.lo_id,
            payload.skill_id,
            payload.new_state,
            payload.justification,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --- Competición grupal (Fase 7) ---

@router.post("/teacher/cohort")
def create_cohort(payload: CohortRequest) -> Dict[str, Any]:
    return competition_service.create_cohort(payload.teacher_id, payload.name, payload.lo_id)


@router.get("/teacher/cohorts")
def list_cohorts() -> Dict[str, Any]:
    return {"cohorts": competition_service.list_cohorts()}


@router.post("/teacher/cohort/{cohort_id}/groups")
def assign_groups(cohort_id: str, payload: AssignGroupsRequest) -> Dict[str, Any]:
    return competition_service.assign_groups(
        cohort_id,
        payload.learners,
        num_groups=payload.num_groups,
        seed=payload.seed,
        ai_fill=payload.ai_fill,
    )


@router.post("/teacher/competition/start")
def start_competition(payload: StartCompetitionRequest) -> Dict[str, Any]:
    try:
        return competition_service.start_competition(
            payload.cohort_id,
            payload.teacher_id,
            group_ids=payload.group_ids,
            deadline_minutes=payload.deadline_minutes,
            lo_id=payload.lo_id,
            ecosystem_id=payload.ecosystem_id,
            stage_rounds=payload.stage_rounds,
            experience_id=payload.experience_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/competition/{competition_id}")
def get_competition(competition_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_competition(competition_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/learner/{learner_id}/competition")
def get_learner_competition(learner_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_learner_competition(learner_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/competition/{competition_id}/round")
def get_current_round(competition_id: str, learner_id: Optional[str] = None) -> Dict[str, Any]:
    try:
        return competition_service.get_round(competition_id, learner_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/competition/{competition_id}/choose")
def competition_choose(competition_id: str, payload: ChooseRequest) -> Dict[str, Any]:
    """Un miembro propone y vota una opción para una línea de la ronda."""
    try:
        return competition_service.choose(
            competition_id,
            payload.group_id,
            payload.learner_id,
            payload.line_id,
            payload.option_key,
            confidence=payload.confidence,
            justification=payload.justification,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/dissent")
def competition_dissent(competition_id: str, payload: DissentRequest) -> Dict[str, Any]:
    """La minoría registra su razón después del resultado de una línea."""
    try:
        return competition_service.dissent(
            competition_id, payload.group_id, payload.learner_id, payload.line_id, payload.reason
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/predict")
def competition_predict(competition_id: str, payload: PredictRequest) -> Dict[str, Any]:
    """Predicción por etapa y por miembro (calibración)."""
    try:
        return competition_service.predict(
            competition_id,
            payload.group_id,
            payload.learner_id,
            payload.stage_id,
            payload.arrival_round,
            payload.tons,
            payload.npv,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/withhold")
def competition_withhold(competition_id: str, payload: WithholdRequest) -> Dict[str, Any]:
    """Retener la venta esta ronda (posible cártel con otros grupos)."""
    try:
        return competition_service.set_withhold(
            competition_id, payload.group_id, payload.learner_id, payload.withhold
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/competition/{competition_id}/badges")
def competition_badges(competition_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_badges(competition_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/competition/{competition_id}/reflection")
def competition_reflection(
    competition_id: str, payload: FinalReflectionRequest
) -> Dict[str, Any]:
    """Reflexión final: tres decisiones que cambiaría y por qué."""
    try:
        return competition_service.submit_reflection(
            competition_id,
            payload.group_id,
            payload.learner_id,
            payload.decisions,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/competition/{competition_id}/reflections")
def competition_reflections(competition_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_reflections(competition_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/competition/{competition_id}/bid")
def competition_bid(competition_id: str, payload: BidRequest) -> Dict[str, Any]:
    """Puja por una ventana de lanzamiento (se resuelve al entrar a la Vuelta)."""
    try:
        return competition_service.place_bid(
            competition_id, payload.group_id, payload.learner_id, payload.window_id, payload.amount
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/supply-market")
def competition_supply_bid(competition_id: str, payload: SupplyBidRequest) -> Dict[str, Any]:
    """Puja por un lote del mercado de insumos (T3)."""
    try:
        return competition_service.place_supply_bid(
            competition_id, payload.group_id, payload.learner_id, payload.lot_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/agreements")
def competition_propose_agreement(competition_id: str, payload: AgreementRequest) -> Dict[str, Any]:
    """Propone una alianza o cártel a otro grupo."""
    try:
        return competition_service.propose_agreement(
            competition_id,
            payload.from_group_id,
            payload.learner_id,
            payload.target_group_id,
            payload.kind,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/competition/{competition_id}/agreements/respond")
def competition_respond_agreement(
    competition_id: str, payload: AgreementRespondRequest
) -> Dict[str, Any]:
    try:
        return competition_service.respond_agreement(
            competition_id,
            payload.group_id,
            payload.learner_id,
            payload.agreement_id,
            payload.accept,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/competition/{competition_id}/projection")
def competition_projection(competition_id: str, group_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_projection(competition_id, group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/competition/{competition_id}/ranking")
def competition_ranking(competition_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_ranking(competition_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/competition/{competition_id}/debrief")
def competition_debrief(competition_id: str, group_id: str) -> Dict[str, Any]:
    try:
        return competition_service.get_debrief(competition_id, group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/teacher/competition/{competition_id}/roles")
def competition_assign_roles(competition_id: str, payload: RoleAssignRequest) -> Dict[str, Any]:
    try:
        return competition_service.assign_roles(competition_id, payload.group_id, payload.mapping)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/teacher/competition/{competition_id}/advance")
def advance_stage(competition_id: str, payload: AdvanceStageRequest) -> Dict[str, Any]:
    try:
        return competition_service.advance_stage(competition_id, payload.teacher_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
