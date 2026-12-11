"""Estado de la sesión del tutor conversacional."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import uuid


STRATEGIES = ["socratic", "counterexample", "analogy", "explain"]


@dataclass
class TutorSession:
    learner_id: str
    lo_id: str
    skill_id: Optional[str] = None
    scaffold_level: int = 1  # 1 pregunta abierta, 2 pista, 3 contraejemplo, 4 explicación breve
    attempts_on_current_question: int = 0
    active_misconceptions: List[str] = field(default_factory=list)
    resolved_misconceptions: List[str] = field(default_factory=list)
    strategy: str = "socratic"
    teachback_mode: bool = False
    history: List[Dict[str, Any]] = field(default_factory=list)
    pending_question: Optional[str] = None
    turns: int = 0
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "learner_id": self.learner_id,
            "lo_id": self.lo_id,
            "skill_id": self.skill_id,
            "scaffold_level": self.scaffold_level,
            "attempts_on_current_question": self.attempts_on_current_question,
            "active_misconceptions": self.active_misconceptions,
            "resolved_misconceptions": self.resolved_misconceptions,
            "strategy": self.strategy,
            "teachback_mode": self.teachback_mode,
            "turns": self.turns,
        }
