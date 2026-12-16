"""Runtime settings for the HTTP service."""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseSettings):
    """Set SENTIMENT_CORS_ALLOWED_ORIGINS to a JSON array of exact frontend origins.

    The array replaces the Vite default. Include the scheme and any non-default port,
    and omit trailing slashes. An empty array disables cross-origin access.
    """

    model_config = SettingsConfigDict(env_prefix="SENTIMENT_")

    model_artifact: Path = Path("models/baseline.joblib")
    metrics_artifact: Path = Path("reports/baseline-metrics.json")
    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    @field_validator("cors_allowed_origins")
    @classmethod
    def require_explicit_origins(cls, origins: list[str]) -> list[str]:
        if "*" in origins:
            raise ValueError("Configure explicit CORS origins instead of a wildcard")
        return origins
