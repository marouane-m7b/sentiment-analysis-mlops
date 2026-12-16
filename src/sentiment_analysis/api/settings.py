"""Runtime settings for the HTTP service."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SENTIMENT_")

    model_artifact: Path = Path("models/baseline.joblib")
