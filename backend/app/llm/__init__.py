"""Wrapper LLM con validación de esquema JSON y guardarraíles."""
from .wrapper import LLMWrapper, LLMClient, MockLLMClient
from .guardrails import build_messages, SYSTEM_PROMPT_TUTOR, wrap_student_input

__all__ = [
    "LLMWrapper",
    "LLMClient",
    "MockLLMClient",
    "build_messages",
    "SYSTEM_PROMPT_TUTOR",
    "wrap_student_input",
]
