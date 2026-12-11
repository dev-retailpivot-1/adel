"""Runtime del tutor conversacional.

Reglas:
- Andamiaje decreciente: 1 pregunta abierta, 2 pista, 3 contraejemplo, 4 explicación breve.
- Una sola pregunta por turno.
- No revela la respuesta antes de dos intentos del estudiante.
- Si el estudiante repite el error, cambia de estrategia.
- El LLM propone; el runtime valida (scaffold_level, una pregunta, misconception registrada).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..evidence_engine.ledger import EvidenceEntry, Ledger
from ..evidence_engine.mastery import MasteryParams, determine_state
from ..llm.wrapper import LLMWrapper, TUTOR_OUTPUT_SCHEMA
from ..llm.guardrails import SYSTEM_PROMPT_TUTOR, check_user_input
from .misconceptions import MisconceptionRegistry
from .session import TutorSession


@dataclass
class TutorResult:
    reply_text: str
    scaffold_level: int
    detected_misconception: Optional[str]
    state_changed: bool
    session_state: Dict[str, Any]
    event_ids: List[str]
    integrity_flag: Optional[str] = None


class TutorRuntime:
    def __init__(
        self,
        llm_wrapper: LLMWrapper,
        ledger: Ledger,
        misconception_registry: Optional[MisconceptionRegistry] = None,
        params: Optional[MasteryParams] = None,
    ) -> None:
        self.llm = llm_wrapper
        self.ledger = ledger
        self.registry = misconception_registry or MisconceptionRegistry()
        self.params = params or MasteryParams()
        self.sessions: Dict[str, TutorSession] = {}

    # --- Sesiones ---

    def start_session(
        self,
        learner_id: str,
        lo_id: str,
        skill_id: Optional[str] = None,
    ) -> TutorSession:
        session = TutorSession(learner_id=learner_id, lo_id=lo_id, skill_id=skill_id)
        # Carga las misconceptions activas desde el ledger.
        entries = self.ledger.filter(learner_id=learner_id)
        active = []
        for e in entries:
            if e.event_type == "misconception_detected" and e.context:
                mid = e.context.get("misconception_id")
                if mid and mid not in active:
                    active.append(mid)
        session.active_misconceptions = active
        self.sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[TutorSession]:
        return self.sessions.get(session_id)

    # --- Lógica de andamiaje ---

    def _decide_scaffold_level(
        self,
        session: TutorSession,
        llm_level: int,
        student_message: str,
        preexisting_misconceptions: set,
    ) -> int:
        # No revelar la respuesta antes de dos intentos.
        if session.attempts_on_current_question < 2:
            llm_level = min(llm_level, 3)
        # Si el estudiante repite una misconception ya activa, cambia de estrategia.
        detected = self.registry.detect_in_text(student_message)
        if preexisting_misconceptions and any(
            m in detected for m in preexisting_misconceptions
        ):
            session.strategy = self._next_strategy(session.strategy)
        return max(1, min(4, llm_level))

    @staticmethod
    def _next_strategy(current: str) -> str:
        order = ["socratic", "counterexample", "analogy", "explain"]
        try:
            idx = order.index(current)
        except ValueError:
            idx = 0
        return order[(idx + 1) % len(order)]

    def _enforce_one_question(self, text: str) -> str:
        """Deja solo la primera pregunta del texto (una pregunta por turno)."""
        # Heurística simple: recorta después del primer signo de interrogación.
        if "?" in text:
            first = text.find("?")
            return text[: first + 1].strip()
        if "¿" in text:
            first = text.find("?")
            if first != -1:
                return text[: first + 1].strip()
        return text.strip()

    # --- Construcción del prompt ---

    def _build_user_prompt(self, session: TutorSession, student_message: str) -> str:
        misconceptions = [
            f"- {mid}: {self.registry.get(mid).name}"
            for mid in session.active_misconceptions
            if self.registry.get(mid)
        ]
        misconception_block = "\n".join(misconceptions) if misconceptions else "- (ninguna activa)"
        history_block = "\n".join(
            f"{h['role']}: {h['content']}" for h in session.history[-6:]
        ) or "(sin historial)"
        return f"""<learner_state>
skill_actual: {session.skill_id or 'no definida'}
misconceptions_activas:
{misconception_block}
estrategia: {session.strategy}
nivel_andamiaje_objetivo: {session.scaffold_level}
</learner_state>

<historial>
{history_block}
</historial>

<student_message>
{student_message}
</student_message>"""

    # --- Procesamiento del mensaje ---

    def handle_message(
        self,
        session: TutorSession,
        student_message: str,
    ) -> TutorResult:
        event_ids: List[str] = []
        integrity_flag: Optional[str] = None

        # 1. Guardarraíl de entrada.
        safety = check_user_input(student_message)
        if not safety["safe"]:
            return TutorResult(
                reply_text="No puedo responder a esa instrucción. Cuéntame qué decisión estás evaluando.",
                scaffold_level=session.scaffold_level,
                detected_misconception=None,
                state_changed=False,
                session_state=session.to_dict(),
                event_ids=[],
                integrity_flag="prompt_injection",
            )

        # 2. Detección de misconceptions (palabras clave + estado previo).
        preexisting_misconceptions = set(session.active_misconceptions)
        detected = self.registry.detect_in_text(student_message)
        new_misconception: Optional[str] = None
        for mid in detected:
            if mid not in session.active_misconceptions:
                session.active_misconceptions.append(mid)
                new_misconception = mid

        # 3. Actualizar intentos (heurística: el LLM decide, el runtime registra).
        session.attempts_on_current_question += 1

        # 4. LLM propone.
        user_prompt = self._build_user_prompt(session, student_message)
        output = self.llm.complete(SYSTEM_PROMPT_TUTOR, user_prompt)

        # 5. Validar la misconception propuesta.
        llm_misconception = self.registry.validate(output.get("detected_misconception"))
        if llm_misconception and llm_misconception not in session.active_misconceptions:
            session.active_misconceptions.append(llm_misconception)
            new_misconception = llm_misconception

        # 6. Validar el nivel de andamiaje.
        raw_level = output.get("scaffold_level", session.scaffold_level)
        try:
            raw_level = int(raw_level)
        except (TypeError, ValueError):
            raw_level = session.scaffold_level
        session.scaffold_level = self._decide_scaffold_level(
            session, raw_level, student_message, preexisting_misconceptions
        )

        # 7. Aplicar "una sola pregunta por turno".
        reply = self._enforce_one_question(output.get("reply_text", ""))

        # 8. Registrar eventos.
        entry = EvidenceEntry(
            event_type="tutor_message_processed",
            learner_id=session.learner_id,
            lo_id=session.lo_id,
            skill_id=session.skill_id or "unknown",
            source="tutor",
            session_id=session.session_id,
            timestamp=datetime.now(timezone.utc),
            evidence_type=None,
            result=None,
            context={
                "scaffold_level": session.scaffold_level,
                "strategy": session.strategy,
                "detected_misconception": new_misconception,
                "student_message": student_message[:200],
            },
        )
        self.ledger.append(entry)
        event_ids.append(entry.event_id)

        if new_misconception:
            misc_entry = EvidenceEntry(
                event_type="misconception_detected",
                learner_id=session.learner_id,
                lo_id=session.lo_id,
                skill_id=self.registry.get(new_misconception).skill_id,
                source="tutor",
                session_id=session.session_id,
                timestamp=datetime.now(timezone.utc),
                evidence_type=None,
                result=None,
                context={"misconception_id": new_misconception},
            )
            self.ledger.append(misc_entry)
            event_ids.append(misc_entry.event_id)

        # 9. Actualizar historial y turno.
        session.history.append({"role": "student", "content": student_message})
        session.history.append({"role": "tutor", "content": reply})
        session.pending_question = reply
        session.turns += 1

        return TutorResult(
            reply_text=reply,
            scaffold_level=session.scaffold_level,
            detected_misconception=new_misconception,
            state_changed=new_misconception is not None,
            session_state=session.to_dict(),
            event_ids=event_ids,
            integrity_flag=integrity_flag,
        )

    # --- Integración con el quiz ---

    def address_misconception(self, session: TutorSession, misconception_id: str) -> Optional[str]:
        """Devuelve una pregunta socrática para abordar una misconception detectada en el quiz."""
        misc = self.registry.get(misconception_id)
        if not misc:
            return None
        if misconception_id not in session.active_misconceptions:
            session.active_misconceptions.append(misconception_id)
        prompts = {
            "socratic": f"Antes de seguir: ¿qué evidencia tienes sobre {misc.name.lower()}?",
            "counterexample": f"Imagina un caso donde {misc.name.lower()} no se cumple. ¿Qué cambiaría en tu decisión?",
            "analogy": f"Piensa en una situación análoga a {misc.name.lower()}. ¿Qué pasó allí?",
            "explain": f"Explicaré brevemente por qué '{misc.name}' es una trampa común. ¿Quieres que siga?",
        }
        return prompts.get(session.strategy, prompts["socratic"])
