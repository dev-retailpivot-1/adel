"""Estudio piloto: pre/post, retención a 30 días y encuesta de valor/expectativa/pertenencia."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .statistics import correlation


@dataclass
class PrePostResult:
    learner_id: str
    pre_score: float
    post_score: float
    gain: float
    pre_model: Optional[str] = None
    post_model: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "learner_id": self.learner_id,
            "pre_score": self.pre_score,
            "post_score": self.post_score,
            "gain": round(self.gain, 3),
            "pre_model": self.pre_model,
            "post_model": self.post_model,
        }


@dataclass
class RetentionResult:
    learner_id: str
    state_at_mastery: str
    state_at_30d: str
    retained: bool
    retest_score: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "learner_id": self.learner_id,
            "state_at_mastery": self.state_at_mastery,
            "state_at_30d": self.state_at_30d,
            "retained": self.retained,
            "retest_score": self.retest_score,
        }


@dataclass
class SurveySummary:
    dimension: str  # valor | expectativa | pertenencia
    responses: List[int] = field(default_factory=list)  # escala 1–5

    @property
    def mean(self) -> float:
        return sum(self.responses) / len(self.responses) if self.responses else 0.0

    @property
    def n(self) -> int:
        return len(self.responses)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dimension": self.dimension,
            "n": self.n,
            "mean": round(self.mean, 2),
            "responses": self.responses,
        }


class PilotStudy:
    """Administra los datos del piloto: pre/post, retención y encuesta."""

    def __init__(self) -> None:
        self.pre_post: List[PrePostResult] = []
        self.retention: List[RetentionResult] = []
        self.surveys: Dict[str, SurveySummary] = {}

    def add_pre_post(
        self,
        learner_id: str,
        pre_score: float,
        post_score: float,
        pre_model: Optional[str] = None,
        post_model: Optional[str] = None,
    ) -> PrePostResult:
        result = PrePostResult(
            learner_id=learner_id,
            pre_score=pre_score,
            post_score=post_score,
            gain=post_score - pre_score,
            pre_model=pre_model,
            post_model=post_model,
        )
        self.pre_post.append(result)
        return result

    def add_retention(
        self,
        learner_id: str,
        state_at_mastery: str,
        state_at_30d: str,
        retest_score: Optional[float] = None,
    ) -> RetentionResult:
        retained = state_at_30d in {"Retenido", "Dominado"}
        result = RetentionResult(
            learner_id=learner_id,
            state_at_mastery=state_at_mastery,
            state_at_30d=state_at_30d,
            retained=retained,
            retest_score=retest_score,
        )
        self.retention.append(result)
        return result

    def add_survey_response(self, dimension: str, response: int) -> None:
        if dimension not in self.surveys:
            self.surveys[dimension] = SurveySummary(dimension=dimension)
        self.surveys[dimension].responses.append(response)

    # --- Agregados ---

    def mean_gain(self) -> float:
        return sum(r.gain for r in self.pre_post) / len(self.pre_post) if self.pre_post else 0.0

    def retention_rate(self) -> float:
        return sum(1 for r in self.retention if r.retained) / len(self.retention) if self.retention else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "n_pre_post": len(self.pre_post),
            "mean_gain": round(self.mean_gain(), 3),
            "n_retention": len(self.retention),
            "retention_rate": round(self.retention_rate(), 3),
            "surveys": {k: v.to_dict() for k, v in self.surveys.items()},
        }
