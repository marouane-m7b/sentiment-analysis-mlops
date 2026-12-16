import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from sentiment_analysis.api.main import create_app
from sentiment_analysis.api.settings import APISettings
from sentiment_analysis.inference import load_model

pytestmark = pytest.mark.anyio
VITE_ORIGIN = "http://localhost:5173"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@asynccontextmanager
async def api_client(
    artifact: Path, metrics: Path | None = None
) -> AsyncIterator[httpx.AsyncClient]:
    settings = APISettings(
        model_artifact=artifact,
        metrics_artifact=metrics if metrics is not None else artifact.with_name("no-metrics.json"),
    )
    app = create_app(settings)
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
        "models": [{"name": "baseline", "available": True, "version": model.version}]
    }
    assert response.status_code == 200
    prediction = response.json()
    assert prediction["sentiment"] == "positive"
    assert prediction["probabilities"] == pytest.approx(expected)
    assert sum(prediction["probabilities"].values()) == pytest.approx(1.0)
    assert prediction["confidence"] == prediction["probabilities"]["positive"]
    assert prediction["model_version"] == model.version
    assert prediction["latency_ms"] >= 0


async def test_models_expose_real_metrics_only_for_loaded_artifact(artifact_path: Path) -> None:
    metrics = artifact_path.with_name("metrics.json")
    report = json.loads(metrics.read_text(encoding="utf-8"))
    async with api_client(artifact_path, metrics) as client:
        available = (await client.get("/api/v1/models")).json()["models"][0]
    async with api_client(artifact_path.with_name("missing.joblib"), metrics) as client:
        unavailable = (await client.get("/api/v1/models")).json()["models"][0]

    assert available == {
        "name": "baseline",
        "version": report["model_version"],
        "available": True,
        "metrics": {key: report[key] for key in ("accuracy", "precision", "recall", "f1")},
    }
    assert unavailable == {"name": "baseline", "version": None, "available": False}


async def test_models_omit_metrics_when_report_is_missing(artifact_path: Path) -> None:
    async with api_client(artifact_path) as client:
        response = await client.get("/api/v1/models")

    assert response.status_code == 200
    model = response.json()["models"][0]
    assert model["available"]
    assert "metrics" not in model


@pytest.mark.parametrize(
    "patch",
    [
        None,
        {"accuracy": 1.1},
        {"precision": "0.9"},
        {"f1": float("nan")},
        {"model_sha256": "0" * 64},
    ],
)
async def test_models_ignore_invalid_or_stale_reports(
    artifact_path: Path, patch: dict[str, str | float] | None
) -> None:
    valid = json.loads(artifact_path.with_name("metrics.json").read_text(encoding="utf-8"))
    metrics = artifact_path.with_name("invalid-metrics.json")
    metrics.write_text("invalid JSON" if patch is None else json.dumps(valid | patch))
    async with api_client(artifact_path, metrics) as client:
        response = await client.get("/api/v1/models")

    assert response.status_code == 200
    model = response.json()["models"][0]
    assert model["available"]
    assert "metrics" not in model


async def test_vite_origin_can_read_models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SENTIMENT_CORS_ALLOWED_ORIGINS", raising=False)
    async with api_client(tmp_path / "missing") as client:
        response = await client.get("/api/v1/models", headers={"Origin": VITE_ORIGIN})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == VITE_ORIGIN
    assert response.headers["vary"] == "Origin"


async def test_prediction_cors_preflight(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SENTIMENT_CORS_ALLOWED_ORIGINS", raising=False)
    async with api_client(tmp_path / "missing") as client:
        response = await client.options(
            "/api/v1/predict",
            headers={
                "Origin": VITE_ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == VITE_ORIGIN
    assert "POST" in response.headers["access-control-allow-methods"].split(", ")
    assert "content-type" in response.headers["access-control-allow-headers"].lower().split(", ")


async def test_env_allowlist_replaces_default_and_denies_unapproved_origins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    frontend = "https://frontend.example"
    monkeypatch.setenv("SENTIMENT_CORS_ALLOWED_ORIGINS", '["https://frontend.example"]')
    async with api_client(tmp_path / "missing") as client:
        approved = await client.get("/health", headers={"Origin": frontend})
        unapproved = await client.get("/health", headers={"Origin": VITE_ORIGIN})
        preflight = await client.options(
            "/api/v1/predict",
            headers={
                "Origin": "https://unapproved.example",
                "Access-Control-Request-Method": "POST",
            },
        )

    assert approved.headers["access-control-allow-origin"] == frontend
    assert unapproved.status_code == 200
    assert "access-control-allow-origin" not in unapproved.headers
    assert preflight.status_code == 400
    assert "access-control-allow-origin" not in preflight.headers


def test_wildcard_origins_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SENTIMENT_CORS_ALLOWED_ORIGINS", '["*"]')
    with pytest.raises(ValidationError, match="explicit CORS origins"):
        APISettings()
