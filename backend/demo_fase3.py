"""Demo de la Fase 3 (puerta de salida): el tutor retoma una misconception
detectada en el quiz y la resuelve o la escala.

Ejecutar: python demo_fase3.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.evidence_engine.ledger import Ledger
from app.evidence_engine.mastery import MasteryParams
from app.llm.wrapper import LLMWrapper, MockLLMClient, TUTOR_OUTPUT_SCHEMA, EVALUATOR_OUTPUT_SCHEMA
from app.quiz.runtime import QuizRuntime
from app.quiz.items import QUIZ_ITEMS
from app.tutor.runtime import TutorRuntime
from app.tutor.teachback import run_teachback


def main() -> None:
    print("=" * 72)
    print("DEMO FASE 3 - El tutor retoma una misconception del quiz")
    print("=" * 72)

    ledger = Ledger()
    quiz = QuizRuntime(QUIZ_ITEMS, ledger, lo_id="lo_asteroid_01")

    # LLM del tutor: respuestas predefinidas para el guion.
    tutor_llm = LLMWrapper(
        MockLLMClient(
            responses=[
                '{"reply_text": "Antes de seguir: ¿qué evidencia tienes de que llegar primero siempre gana?", "scaffold_level": 1, "detected_misconception": "misc_first_mover"}',
                '{"reply_text": "Imagina que el primer cohete explota al despegar. ¿Qué ventaja real queda?", "scaffold_level": 3, "detected_misconception": null}',
                '{"reply_text": "Exacto: la ventana y el riesgo importan más que el orden de salida.", "scaffold_level": 2, "detected_misconception": null}',
            ],
            default='{"reply_text": "Cuéntame más.", "scaffold_level": 1, "detected_misconception": null}',
        ),
        TUTOR_OUTPUT_SCHEMA,
    )
    evaluator_llm = LLMWrapper(
        MockLLMClient(
            default=(
                '{"scores": {"criteria_1": 2, "criteria_2": 3, "criteria_3": 2, "criteria_4": 2, "criteria_5": 2}, '
                '"overall": "approved", "justification": "Explicación correcta.", '
                '"detected_misconception": null, "confidence": 0.8}'
            )
        ),
        EVALUATOR_OUTPUT_SCHEMA,
    )
    tutor = TutorRuntime(tutor_llm, ledger, params=MasteryParams())

    learner_id = "stu_demo"
    session_id = "sess_demo"
    skill_id = "skill_orbital_timing"

    # 1. Diagnóstico y contenido
    quiz.mark_diagnostic_done(learner_id, session_id, skill_id)
    quiz.mark_content_viewed(learner_id, session_id, skill_id)

    # 2. El quiz detecta una misconception
    print("\n1. Quiz: el estudiante responde mal por 'el primero siempre gana'")
    result = quiz.submit(
        learner_id=learner_id,
        session_id=session_id,
        item_id="q1",
        answer_key="A",
        confidence_declared=0.9,
    )
    print(f"   misconception detectada: {result.misconception_detected}")
    print(f"   feedback: {result.feedback}")

    # 3. El tutor inicia sesión y retoma la misconception
    print("\n2. Tutor: inicia sesión y retoma la misconception")
    session = tutor.start_session(learner_id, "lo_asteroid_01", skill_id)
    print(f"   misconceptions activas: {session.active_misconceptions}")
    question = tutor.address_misconception(session, result.misconception_detected)
    print(f"   tutor pregunta: {question}")

    # 4. El estudiante responde (aún con la misconception)
    print("\n3. El estudiante insiste en la misconception")
    r1 = tutor.handle_message(session, "Pero si llegamos primero, nos quedamos con todo")
    print(f"   tutor (nivel {r1.scaffold_level}): {r1.reply_text}")

    # 5. El estudiante empieza a dudar
    print("\n4. El estudiante duda")
    r2 = tutor.handle_message(session, "Bueno, si el cohete explota, no llega nadie")
    print(f"   tutor (nivel {r2.scaffold_level}): {r2.reply_text}")

    # 6. El estudiante resuelve
    print("\n5. El estudiante resuelve la misconception")
    r3 = tutor.handle_message(session, "Entonces la ventana y el riesgo importan más que el orden")
    print(f"   tutor (nivel {r3.scaffold_level}): {r3.reply_text}")

    # 7. Teach-back
    print("\n6. Teach-back: el estudiante le explica a un novato")
    tb = run_teachback(
        tutor,
        session,
        "Que llegues primero no garantiza nada si el cohete falla o la ventana es mala.",
        evaluator_llm,
    )
    print(f"   evaluación: {tb.evaluation['overall']} (aprobado={tb.approved})")
    print(f"   tutor: {tb.reply_text}")

    # 8. Resumen
    print("\n7. Eventos emitidos")
    for entry in ledger.filter(learner_id=learner_id):
        print(f"   - {entry.event_type:22s} {str(entry.evidence_type):20s} {entry.result or ''}")

    print("\n" + "=" * 72)
    print("El tutor retomó la misconception del quiz, aplicó andamiaje")
    print("decreciente y verificó la comprensión con teach-back.")
    print("=" * 72)


if __name__ == "__main__":
    main()
