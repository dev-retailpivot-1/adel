"""Tutor conversacional: andamiaje decreciente, teach-back y misconceptions."""
from .session import TutorSession
from .runtime import TutorRuntime, TutorResult
from .teachback import TeachBackResult, run_teachback
from .misconceptions import MISCONCEPTION_REGISTRY, MisconceptionRegistry

__all__ = [
    "TutorSession",
    "TutorRuntime",
    "TutorResult",
    "TeachBackResult",
    "run_teachback",
    "MISCONCEPTION_REGISTRY",
    "MisconceptionRegistry",
]
