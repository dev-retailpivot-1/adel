"""Pruebas de los modelos de la Fase 7 (cohorte, grupos y competición)."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import (
    Base,
    Cohort,
    Competition,
    Ecosystem,
    GroupMember,
    Learner,
    LearnerGroup,
    LOLibrary,
    Round,
    Submission,
    Teacher,
)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    s = Session()
    yield s
    s.close()


def test_lo_library_model(session):
    lib = LOLibrary(
        id="lo_asteroid_01",
        lo_id="lo_asteroid_01",
        title="Minería de asteroide cercano",
        description="Decisión estratégica bajo incertidumbre.",
        version="v1",
    )
    session.add(lib)
    session.commit()
    assert session.get(LOLibrary, "lo_asteroid_01").title == "Minería de asteroide cercano"


def test_ecosystem_model(session):
    eco = Ecosystem(
        id="eco_1",
        lo_id="lo_asteroid_01",
        mentor_persona={"name": "Mentor", "tone": "socrático"},
        quiz_items=["q1", "q2"],
        case_config={"case_id": "sim_asteroid_01"},
    )
    session.add(eco)
    session.commit()
    assert session.get(Ecosystem, "eco_1").mentor_persona["tone"] == "socrático"


def test_cohort_and_groups(session):
    teacher = Teacher(id="tea_1", display_name="Prof. Ana")
    session.add(teacher)
    cohort = Cohort(id="coh_1", name="Piloto 2026", lo_id="lo_asteroid_01", teacher_id="tea_1")
    session.add(cohort)
    group = LearnerGroup(id="grp_1", cohort_id="coh_1", name="Grupo 1", is_ai=False)
    session.add(group)
    session.commit()
    assert group.cohort_id == "coh_1"
    assert group.is_ai is False


def test_ai_group(session):
    teacher = Teacher(id="tea_1", display_name="Prof. Ana")
    cohort = Cohort(id="coh_1", name="Piloto", lo_id="lo_asteroid_01", teacher_id="tea_1")
    group = LearnerGroup(
        id="grp_ai",
        cohort_id="coh_1",
        name="Grupo IA",
        is_ai=True,
        ai_strategy="cautious",
    )
    session.add_all([teacher, cohort, group])
    session.commit()
    assert session.get(LearnerGroup, "grp_ai").ai_strategy == "cautious"


def test_group_members(session):
    teacher = Teacher(id="tea_1", display_name="Prof. Ana")
    cohort = Cohort(id="coh_1", name="Piloto", lo_id="lo_asteroid_01", teacher_id="tea_1")
    group = LearnerGroup(id="grp_1", cohort_id="coh_1", name="Grupo 1")
    learner = Learner(id="stu_1")
    member = GroupMember(id="gm_1", group_id="grp_1", learner_id="stu_1", role="leader")
    session.add_all([teacher, cohort, group, learner, member])
    session.commit()
    assert session.get(GroupMember, "gm_1").role == "leader"


def test_competition_round_submission(session):
    teacher = Teacher(id="tea_1", display_name="Prof. Ana")
    learner = Learner(id="stu_1")
    cohort = Cohort(id="coh_1", name="Piloto", lo_id="lo_asteroid_01", teacher_id="tea_1")
    group = LearnerGroup(id="grp_1", cohort_id="coh_1", name="Grupo 1")
    eco = Ecosystem(id="eco_1", lo_id="lo_asteroid_01")
    comp = Competition(
        id="comp_1",
        cohort_id="coh_1",
        lo_id="lo_asteroid_01",
        case_id="sim_asteroid_01",
        ecosystem_id="eco_1",
        teacher_id="tea_1",
        deadline_minutes=30,
    )
    rnd = Round(
        id="rnd_1",
        competition_id="comp_1",
        decision_id="D1.1",
        act=1,
        round_index=0,
    )
    sub = Submission(
        id="sub_1",
        round_id="rnd_1",
        group_id="grp_1",
        option_key="B",
        proposed_by="stu_1",
        confirmations=["stu_2"],
        rejections=[],
        consensus=True,
    )
    session.add_all([teacher, learner, cohort, group, eco, comp, rnd, sub])
    session.commit()

    assert session.get(Competition, "comp_1").deadline_minutes == 30
    assert session.get(Round, "rnd_1").status == "open"
    assert session.get(Submission, "sub_1").consensus is True


def test_submission_carry_over(session):
    teacher = Teacher(id="tea_1", display_name="Prof. Ana")
    learner = Learner(id="stu_1")
    cohort = Cohort(id="coh_1", name="Piloto", lo_id="lo_asteroid_01", teacher_id="tea_1")
    group = LearnerGroup(id="grp_1", cohort_id="coh_1", name="Grupo 1")
    eco = Ecosystem(id="eco_1", lo_id="lo_asteroid_01")
    comp = Competition(id="comp_1", cohort_id="coh_1", lo_id="lo_asteroid_01", case_id="sim_1", ecosystem_id="eco_1", teacher_id="tea_1")
    rnd = Round(id="rnd_1", competition_id="comp_1", decision_id="D1.2", act=1, round_index=1)
    sub = Submission(
        id="sub_1",
        round_id="rnd_1",
        group_id="grp_1",
        option_key="A",
        proposed_by="stu_1",
        is_carry_over=True,
    )
    session.add_all([teacher, learner, cohort, group, eco, comp, rnd, sub])
    session.commit()
    assert session.get(Submission, "sub_1").is_carry_over is True
