"""Environment-backed application configuration."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded without embedding credentials in source."""

    fast_model: str = os.getenv("FAST_MODEL", "gemini-2.5-flash")
    reasoning_model: str = os.getenv("REASONING_MODEL", "gemini-2.5-pro")
    database_path: str = os.getenv("DATABASE_PATH", "data/incidents.db")
    max_history_messages: int = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))
    otlp_endpoint: str | None = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")


settings = Settings()
