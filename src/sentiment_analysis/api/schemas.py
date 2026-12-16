"""Request and response schemas for the HTTP service."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from sentiment_analysis.inference import BASELINE_NAME
from sentiment_analysis.preprocessing import normalize_text, tokenize_words

Probability = Annotated[float, Field(ge=0, le=1)]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ModelInfo(BaseModel):
    name: str
    version: str | None
    available: bool
    metrics: dict[str, Probability] | None = None


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


class PredictRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: Annotated[str, Field(min_length=1, max_length=10_000)]
    model: Annotated[str, Field(min_length=1)] = BASELINE_NAME

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not tokenize_words(normalize_text(value)):
            raise ValueError("Text must contain at least one word or number")
        return value


class SentimentProbabilities(BaseModel):
    positive: Probability
    negative: Probability


class PredictResponse(BaseModel):
    sentiment: Literal["positive", "negative"]
    confidence: Probability
    probabilities: SentimentProbabilities
    model_version: str
    latency_ms: Annotated[float, Field(ge=0)]
