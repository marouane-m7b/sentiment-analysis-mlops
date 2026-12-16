"""FastAPI application for baseline sentiment predictions."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from sentiment_analysis.api.metrics import load_model_metrics
from sentiment_analysis.api.schemas import (
    HealthResponse,
    ModelInfo,
    ModelsResponse,
    PredictRequest,
    PredictResponse,
)
from sentiment_analysis.api.settings import APISettings
from sentiment_analysis.inference import (
    BASELINE_NAME,
    BaselineModel,
    InvalidModelError,
    load_model,
    predict,
)

logger = logging.getLogger(__name__)


def create_app(settings: APISettings | None = None) -> FastAPI:
    settings = settings if settings is not None else APISettings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.baseline = None
        application.state.baseline_metrics = None
        try:
            baseline = load_model(settings.model_artifact)
        except FileNotFoundError:
            logger.info("No baseline artifact found at %s", settings.model_artifact)
        except InvalidModelError:
            logger.exception("Baseline artifact could not be loaded")
        else:
            application.state.baseline = baseline
            application.state.baseline_metrics = load_model_metrics(
                settings.metrics_artifact, baseline
            )
        yield

    application = FastAPI(title="Sentiment Analysis API", version="0.1.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @application.get("/health")
    def health() -> HealthResponse:
        return HealthResponse()

    @application.get("/api/v1/models", response_model_exclude_unset=True)
    def models(request: Request) -> ModelsResponse:
        baseline: BaselineModel | None = request.app.state.baseline
        metrics: dict[str, float] | None = request.app.state.baseline_metrics
        info = ModelInfo(
            name=BASELINE_NAME,
            version=baseline.version if baseline else None,
            available=baseline is not None,
        )
        if metrics is not None:
            info.metrics = metrics
        return ModelsResponse(models=[info])

    @application.post("/api/v1/predict", responses={404: {}, 503: {}})
    def predict_sentiment(payload: PredictRequest, request: Request) -> PredictResponse:
        if payload.model != BASELINE_NAME:
            raise HTTPException(status_code=404, detail="Unknown model")
        baseline: BaselineModel | None = request.app.state.baseline
        if baseline is None:
            raise HTTPException(status_code=503, detail="No trained baseline model is available")
        return PredictResponse.model_validate(asdict(predict(baseline, payload.text)))

    return application


app = create_app()
