"""Inicialización de la base de datos: crea tablas y carga el seed del LO Pack.

Ejecutar como módulo: python -m app.db_init
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from .db import (
    Configuration,
    Ecosystem,
    Learner,
    LearningObjective,
    LOLibrary,
    Misconception,
    QuizItem,
    SimulationCase,
    Skill,
    Teacher,
    TransferCase,
    User,
    create_tables,
    get_session,
)
from .quiz.items import QUIZ_ITEMS
from .simulation.cases import INITIAL_VARIABLES, SIMULATION_CASE, TRANSFER_CASES


LO_ID = "lo_asteroid_01"

SKILLS = [
    ("skill_orbital_timing", "Restricciones orbitales y de combustible"),
    ("skill_risk_cost", "Trade-offs costo-riesgo-beneficio"),
    ("skill_leadership", "Liderazgo bajo presión"),
    ("skill_negotiation_cooperation", "Negociación y cooperación"),
    ("skill_strategic_justification", "Justificar decisiones bajo incertidumbre"),
]

MISCONCEPTIONS = [
    ("misc_first_mover", "skill_orbital_timing", "El primero en llegar siempre gana"),
    ("misc_budget_wins", "skill_risk_cost", "El mayor presupuesto gana"),
    ("misc_orbit_logistics", "skill_orbital_timing", "La ventana orbital es un detalle logístico"),
    ("misc_coop_always", "skill_negotiation_cooperation", "Cooperar siempre es mejor"),
    ("misc_fixed_value", "skill_risk_cost", "El valor del asteroide es fijo y conocido"),
    ("misc_info_eliminates", "skill_strategic_justification", "Más información elimina la incertidumbre"),
    ("misc_leader_commands", "skill_leadership", "Liderar es dar órdenes y mantener el control"),
    ("misc_negotiation_win", "skill_negotiation_cooperation", "Negociar es ganarle al otro"),
    ("misc_survival_heroism", "skill_leadership", "El heroísmo individual salva la misión"),
]

CONFIGURATION = {
    "weights": {
        "help_factors": {"0": 1.0, "1": 0.6, "2": 0.3},
        "default_help_factor": 0.1,
        "context_multipliers": {"transferencia": 1.5, "retencion": 1.3, "high_risk": 1.2},
    },
    "thresholds": {
        "calibration_gap": 0.2,
        "retention_days": 7,
        "prior": 0.2,
        "prior_strength": 2.0,
        "recency_lambda": 0.01,
    },
    "review_calendar": [2, 7, 30],
    "rubric_version": "rubric_v1",
}

# Biblioteca de LOs disponibles para que el docente elija al crear un cohorte.
LO_LIBRARY = [
    {
        "lo_id": LO_ID,
        "title": "Minería de asteroide cercano",
        "description": "Decisión estratégica bajo incertidumbre con liderazgo, negociación y cooperación.",
        "version": "v1",
    },
]

# Ecosistema instanciado por LO (mentor IA + quiz + caso). Se crea al sembrar y
# se instancia por competición en la Fase 7.2.
ECOSYSTEM = {
    "mentor_persona": {
        "name": "Mentor de misiones espaciales",
        "tone": "socrático, respetuoso, orientado a la decisión",
        "scaffold_levels": ["pregunta abierta", "pista", "contraejemplo", "explicación breve"],
    },
    "quiz_items": [item["id"] for item in QUIZ_ITEMS],
    "case_config": {
        "case_id": SIMULATION_CASE["id"],
        "acts": [act["act"] for act in SIMULATION_CASE["acts"]],
        "variables": INITIAL_VARIABLES,
    },
}


def seed() -> None:
    create_tables()
    with get_session() as session:
        # LO
        if not session.get(LearningObjective, LO_ID):
            session.add(
                LearningObjective(
                    id=LO_ID,
                    title="Minería de asteroide cercano",
                    description="Decisión estratégica bajo incertidumbre con liderazgo, negociación y cooperación.",
                    version="v1",
                )
            )

        # Skills
        for skill_id, name in SKILLS:
            if not session.get(Skill, skill_id):
                session.add(Skill(id=skill_id, lo_id=LO_ID, name=name, description=name))

        # Misconceptions
        for mid, skill_id, name in MISCONCEPTIONS:
            if not session.get(Misconception, mid):
                session.add(
                    Misconception(
                        id=mid,
                        skill_id=skill_id,
                        name=name,
                        description=name,
                    )
                )

        # Quiz items
        for item in QUIZ_ITEMS:
            if not session.get(QuizItem, item["id"]):
                session.add(
                    QuizItem(
                        id=item["id"],
                        skill_id=item["skill_id"],
                        difficulty=item["difficulty"],
                        misconception_id=item.get("misconception_id"),
                        question=item["question"],
                        options=item["options"],
                        correct_answer=item["correct_answer"],
                        explanation=item["explanation"],
                        parallel_group=item.get("parallel_group"),
                    )
                )

        # Simulation cases (un registro por acto)
        for act in SIMULATION_CASE["acts"]:
            case_id = f"{SIMULATION_CASE['id']}_act{act['act']}"
            if not session.get(SimulationCase, case_id):
                session.add(
                    SimulationCase(
                        id=case_id,
                        lo_id=LO_ID,
                        act=act["act"],
                        title=act["title"],
                        description=act["description"],
                        variables=SIMULATION_CASE.get("variables", {}),
                        decisions=act["decisions"],
                        rules=SIMULATION_CASE.get("rules", []),
                    )
                )

        # Transfer cases
        for case in TRANSFER_CASES:
            if not session.get(TransferCase, case["id"]):
                session.add(
                    TransferCase(
                        id=case["id"],
                        lo_id=LO_ID,
                        title=case["title"],
                        description=case["description"],
                        structure={"resource": case.get("resource"), "surface": case.get("surface")},
                        equivalence_validated=case.get("equivalence_validated", False),
                    )
                )

        # Configuration (idempotente: solo inserta si la clave no existe)
        existing_keys = {
            c.key for c in session.execute(select(Configuration)).scalars().all()
        }
        for key, value in CONFIGURATION.items():
            if key not in existing_keys:
                session.add(
                    Configuration(
                        id=str(uuid.uuid4()),
                        key=key,
                        value=value,
                        version="v1",
                    )
                )

        # Biblioteca de LOs (idempotente)
        for entry in LO_LIBRARY:
            if not session.get(LOLibrary, entry["lo_id"]):
                session.add(LOLibrary(id=entry["lo_id"], **entry))

        # Ecosistema por LO (mentor IA + quiz + caso) — un registro por LO.
        if not session.execute(
            select(Ecosystem).where(Ecosystem.lo_id == LO_ID)
        ).scalar_one_or_none():
            session.add(
                Ecosystem(
                    id=str(uuid.uuid4()),
                    lo_id=LO_ID,
                    mentor_persona=ECOSYSTEM["mentor_persona"],
                    quiz_items=ECOSYSTEM["quiz_items"],
                    case_config=ECOSYSTEM["case_config"],
                )
            )

        session.commit()
    print("Base de datos inicializada y sembrada.")


def bootstrap_admin() -> None:
    """Crea un admin inicial si no existe ninguno y le envía la clave por correo."""
    import os

    from .auth import generate_password, hash_password, send_email

    with get_session() as session:
        admins = [u for u in session.query(User).all() if "admin" in (u.roles or [])]
    if admins:
        print("Ya existe un administrador; no se crea otro.")
        return

    email = os.environ.get("ADMIN_EMAIL", "admin@example.com").lower().strip()
    password = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD") or generate_password()
    user = User(
        id=f"usr_{uuid.uuid4().hex[:12]}",
        email=email,
        password_hash=hash_password(password),
        roles=["admin"],
        display_name="Administrador",
    )
    with get_session() as session:
        session.add(user)
        session.commit()

    body = (
        "Cuenta de administrador del Adaptive Learning System.\n\n"
        f"Usuario: {email}\n"
        f"Contraseña temporal: {password}\n\n"
        "Entra y cambia la contraseña."
    )
    send_email(email, "Cuenta de administrador", body)
    print(f"ADMIN bootstrap -> {email} / {password}")


def bootstrap_demo_users() -> None:
    """Crea (idealmente en local) un docente y un estudiante de prueba desde .env."""
    import os

    from .auth import generate_password, hash_password

    specs = [
        ("TEACHER_EMAIL", "TEACHER_PASSWORD", ["teacher"], "Docente de prueba"),
        ("STUDENT_EMAIL", "STUDENT_PASSWORD", ["student"], "Estudiante de prueba"),
    ]
    for email_var, pw_var, roles, name in specs:
        email = (os.environ.get(email_var) or "").lower().strip()
        if not email:
            continue
        env_password = os.environ.get(pw_var)
        password = env_password or generate_password()
        with get_session() as session:
            user = session.query(User).filter(User.email == email).first()
            if user is None:
                user = User(
                    id=f"usr_{uuid.uuid4().hex[:12]}",
                    email=email,
                    password_hash=hash_password(password),
                    roles=roles,
                    display_name=name,
                )
                session.add(user)
                session.flush()
            elif env_password:
                user.password_hash = hash_password(password)
                user.roles = roles
            if "teacher" in roles and session.get(Teacher, user.id) is None:
                session.add(Teacher(id=user.id, user_id=user.id, display_name=user.display_name))
            if "student" in roles and session.get(Learner, user.id) is None:
                session.add(Learner(id=user.id, user_id=user.id, display_name=user.display_name))
            session.commit()
        print(f"DEMO {roles[0]} -> {email} / {password}")


if __name__ == "__main__":
    seed()
    bootstrap_admin()
    bootstrap_demo_users()
