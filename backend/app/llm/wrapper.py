"""Wrapper LLM con validación de esquema JSON, reintento acotado y fallback seguro.

Regla rectora: el LLM propone; el motor valida. Todo output del LLM usado por
la aplicación pasa por validación de esquema. Si falla, se reintenta acotado y
se degrada a un fallback seguro.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict, List, Optional, Protocol

import jsonschema

from .guardrails import build_messages


class LLMClient(Protocol):
    def chat(self, messages: List[Dict[str, str]]) -> str:
        ...


class MockLLMClient:
    """Cliente simulado para pruebas. Devuelve respuestas predefinidas."""

    def __init__(self, responses: Optional[List[str]] = None, default: Optional[str] = None):
        self.responses = list(responses or [])
        self.default = default or "{}"
        self.calls: List[List[Dict[str, str]]] = []

    def chat(self, messages: List[Dict[str, str]]) -> str:
        self.calls.append(messages)
        if self.responses:
            return self.responses.pop(0)
        return self.default


class LLMWrapper:
    def __init__(
        self,
        client: LLMClient,
        schema: Dict[str, Any],
        *,
        max_retries: int = 2,
        fallback: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> None:
        self.client = client
        self.schema = schema
        self.max_retries = max_retries
        self.fallback = fallback or self._default_fallback

    @staticmethod
    def _default_fallback() -> Dict[str, Any]:
        return {
            "reply_text": "No pude procesar tu respuesta. Inténtalo de nuevo.",
            "scaffold_level": 1,
            "detected_misconception": None,
        }

    @staticmethod
    def _extract_json(text: str) -> Optional[Dict[str, Any]]:
        if not text:
            return None
        # 1) Intentar parsear todo el texto.
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        # 2) Buscar un bloque ```json ... ```.
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        # 3) Buscar el primer objeto JSON equilibrado.
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
        return None

    def _validate(self, data: Dict[str, Any]) -> bool:
        try:
            jsonschema.validate(instance=data, schema=self.schema)
            return True
        except jsonschema.ValidationError:
            return False

    def complete(
        self,
        system_prompt: str,
        user_input: str,
    ) -> Dict[str, Any]:
        """Llama al LLM, valida el esquema y degrada a fallback si falla."""
        messages = build_messages(system_prompt, user_input)
        for _ in range(self.max_retries + 1):
            try:
                raw = self.client.chat(messages)
            except Exception:
                continue
            parsed = self._extract_json(raw)
            if parsed is not None and self._validate(parsed):
                return parsed
        return self.fallback()


# --- Esquemas de salida versionados ---

TUTOR_OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["reply_text", "scaffold_level", "detected_misconception"],
    "properties": {
        "reply_text": {"type": "string", "maxLength": 400},
        "scaffold_level": {"type": "integer", "minimum": 1, "maximum": 4},
        "detected_misconception": {"type": ["string", "null"]},
    },
}

EVALUATOR_OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["scores", "overall", "justification", "detected_misconception", "confidence"],
    "properties": {
        "scores": {
            "type": "object",
            "additionalProperties": False,
            "required": ["criteria_1", "criteria_2", "criteria_3", "criteria_4", "criteria_5"],
            "properties": {
                f"criteria_{i}": {"type": "integer", "minimum": 0, "maximum": 3}
                for i in range(1, 6)
            },
        },
        "overall": {"type": "string", "enum": ["approved", "not_approved"]},
        "justification": {"type": "string"},
        "detected_misconception": {"type": ["string", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}
