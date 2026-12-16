from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest

from sentiment_analysis.api.main import create_app
from sentiment_analysis.api.settings import APISettings
from sentiment_analysis.inference import load_model

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@asynccontextmanager
async def api_client(artifact: Path) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(APISettings(model_artifact=artifact))
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client


async def test_health_and_model_listing_when_no_artifact_exists(tmp_path: Path) -> None:
    async with api_client(tmp_path / "missing.joblib") as client:
        health = await client.get("/health")
        models = await client.get("/api/v1/models")
        prediction = await client.post(
            "/api/v1/predict", json={"text": "Great", "model": "baseline"}
        )

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert models.status_code == 200
    assert models.json() == {"models": [{"name": "baseline", "available": False, "version": None}]}
    assert prediction.status_code == 503
    assert prediction.json() == {"detail": "No trained baseline model is available"}


async def test_bad_artifact_keeps_health_available(tmp_path: Path) -> None:
    artifact = tmp_path / "bad.joblib"
    artifact.write_bytes(b"invalid")
    async with api_client(artifact) as client:
        health = await client.get("/health")
        prediction = await client.post("/api/v1/predict", json={"text": "Great"})
    assert health.status_code == 200
    assert prediction.status_code == 503


async def test_unknown_model_returns_404(tmp_path: Path) -> None:
    async with api_client(tmp_path / "missing") as client:
        response = await client.post("/api/v1/predict", json={"text": "Great", "model": "unknown"})
    assert response.status_code == 404


@pytest.mark.parametrize("text", ["", "!!!", "https://example.com", "a" * 10_001])
async def test_invalid_text_returns_422(tmp_path: Path, text: str) -> None:
    async with api_client(tmp_path / "missing") as client:
        response = await client.post("/api/v1/predict", json={"text": text})
    assert response.status_code == 422


async def test_prediction_returns_probabilities_from_fitted_artifact(artifact_path: Path) -> None:
    text = "An excellent enjoyable movie"
    model = load_model(artifact_path)
    expected = dict(
        zip(model.estimator.classes_, model.estimator.predict_proba([text])[0], strict=True)
    )

    async with api_client(artifact_path) as client:
        models = await client.get("/api/v1/models")
        response = await client.post("/api/v1/predict", json={"text": text, "model": "baseline"})

    assert models.json() == {
        "models": [{"name": "baseline", "available": True, "version": "baseline-v1"}]
    }
    assert response.status_code == 200
    prediction = response.json()
    assert prediction["sentiment"] == "positive"
    assert prediction["probabilities"] == pytest.approx(expected)
    assert sum(prediction["probabilities"].values()) == pytest.approx(1.0)
    assert prediction["confidence"] == prediction["probabilities"]["positive"]
    assert prediction["model_version"] == "baseline-v1"
    assert prediction["latency_ms"] >= 0
