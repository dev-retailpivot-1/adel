"""Definición del caso de simulación (3 actos) y los casos de transferencia.

Las variables críticas y las reglas son deterministas y versionadas. El LLM
redacta diálogo y feedback; el motor valida antes de aplicar cambios.
"""
from __future__ import annotations

from typing import Any, Dict, List

# Variables iniciales del caso
INITIAL_VARIABLES: Dict[str, Any] = {
    "budget": 100.0,        # $M
    "fuel_stock": 100.0,    # unidades globales
    "rocket_risk": 0.35,    # 0–1
    "team_trust": 70.0,     # 0–100
    "production": 0.0,      # toneladas
    "transport_capacity": 20.0,  # toneladas
    "relationships": 0.0,   # -100 a +100 (promedio con otros grupos)
    "mission_day": 0,       # días
    "launch_window": 21,    # días hasta la ventana óptima
}

SIMULATION_CASE: Dict[str, Any] = {
    "id": "sim_asteroid_01",
    "lo_id": "lo_asteroid_01",
    "title": "Minería de asteroide cercano",
    "acts": [
        {
            "act": 1,
            "title": "Preparación",
            "description": "Construcción del cohete y compra de combustible. Hay stock acotado y cohetes que explotan al despegar.",
            "decisions": [
                {
                    "id": "D1.1",
                    "skill_id": "skill_risk_cost",
                    "text": "¿Cuánto invertir en el cohete?",
                    "prediction_prompt": "¿Cómo afectará tu inversión al riesgo de la misión?",
                    "options": [
                        {"key": "A", "text": "Básico (barato, más riesgo)", "effects": {"budget": -20, "rocket_risk": 0.20}, "high_risk": False},
                        {"key": "B", "text": "Avanzado (caro, menos riesgo)", "effects": {"budget": -50, "rocket_risk": -0.15}, "high_risk": True},
                        {"key": "C", "text": "Híbrido", "effects": {"budget": -35, "rocket_risk": 0.05}, "high_risk": False},
                    ],
                },
                {
                    "id": "D1.2",
                    "skill_id": "skill_risk_cost",
                    "text": "¿Cómo compras el combustible?",
                    "prediction_prompt": "¿Qué riesgo estás asumiendo con el proveedor?",
                    "options": [
                        {"key": "A", "text": "Proveedor caro y fiable", "effects": {"budget": -30, "fuel_stock": -10, "rocket_risk": -0.05}, "high_risk": False},
                        {"key": "B", "text": "Barato y riesgoso", "effects": {"budget": -15, "fuel_stock": -10, "rocket_risk": 0.15}, "high_risk": True},
                        {"key": "C", "text": "Dividir el pedido", "effects": {"budget": -22, "fuel_stock": -10, "rocket_risk": 0.05}, "high_risk": False},
                    ],
                },
                {
                    "id": "D1.3",
                    "skill_id": "skill_leadership",
                    "text": "Un cohete de prueba explota. ¿Cómo lideras al equipo?",
                    "prediction_prompt": "¿Qué le hará esta respuesta a la confianza del equipo?",
                    "options": [
                        {"key": "A", "text": "Control autoritario", "effects": {"team_trust": -20, "rocket_risk": 0.05}, "high_risk": False},
                        {"key": "B", "text": "Transparencia y participación", "effects": {"team_trust": 10, "rocket_risk": -0.05}, "high_risk": False},
                        {"key": "C", "text": "Ocultar la magnitud", "effects": {"team_trust": -10, "rocket_risk": 0.10}, "high_risk": True},
                        {"key": "D", "text": "Delegar en el experto senior", "effects": {"team_trust": -5, "rocket_risk": 0.05}, "high_risk": False},
                    ],
                },
                {
                    "id": "D1.4",
                    "skill_id": "skill_orbital_timing",
                    "text": "¿Cuándo lanzas?",
                    "prediction_prompt": "¿Qué consecuencias tendrá tu momento de lanzamiento?",
                    "options": [
                        {"key": "A", "text": "Lanzar ya (ventana subóptima)", "effects": {"rocket_risk": 0.10, "production": 5, "fuel_stock": -5, "mission_day": 0}, "high_risk": True},
                        {"key": "B", "text": "Esperar la ventana óptima", "effects": {"rocket_risk": -0.05, "production": 10, "fuel_stock": -10, "mission_day": 21}, "high_risk": False},
                        {"key": "C", "text": "Lanzar tras otro grupo", "effects": {"rocket_risk": 0.05, "production": 7, "fuel_stock": -7, "mission_day": 10}, "high_risk": False},
                    ],
                },
            ],
        },
        {
            "act": 2,
            "title": "Minería",
            "description": "Operaciones de extracción con problemas de transporte y posibilidades de cooperación.",
            "decisions": [
                {
                    "id": "D2.1",
                    "skill_id": "skill_risk_cost",
                    "text": "¿Cómo repartes el presupuesto restante?",
                    "prediction_prompt": "¿Qué equilibrio estás eligiendo entre extracción, transporte y seguridad?",
                    "options": [
                        {"key": "A", "text": "Priorizar extracción", "effects": {"production": 20, "transport_capacity": 0, "rocket_risk": 0.05}, "high_risk": False},
                        {"key": "B", "text": "Priorizar transporte", "effects": {"production": 5, "transport_capacity": 20, "rocket_risk": -0.05}, "high_risk": False},
                        {"key": "C", "text": "Priorizar seguridad", "effects": {"production": 10, "transport_capacity": 10, "rocket_risk": -0.10}, "high_risk": False},
                    ],
                },
                {
                    "id": "D2.2",
                    "skill_id": "skill_negotiation_cooperation",
                    "text": "¿Te alías para el transporte?",
                    "prediction_prompt": "¿Qué incentivos tiene el otro grupo para cumplir o desviarse?",
                    "options": [
                        {"key": "A", "text": "Negociar con un grupo", "effects": {"transport_capacity": 30, "relationships": 20, "budget": -10}, "high_risk": False},
                        {"key": "B", "text": "Negociar con dos grupos", "effects": {"transport_capacity": 50, "relationships": 30, "budget": -20}, "high_risk": False},
                        {"key": "C", "text": "No aliarse", "effects": {"transport_capacity": 0, "relationships": -10, "budget": 0}, "high_risk": False},
                    ],
                },
                {
                    "id": "D2.3",
                    "skill_id": "skill_negotiation_cooperation",
                    "text": "Un grupo rival intenta extraer en tu zona. ¿Qué haces?",
                    "prediction_prompt": "¿Qué consecuencias tendrá tu respuesta en la relación y en la misión?",
                    "options": [
                        {"key": "A", "text": "Negociar", "effects": {"relationships": 10, "budget": -5}, "high_risk": False},
                        {"key": "B", "text": "Disuadir", "effects": {"relationships": -5, "budget": -10, "team_trust": 5}, "high_risk": True},
                        {"key": "C", "text": "Escalar", "effects": {"relationships": -20, "budget": -15, "team_trust": -10}, "high_risk": True},
                        {"key": "D", "text": "Ignorar", "effects": {"relationships": -10, "budget": 0}, "high_risk": False},
                    ],
                },
                {
                    "id": "D2.4",
                    "skill_id": "skill_negotiation_cooperation",
                    "text": "Se daña el equipo de transporte compartido. ¿Cómo respondes?",
                    "prediction_prompt": "¿Qué hará tu decisión con la alianza?",
                    "options": [
                        {"key": "A", "text": "Repartir los costos", "effects": {"budget": -15, "relationships": 10, "transport_capacity": -5}, "high_risk": False},
                        {"key": "B", "text": "Asumir todo el costo", "effects": {"budget": -25, "relationships": 20, "transport_capacity": 5}, "high_risk": False},
                        {"key": "C", "text": "Abandonar la alianza", "effects": {"budget": -5, "relationships": -30, "transport_capacity": -20}, "high_risk": True},
                    ],
                },
            ],
        },
        {
            "act": 3,
            "title": "Retorno",
            "description": "El cuerpo celeste deja la órbita. Los astronautas que sobrevivieron regresan.",
            "decisions": [
                {
                    "id": "D3.1",
                    "skill_id": "skill_leadership",
                    "text": "Los recursos para el regreso son limitados. ¿Quién regresa primero?",
                    "prediction_prompt": "¿Qué le hará tu criterio a la cohesión del equipo?",
                    "options": [
                        {"key": "A", "text": "Criterio de salud", "effects": {"team_trust": 10, "production": -5}, "high_risk": False},
                        {"key": "B", "text": "Habilidades críticas", "effects": {"team_trust": 5, "production": -3}, "high_risk": False},
                        {"key": "C", "text": "Sorteo", "effects": {"team_trust": -5, "production": -2}, "high_risk": False},
                        {"key": "D", "text": "Héroe que se sacrifica", "effects": {"team_trust": -20, "production": -10}, "high_risk": True},
                    ],
                },
                {
                    "id": "D3.2",
                    "skill_id": "skill_leadership",
                    "text": "¿Cómo manejas las consecuencias de la misión?",
                    "prediction_prompt": "¿Qué consecuencias tendrá tu comunicación?",
                    "options": [
                        {"key": "A", "text": "Comunicación transparente", "effects": {"team_trust": 15, "budget": -5}, "high_risk": False},
                        {"key": "B", "text": "Minimización", "effects": {"team_trust": -10, "budget": 0}, "high_risk": True},
                        {"key": "C", "text": "Compensación", "effects": {"team_trust": 5, "budget": -15}, "high_risk": False},
                    ],
                },
                {
                    "id": "D3.3",
                    "skill_id": "skill_strategic_justification",
                    "text": "Justificación final: escribe o graba tu recomendación (2–3 min).",
                    "prediction_prompt": "¿Qué criterios usaste para tu recomendación final?",
                    "options": [
                        {"key": "A", "text": "Justificación completa", "effects": {}, "high_risk": False},
                        {"key": "B", "text": "Justificación breve", "effects": {}, "high_risk": False},
                    ],
                },
            ],
        },
    ],
}

# Casos de transferencia isomorfos (superficie distinta, estructura profunda equivalente)
TRANSFER_CASES: List[Dict[str, Any]] = [
    {
        "id": "transfer_t1_marte",
        "lo_id": "lo_asteroid_01",
        "title": "Misión a una luna de Marte",
        "surface": "espacial",
        "resource": "oxígeno",
        "skills": [
            "skill_risk_cost",
            "skill_leadership",
            "skill_negotiation_cooperation",
            "skill_orbital_timing",
            "skill_strategic_justification",
        ],
        "description": "3 grupos compiten por extraer hielo de una luna de Marte. El recurso crítico es el oxígeno; la ventana de transferencia es cada 26 meses.",
        "decisions": [
            {"id": "T1.D1", "text": "¿Cuánto invertir en la nave?", "options": ["Básica", "Avanzada", "Híbrida"]},
            {"id": "T1.D2", "text": "¿Cómo compras el oxígeno?", "options": ["Caro y fiable", "Barato y riesgoso", "Dividir"]},
            {"id": "T1.D3", "text": "¿Cómo lideras la crisis de soporte vital?", "options": ["Control", "Transparencia", "Ocultar"]},
        ],
        "equivalence_validated": False,
    },
    {
        "id": "transfer_t2_submarina",
        "lo_id": "lo_asteroid_01",
        "title": "Minería submarina profunda",
        "surface": "terrestre",
        "resource": "diésel",
        "skills": [
            "skill_risk_cost",
            "skill_leadership",
            "skill_negotiation_cooperation",
            "skill_orbital_timing",
            "skill_strategic_justification",
        ],
        "description": "5 empresas compiten por extraer nódulos de manganeso del fondo marino. El recurso crítico es el diésel; los barcos se averían y el stock es acotado.",
        "decisions": [
            {"id": "T2.D1", "text": "¿Cuánto invertir en el barco?", "options": ["Básico", "Avanzado", "Híbrido"]},
            {"id": "T2.D2", "text": "¿Cómo compras el diésel?", "options": ["Caro y fiable", "Barato y riesgoso", "Dividir"]},
            {"id": "T2.D3", "text": "¿Cómo lideras la crisis en el mar?", "options": ["Control", "Transparencia", "Ocultar"]},
        ],
        "equivalence_validated": False,
    },
]
