"""Read the public metrics for the exact model loaded by the service."""

import logging
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field

from sentiment_analysis.inference import BaselineModel

logger = logging.getLogger(__name__)
_Score = Annotated[float, Field(strict=True, ge=0, le=1)]


class MetricsArtifact(BaseModel):
    model_version: str
    model_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    accuracy: _Score
    precision: _Score
    recall: _Score
    f1: _Score


def load_model_metrics(path: Path, model: BaselineModel) -> dict[str, float] | None:
    try:
        report = MetricsArtifact.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        logger.warning("Ignoring unreadable or invalid metrics artifact at %s", path)
        return None

    if report.model_version != model.version or report.model_sha256 != model.artifact_sha256:
        logger.warning("Ignoring metrics at %s for a different model artifact", path)
        return None
    return {
        "accuracy": report.accuracy,
        "precision": report.precision,
        "recall": report.recall,
        "f1": report.f1,
    }
