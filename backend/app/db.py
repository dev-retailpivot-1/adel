"""Capa de persistencia en PostgreSQL (SQLAlchemy).

Replica el esquema de `prisma/schema.prisma`. El ledger `Event` es append-only.
La app usa esta capa cuando `DATABASE_URL` está definido; si no, usa el ledger
en memoria (demos y tests).
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


# ---------- Modelos ----------

class Learner(Base):
    __tablename__ = "learner"
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("user_account.id"), nullable=True)
    display_name = Column(String)
    locale = Column(String, default="es")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class Teacher(Base):
    __tablename__ = "teacher"
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("user_account.id"), nullable=True)
    display_name = Column(String)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class User(Base):
    """Cuenta de acceso. Multi-rol: roles = ["student", "teacher", "admin"]."""
    __tablename__ = "user_account"
    id = Column(String, primary_key=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    roles = Column(JSON, default=list)
    display_name = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_login = Column(DateTime(timezone=True), nullable=True)


class EmailOutbox(Base):
    """Cola de correos: se registra siempre; se envía si hay SMTP."""
    __tablename__ = "email_outbox"
    id = Column(String, primary_key=True)
    to_email = Column(String)
    subject = Column(String)
    body = Column(Text)
    status = Column(String, default="pending")  # pending | sent | failed
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    sent_at = Column(DateTime(timezone=True), nullable=True)


class Course(Base):
    __tablename__ = "course"
    id = Column(String, primary_key=True)
    teacher_id = Column(String, ForeignKey("teacher.id"))
    name = Column(String)
    lo_id = Column(String)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class CourseEnrollment(Base):
    __tablename__ = "course_enrollment"
    id = Column(String, primary_key=True)
    course_id = Column(String, ForeignKey("course.id"))
    learner_id = Column(String, ForeignKey("learner.id"))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class LearningObjective(Base):
    __tablename__ = "learning_objective"
    id = Column(String, primary_key=True)
    title = Column(String)
    description = Column(Text)
    version = Column(String, default="v1")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Skill(Base):
    __tablename__ = "skill"
    id = Column(String, primary_key=True)
    lo_id = Column(String, ForeignKey("learning_objective.id"))
    name = Column(String)
    description = Column(Text)


class Misconception(Base):
    __tablename__ = "misconception"
    id = Column(String, primary_key=True)
    skill_id = Column(String, ForeignKey("skill.id"))
    name = Column(String)
    description = Column(Text)
    detection_pattern = Column(Text)


class RubricCriterion(Base):
    __tablename__ = "rubric_criterion"
    id = Column(String, primary_key=True)
    lo_id = Column(String, ForeignKey("learning_objective.id"))
    name = Column(String)
    description = Column(Text)
    levels = Column(JSON)
    version = Column(String, default="rubric_v1")


class QuizItem(Base):
    __tablename__ = "quiz_item"
    id = Column(String, primary_key=True)
    skill_id = Column(String, ForeignKey("skill.id"))
    difficulty = Column(String)
    misconception_id = Column(String, ForeignKey("misconception.id"))
    question = Column(Text)
    options = Column(JSON)
    correct_answer = Column(String)
    explanation = Column(Text)
    parallel_group = Column(String)


class SimulationCase(Base):
    __tablename__ = "simulation_case"
    id = Column(String, primary_key=True)
    lo_id = Column(String, ForeignKey("learning_objective.id"))
    act = Column(Integer)
    title = Column(String)
    description = Column(Text)
    variables = Column(JSON)
    decisions = Column(JSON)
    rules = Column(JSON)


class TransferCase(Base):
    __tablename__ = "transfer_case"
    id = Column(String, primary_key=True)
    lo_id = Column(String, ForeignKey("learning_objective.id"))
    title = Column(String)
    description = Column(Text)
    structure = Column(JSON)
    equivalence_validated = Column(Boolean, default=False)
    reviewed_by = Column(String)


class ContentGraphEdge(Base):
    __tablename__ = "content_graph_edge"
    id = Column(String, primary_key=True)
    from_skill_id = Column(String, ForeignKey("skill.id"))
    to_skill_id = Column(String, ForeignKey("skill.id"))
    relation = Column(String)


class Session(Base):
    __tablename__ = "session"
    id = Column(String, primary_key=True)
    learner_id = Column(String, ForeignKey("learner.id"))
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    ended_at = Column(DateTime(timezone=True))
    mode = Column(String)


class Event(Base):
    __tablename__ = "event"
    event_id = Column(String, primary_key=True)
    event_type = Column(String, nullable=False, index=True)
    learner_id = Column(String, ForeignKey("learner.id"), nullable=False, index=True)
    lo_id = Column(String)
    skill_id = Column(String, ForeignKey("skill.id"))
    source = Column(String)
    session_id = Column(String, ForeignKey("session.id"))
    timestamp = Column(DateTime(timezone=True), nullable=False)
    evidence_type = Column(String)
    help_level = Column(Integer)
    result = Column(String)
    confidence_declared = Column(Float)
    detection_confidence = Column(Float)
    context = Column(JSON)
    weight = Column(Float)
    explanation = Column(Text)


class LearnerState(Base):
    __tablename__ = "learner_state"
    id = Column(String, primary_key=True)
    learner_id = Column(String, ForeignKey("learner.id"))
    lo_id = Column(String)
    skill_id = Column(String, ForeignKey("skill.id"))
    state = Column(String)
    score = Column(Float, default=0.0)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    last_event_id = Column(String)


class CalibrationWindow(Base):
    __tablename__ = "calibration_window"
    id = Column(String, primary_key=True)
    learner_id = Column(String)
    skill_id = Column(String)
    window_start = Column(DateTime(timezone=True))
    window_end = Column(DateTime(timezone=True))
    gap = Column(Float)
    high_confidence_errors = Column(Integer, default=0)


class IntegrityFlag(Base):
    __tablename__ = "integrity_flag"
    id = Column(String, primary_key=True)
    learner_id = Column(String, ForeignKey("learner.id"))
    event_id = Column(String)
    flag_type = Column(String)
    description = Column(Text)
    status = Column(String, default="open")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ReviewSchedule(Base):
    __tablename__ = "review_schedule"
    id = Column(String, primary_key=True)
    learner_id = Column(String, ForeignKey("learner.id"))
    skill_id = Column(String, ForeignKey("skill.id"))
    scheduled_at = Column(DateTime(timezone=True))
    status = Column(String, default="pending")
    item_id = Column(String)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class TeacherAlert(Base):
    __tablename__ = "teacher_alert"
    id = Column(String, primary_key=True)
    teacher_id = Column(String, ForeignKey("teacher.id"))
    learner_id = Column(String)
    lo_id = Column(String)
    alert_type = Column(String)
    description = Column(Text)
    status = Column(String, default="open")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class TeacherOverride(Base):
    __tablename__ = "teacher_override"
    id = Column(String, primary_key=True)
    teacher_id = Column(String, ForeignKey("teacher.id"))
    learner_id = Column(String, ForeignKey("learner.id"))
    lo_id = Column(String)
    skill_id = Column(String)
    previous_state = Column(String)
    new_state = Column(String)
    justification = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class DiagnosticResponse(Base):
    __tablename__ = "diagnostic_response"
    id = Column(String, primary_key=True)
    learner_id = Column(String, ForeignKey("learner.id"))
    lo_id = Column(String)
    skill_id = Column(String)
    response_text = Column(Text)
    misconception_id = Column(String, ForeignKey("misconception.id"))
    confidence_declared = Column(Float)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class TutorSession(Base):
    __tablename__ = "tutor_session"
    id = Column(String, primary_key=True)
    session_id = Column(String, unique=True)
    session = Column(String, ForeignKey("session.id"))
    learner_id = Column(String, ForeignKey("learner.id"))
    lo_id = Column(String)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    ended_at = Column(DateTime(timezone=True))
    learner_state_snapshot = Column(JSON)
    messages = Column(JSON)


class Configuration(Base):
    __tablename__ = "configuration"
    id = Column(String, primary_key=True)
    key = Column(String, unique=True)
    value = Column(JSON)
    version = Column(String)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    updated_by = Column(String)


# ---------- Fase 7: Cohorte, grupos y competición ----------

class Cohort(Base):
    __tablename__ = "cohort"
    id = Column(String, primary_key=True)
    name = Column(String)
    lo_id = Column(String)
    teacher_id = Column(String, ForeignKey("teacher.id"))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class LearnerGroup(Base):
    # "group" es palabra reservada en SQL; se usa learner_group.
    __tablename__ = "learner_group"
    id = Column(String, primary_key=True)
    cohort_id = Column(String, ForeignKey("cohort.id"))
    name = Column(String)
    is_ai = Column(Boolean, default=False)
    ai_strategy = Column(String)  # cautious | aggressive | opportunist
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class GroupMember(Base):
    __tablename__ = "group_member"
    id = Column(String, primary_key=True)
    group_id = Column(String, ForeignKey("learner_group.id"))
    learner_id = Column(String, ForeignKey("learner.id"))
    role = Column(String, default="member")  # member | leader
    joined_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Competition(Base):
    __tablename__ = "competition"
    id = Column(String, primary_key=True)
    cohort_id = Column(String, ForeignKey("cohort.id"))
    lo_id = Column(String)
    case_id = Column(String)
    ecosystem_id = Column(String, ForeignKey("ecosystem.id"))
    teacher_id = Column(String)
    status = Column(String, default="pending")  # pending | active | finished
    current_round = Column(Integer, default=0)
    deadline_minutes = Column(Integer, default=1440)
    state_json = Column(JSON)  # Estado vivo serializado (reconstrucción tras reinicio)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    started_at = Column(DateTime(timezone=True))
    finished_at = Column(DateTime(timezone=True))


class Round(Base):
    __tablename__ = "round"
    id = Column(String, primary_key=True)
    competition_id = Column(String, ForeignKey("competition.id"))
    decision_id = Column(String)
    act = Column(Integer)
    round_index = Column(Integer)
    status = Column(String, default="open")  # open | resolved
    deadline = Column(DateTime(timezone=True))
    opened_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime(timezone=True))


class Submission(Base):
    __tablename__ = "submission"
    id = Column(String, primary_key=True)
    round_id = Column(String, ForeignKey("round.id"))
    group_id = Column(String, ForeignKey("learner_group.id"))
    option_key = Column(String)
    proposed_by = Column(String, ForeignKey("learner.id"))
    confirmations = Column(JSON, default=list)
    rejections = Column(JSON, default=list)
    consensus = Column(Boolean, default=False)
    is_carry_over = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class RoundDecision(Base):
    """Resultado por línea de una ronda de competición (Fase 8).

    Una ronda es un paquete de 10 líneas; cada línea se vota por mayoría.
    """
    __tablename__ = "round_decision"
    id = Column(String, primary_key=True)  # {round_id}_{group_id}_{line_id}
    round_id = Column(String, ForeignKey("round.id"))
    group_id = Column(String, ForeignKey("learner_group.id"))
    line_id = Column(String)
    winner = Column(String)
    proposals = Column(JSON, default=list)
    votes = Column(JSON, default=dict)
    majority = Column(Boolean, default=False)
    is_carry_over = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Ecosystem(Base):
    __tablename__ = "ecosystem"
    id = Column(String, primary_key=True)
    lo_id = Column(String)
    mentor_persona = Column(JSON)
    quiz_items = Column(JSON)
    case_config = Column(JSON)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class LOLibrary(Base):
    """Biblioteca de LOs que el docente puede elegir al crear un cohorte."""
    __tablename__ = "lo_library"
    id = Column(String, primary_key=True)
    lo_id = Column(String, unique=True)
    title = Column(String)
    description = Column(String)
    version = Column(String, default="v1")
    is_active = Column(Boolean, default=True)


class Experience(Base):
    """Experiencia de competición generada desde un LO (LLM + revisión humana)."""
    __tablename__ = "experience"
    id = Column(String, primary_key=True)
    lo_id = Column(String)
    title = Column(String)
    description = Column(String)
    status = Column(String, default="draft")  # draft | in_review | published
    case_data = Column(JSON)
    created_by = Column(String)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    published_at = Column(DateTime(timezone=True), nullable=True)


# ---------- Engine y sesión ----------

_engine = None
_SessionFactory = None


def init_db(database_url: Optional[str] = None) -> None:
    global _engine, _SessionFactory
    url = database_url or os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL no configurado")
    _engine = create_engine(url, pool_pre_ping=True)
    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False)


def get_session():
    if _SessionFactory is None:
        init_db()
    return _SessionFactory()


def create_tables() -> None:
    if _engine is None:
        init_db()
    Base.metadata.create_all(_engine)
    ensure_user_columns()


def ensure_user_columns() -> None:
    """Migración ligera: añade `user_id` a tablas existentes (idempotente)."""
    from sqlalchemy import inspect, text

    inspector = inspect(_engine)
    for table in ("learner", "teacher"):
        if not inspector.has_table(table):
            continue
        cols = {c["name"] for c in inspector.get_columns(table)}
        if "user_id" not in cols:
            with _engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN user_id VARCHAR"))
