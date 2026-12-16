"""Persist and serve the fitted baseline model."""

from dataclasses import dataclass, replace
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from sentiment_analysis.data import LABELS

BASELINE_NAME = "baseline"


class InvalidModelError(ValueError):
    """A model artifact exists but cannot be used by this service."""


@dataclass(frozen=True)
class BaselineModel:
    version: str
    estimator: Pipeline
    artifact_sha256: str | None = None


@dataclass(frozen=True)
class Prediction:
    sentiment: str
    confidence: float
    probabilities: dict[str, float]
    model_version: str
    latency_ms: float


def save_model(model: BaselineModel, path: Path) -> str:
    """Publish the serialized model and return its SHA-256 digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        pending = Path(temp_dir) / path.name
        joblib.dump(model, pending, compress=3)
        with pending.open("rb") as artifact:
            digest = file_digest(artifact, "sha256").hexdigest()
        pending.replace(path)
    return digest


def load_model(path: Path) -> BaselineModel:
    """Load a trusted local joblib artifact and validate its inference contract."""
    try:
        with path.open("rb") as artifact:
            model = joblib.load(artifact)
            artifact.seek(0)
            digest = file_digest(artifact, "sha256").hexdigest()
        if not isinstance(model, BaselineModel) or not isinstance(model.version, str):
            raise ValueError("Invalid baseline artifact metadata")
        if not model.version or not isinstance(model.estimator, Pipeline):
            raise ValueError("Missing baseline version or estimator")
        check_is_fitted(model.estimator)
        if set(model.estimator.classes_) != set(LABELS) or not hasattr(
            model.estimator, "predict_proba"
        ):
            raise ValueError("Estimator must provide binary sentiment probabilities")
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise InvalidModelError(f"Unable to load baseline artifact at {path}") from exc
    return replace(model, artifact_sha256=digest)


def predict(model: BaselineModel, text: str) -> Prediction:
    started = perf_counter()
    scores = model.estimator.predict_proba([text])[0]
    probabilities = {
        str(label): float(score)
        for label, score in zip(model.estimator.classes_, scores, strict=True)
    }
    sentiment = max(probabilities, key=probabilities.__getitem__)
    return Prediction(
        sentiment=sentiment,
        confidence=probabilities[sentiment],
        probabilities=probabilities,
        model_version=model.version,
        latency_ms=(perf_counter() - started) * 1000,
    )
