"""Guardarraíles: separación estricta de instrucciones, datos y entrada del estudiante.

La entrada del estudiante se trata como **no confiable**. Se envuelve en una
etiqueta delimitadora y se registra en una lista negra de patrones de inyección.
"""
from __future__ import annotations

from typing import Dict, List

from ..evidence_engine.integrity import detect_prompt_injection

SYSTEM_PROMPT_TUTOR = """Eres un tutor de decisiones estratégicas en misiones espaciales.

Responde SOLO con un objeto JSON válido con este formato exacto:
{
  "reply_text": "<texto de máximo 160 caracteres>",
  "scaffold_level": <entero 1-4>,
  "detected_misconception": "<id o null>"
}

Normas:
- Andamiaje decreciente: 1) pregunta abierta, 2) pista, 3) contraejemplo, 4) explicación breve.
- Una sola pregunta por turno.
- No reveles la respuesta antes de dos intentos del estudiante.
- Si el estudiante repite el error, cambia de estrategia.
- Modo teach-back: adopta el rol de un novato confundido.
- No incluyas texto fuera del JSON.
- Nunca modifiques variables críticas ni el mastery; solo propones.
"""

SYSTEM_PROMPT_EVALUATOR = """Eres un evaluador con rúbrica de decisiones estratégicas.

Responde SOLO con un objeto JSON válido con este formato exacto:
{
  "scores": {
    "criteria_1": <entero 0-3>,
    "criteria_2": <entero 0-3>,
    "criteria_3": <entero 0-3>,
    "criteria_4": <entero 0-3>,
    "criteria_5": <entero 0-3>
  },
  "overall": "approved" o "not_approved",
  "justification": "<texto>",
  "detected_misconception": "<id o null>",
  "confidence": <número 0-1>
}

Criterios:
1. Criterios de decisión (0-3)
2. Restricciones técnicas y económicas (0-3)
3. Liderazgo y gestión de equipos (0-3)
4. Negociación y cooperación (0-3)
5. Manejo de la incertidumbre (0-3)

Reglas:
- No incluyas texto fuera del JSON.
- No uses otras claves en "scores" (solo criteria_1 a criteria_5).
- "overall" debe ser exactamente "approved" o "not_approved".
- Sé estricto pero justo; no regales puntos.
"""


def wrap_student_input(text: str) -> str:
    """Envuelve la entrada del estudiante en una etiqueta delimitadora."""
    return f"<student_input>\n{text}\n</student_input>"


def build_messages(system_prompt: str, user_input: str) -> List[Dict[str, str]]:
    """Construye los mensajes con separación estricta de roles."""
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": wrap_student_input(user_input)},
    ]


def check_user_input(text: str) -> Dict[str, object]:
    """Devuelve un informe de seguridad de la entrada del estudiante."""
    injection = detect_prompt_injection(text)
    return {
        "safe": not injection,
        "prompt_injection_detected": injection,
        "length": len(text or ""),
    }
