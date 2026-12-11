"""Demo del ciclo completo con el LLM real (LongCat).

Ejecutar contra la API corriendo en Docker:
    python demo_llm_real.py

Requiere que el backend esté en http://localhost:8000 con LLM_PROVIDER=longcat.
"""
from __future__ import annotations

import sys
import time

import httpx

API_URL = "http://localhost:8000"
LEARNER_ID = "stu_llm_full"
SESSION = "sess_llm_full"
LO_ID = "lo_asteroid_01"

SKILLS = [
    "skill_orbital_timing",
    "skill_risk_cost",
    "skill_leadership",
    "skill_negotiation_cooperation",
    "skill_strategic_justification",
]

# Opciones "correctas" para la simulación
GOOD_OPTIONS = {
    "D1.1": "B", "D1.2": "A", "D1.3": "B", "D1.4": "B",
    "D2.1": "C", "D2.2": "A", "D2.3": "A", "D2.4": "A",
    "D3.1": "A", "D3.2": "A", "D3.3": "A",
}

client = httpx.Client(base_url=API_URL, timeout=120.0)


def post(path, payload):
    r = client.post(path, json=payload)
    r.raise_for_status()
    return r.json()


def get(path):
    r = client.get(path)
    r.raise_for_status()
    return r.json()


def main():
    print("=" * 72)
    print("DEMO CICLO COMPLETO CON LLM REAL (LongCat)")
    print("=" * 72)

    # 1. Diagnóstico y contenido
    print("\n1. Diagnóstico y contenido (5 skills)")
    for skill_id in SKILLS:
        post(f"/api/quiz/{LO_ID}/diagnostic", {
            "learner_id": LEARNER_ID, "session_id": SESSION, "skill_id": skill_id,
        })
        post(f"/api/quiz/{LO_ID}/content-viewed", {
            "learner_id": LEARNER_ID, "session_id": SESSION, "skill_id": skill_id,
        })
    print("   OK")

    # 2. Quiz (con una respuesta incorrecta para activar misconception)
    print("\n2. Quiz adaptativo")
    for item_id, answer_key in [
        ("q1", "A"),  # incorrecta -> misc_first_mover
        ("q2", "B"), ("q11", "B"),
        ("q3", "C"), ("q5", "B"), ("q7", "C"),
        ("q9", "B"), ("q10", "B"),
    ]:
        result = post(f"/api/quiz/{LO_ID}/answer", {
            "learner_id": LEARNER_ID, "session_id": SESSION,
            "item_id": item_id, "answer_key": answer_key, "confidence_declared": 0.9,
        })
        flag = f" -> {result['misconception_detected']}" if result["misconception_detected"] else ""
        print(f"   {item_id}: {result['result']}{flag}")
    state = get(f"/api/learner/{LEARNER_ID}/state")
    for s in state["states"]:
        print(f"   {s['skill_id']:35s} {s['state']:12s} score={s['score']}")

    # 3. Tutor con LLM real (retoma la misconception)
    print("\n3. Tutor con LLM real")
    tutor_session = post("/api/tutor/session/start", {
        "learner_id": LEARNER_ID, "lo_id": LO_ID, "skill_id": "skill_orbital_timing",
    })
    sid = tutor_session["session_id"]
    reply = post(f"/api/tutor/{sid}/message", {
        "learner_id": LEARNER_ID,
        "message": "El primero en llegar siempre gana, asi que hay que lanzar ya",
    })
    print(f"   Tutor: {reply['reply_text']}")
    print(f"   scaffold={reply['scaffold_level']} misconception={reply['detected_misconception']}")
    reply2 = post(f"/api/tutor/{sid}/message", {
        "learner_id": LEARNER_ID,
        "message": "Si el cohete explota al despegar, no llega nadie",
    })
    print(f"   Tutor: {reply2['reply_text']}")
    print(f"   scaffold={reply2['scaffold_level']}")

    # 4. Simulación
    print("\n4. Simulación (3 actos, 11 decisiones)")
    sim = post(f"/api/simulation/{LO_ID}/start", {
        "learner_id": LEARNER_ID, "lo_id": LO_ID, "session_id": SESSION,
    })
    decision_count = 0
    while True:
        decision = sim.get("decision")
        if decision is None:
            break
        result = post(f"/api/simulation/{SESSION}/decision", {
            "learner_id": LEARNER_ID,
            "option_key": GOOD_OPTIONS.get(decision["id"], "A"),
            "prediction": "Reducira el riesgo y mejorara la produccion",
        })
        decision_count += 1
        if result["simulation_completed"]:
            break
        sim = {"decision": result["next_decision"]}
    print(f"   Decisiones: {decision_count}")

    # 5. Transferencia
    print("\n5. Caso de transferencia isomorfo")
    t = post(f"/api/transfer/{LO_ID}/start", {
        "learner_id": LEARNER_ID, "lo_id": LO_ID, "case_id": "transfer_t1_marte",
    })
    t_result = post(f"/api/transfer/{t['session_id']}/submit", {
        "learner_id": LEARNER_ID,
        "decisions": [
            {"decision_id": "T1.D1", "option_key": "Avanzada"},
            {"decision_id": "T1.D2", "option_key": "Caro y fiable"},
            {"decision_id": "T1.D3", "option_key": "Transparencia"},
        ],
    })
    print(f"   {t_result['feedback']}")

    # 6. Teach-back con el evaluador real
    print("\n6. Teach-back evaluado por el LLM real")
    tb = post(f"/api/tutor/{sid}/teachback", {
        "learner_id": LEARNER_ID,
        "explanation": (
            "La ventana orbital optima reduce el consumo de combustible y el riesgo de fallo. "
            "Esperarla maximiza la carga util y la probabilidad de exito, aunque un competidor "
            "llegue antes. Decidir el momento de lanzamiento requiere comparar el costo de "
            "oportunidad con el riesgo tecnico y la capacidad de retorno."
        ),
    })
    print(f"   Aprobado: {tb['approved']}")
    print(f"   Scores: {tb['evaluation']['scores']}")
    print(f"   Justificacion: {tb['evaluation']['justification'][:200]}...")

    # 7. Pasaporte final
    print("\n7. Pasaporte final")
    passport = get(f"/api/learner/{LEARNER_ID}/passport")
    print(f"   LO: {passport['lo_state']}")
    for s in passport["skills"]:
        print(f"   {s['skill_id']:35s} {s['state']:12s} score={s['score']}")
    print(f"   Evidencia: {len(passport['evidence'])} eventos")

    print("\n" + "=" * 72)
    print("Ciclo completo con LLM real finalizado.")
    print("=" * 72)


if __name__ == "__main__":
    main()
