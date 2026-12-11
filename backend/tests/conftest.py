"""Configuración de tests: sin SMTP (los correos se registran en el outbox)."""
import os

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""
