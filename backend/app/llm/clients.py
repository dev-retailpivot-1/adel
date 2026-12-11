"""Clientes LLM configurables: LongCat, OpenAI y Anthropic (Claude).

Todos implementan la interfaz `LLMClient` (chat con mensajes OpenAI-style).
La selección se hace por configuración (`LLM_PROVIDER`).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx

from .wrapper import LLMClient, MockLLMClient


def build_llm_client(
    provider: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    max_tokens: Optional[int] = None,
) -> LLMClient:
    """Fábrica de clientes LLM según el proveedor configurado."""
    provider = (provider or "mock").lower()
    if provider == "longcat":
        if not api_key:
            raise ValueError("LONGCAT_API_KEY requerido para el proveedor longcat")
        return LongCatClient(api_key, model=model, base_url=base_url, max_tokens=max_tokens)
    if provider == "openai":
        if not api_key:
            raise ValueError("OPENAI_API_KEY requerido para el proveedor openai")
        return OpenAIClient(api_key, model=model, base_url=base_url, max_tokens=max_tokens)
    if provider == "anthropic":
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY requerido para el proveedor anthropic")
        return AnthropicClient(api_key, model=model, base_url=base_url, max_tokens=max_tokens)
    if provider == "mock":
        return MockLLMClient()
    raise ValueError(f"Proveedor LLM no soportado: {provider}")


class _OpenAICompatClient(LLMClient):
    """Cliente para endpoints compatibles con OpenAI (LongCat, OpenAI)."""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
        extra_body: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.extra_body = extra_body or {}

    def chat(self, messages: List[Dict[str, str]]) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        payload.update(self.extra_body)
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=120.0,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


class LongCatClient(_OpenAICompatClient):
    """Cliente LongCat (OpenAI-compatible)."""

    DEFAULT_BASE_URL = "https://api.longcat.chat/openai/v1"
    DEFAULT_MODEL = "LongCat-2.0"

    def __init__(self, api_key: str, model: Optional[str] = None, base_url: Optional[str] = None, max_tokens: Optional[int] = None) -> None:
        super().__init__(
            api_key=api_key,
            model=model or self.DEFAULT_MODEL,
            base_url=base_url or self.DEFAULT_BASE_URL,
            max_tokens=max_tokens or 1024,
            extra_body={"thinking": {"type": "disabled"}},
        )


class OpenAIClient(_OpenAICompatClient):
    """Cliente OpenAI."""

    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    DEFAULT_MODEL = "gpt-4o-mini"

    def __init__(self, api_key: str, model: Optional[str] = None, base_url: Optional[str] = None, max_tokens: Optional[int] = None) -> None:
        super().__init__(
            api_key=api_key,
            model=model or self.DEFAULT_MODEL,
            base_url=base_url or self.DEFAULT_BASE_URL,
            max_tokens=max_tokens or 1024,
        )


class AnthropicClient(LLMClient):
    """Cliente Anthropic (Claude), formato Messages."""

    DEFAULT_BASE_URL = "https://api.anthropic.com"
    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(self, api_key: str, model: Optional[str] = None, base_url: Optional[str] = None, max_tokens: Optional[int] = None) -> None:
        self.api_key = api_key
        self.model = model or self.DEFAULT_MODEL
        self.max_tokens = max_tokens or 1024
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")

    def chat(self, messages: List[Dict[str, str]]) -> str:
        system_parts = [m["content"] for m in messages if m["role"] == "system"]
        user_messages = [m for m in messages if m["role"] != "system"]
        payload: Dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": user_messages,
        }
        if system_parts:
            payload["system"] = "\n".join(system_parts)
        response = httpx.post(
            f"{self.base_url}/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "Authorization": f"Bearer {self.api_key}",
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=120.0,
        )
        response.raise_for_status()
        data = response.json()
        return data["content"][0]["text"]
