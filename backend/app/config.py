"""Configuración central. Los parámetros sensibles viven en .env."""
from __future__ import annotations

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Adaptive Learning System"
    env: str = "dev"

    # Base de datos (PostgreSQL + pgvector)
    database_url: Optional[str] = None

    # LLM (salida JSON estructurada)
    # Proveedor: longcat | openai | anthropic | mock
    llm_provider: str = "mock"
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None

    # Observabilidad
    langfuse_public_key: Optional[str] = None
    langfuse_secret_key: Optional[str] = None

    # Autenticación (JWT en cookie http-only)
    jwt_secret: str = "dev-insecure-secret-change-me"
    jwt_expire_minutes: int = 60 * 24 * 7
    auth_cookie_name: str = "adel_token"
    frontend_url: str = "http://localhost:3000"

    # Correo (SMTP)
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None
    smtp_tls: bool = True


settings = Settings()
