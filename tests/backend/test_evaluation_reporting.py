import json
import runpy
import struct
from copy import deepcopy
from pathlib import Path

import pytest

from sentiment_analysis.evaluation import evaluate

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "evaluate_imdb.py"
REPORTING = runpy.run_path(str(SCRIPT))
ACTUAL = ["negative", "negative", "negative", "negative", "positive", "positive"]
PREDICTED = ["negative", "negative", "positive", "positive", "negative", "positive"]
TEXTS = [
    "An unremarkable synthetic sample.",
    "A slow synthetic scene.",
    "Fictional praise, but a weak story.",
    "Synthetic details, but the scene dragged.",
    "I wasn't bored in this imagined scene.",
    "A delightful synthetic finish.",
]
CONFIDENCES = [0.8, 0.7, 0.9, 0.6, 0.55, 0.85]


def test_errors_sum_to_support_and_cue_groups() -> None:
    result = REPORTING["analyze_errors"](ACTUAL, PREDICTED, TEXTS, CONFIDENCES)

    assert result["counts"] == {
        "true_negative": 2,
        "false_positive": 2,
        "false_negative": 1,
        "true_positive": 1,
    }
    assert sum(result["counts"].values()) == result["evaluated_samples"] == 6
    assert result["misclassifications"] == 3
    assert result["error_rate"] == pytest.approx(0.5)
    contrast = result["lexical_audit"]["by_cue_and_actual_class"]["contrast"]["negative"]
    assert contrast["present"] == {"samples": 2, "errors": 2, "error_rate": 1.0}
    assert contrast["absent"] == {"samples": 2, "errors": 0, "error_rate": 0.0}
    examples = result["lexical_audit"]["examples"]
    assert {item["test_row_1_based"] for item in examples} == {4, 5}
    assert all(text not in json.dumps(result) for text in TEXTS)


@pytest.mark.parametrize("field", ["accuracy", "confusion_matrix", "per_class"])
def test_rejects_reference_discrepancies(field: str) -> None:
    metrics = evaluate(ACTUAL, PREDICTED)
    reference = deepcopy(metrics)
    REPORTING["verify_reference"](metrics, reference)

    if field == "confusion_matrix":
        reference["confusion_matrix"][0][0] += 1
    elif field == "per_class":
        reference["per_class"]["negative"]["support"] += 1
    else:
        reference["accuracy"] += 0.01
    with pytest.raises(ValueError, match="differs"):
        REPORTING["verify_reference"](metrics, reference)


def test_bundle_reports_metrics_and_writes_high_resolution_png(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    metrics = evaluate(ACTUAL, PREDICTED)
    errors = REPORTING["analyze_errors"](ACTUAL, PREDICTED, TEXTS, CONFIDENCES)
    baseline = tmp_path / "baseline-metrics.json"
    baseline.write_bytes(b"existing reference")
    provenance = {"model_version": "fixture", "model_sha256": "fixture-hash"}

    REPORTING["write_reports"](tmp_path, ACTUAL, PREDICTED, metrics, errors, provenance)

    data = json.loads((tmp_path / "classification-report.json").read_bytes())
    assert data["confusion_matrix"] == [[2, 2], [1, 1]]
    scores = data["classification"]
    assert scores["accuracy"] == pytest.approx(0.5)
    assert scores["negative"]["f1-score"] == pytest.approx(4 / 7)
    assert scores["positive"]["f1-score"] == pytest.approx(0.4)
    assert scores["macro avg"]["precision"] == pytest.approx(0.5)
    assert scores["weighted avg"]["precision"] == pytest.approx(5 / 9)
    assert scores["negative"]["support"] + scores["positive"]["support"] == 6
    assert "weighted avg" in (tmp_path / "classification-report.txt").read_text(encoding="utf-8")
    parsed_errors = json.loads((tmp_path / "error-analysis.json").read_bytes())
    assert parsed_errors["misclassifications"] == 3
    png = (tmp_path / "confusion-matrix.png").read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack(">II", png[16:24])
    assert width >= 2400 and height >= 2000
    assert baseline.read_bytes() == b"existing reference"

    with pytest.raises(FileExistsError, match="already exists"):
        REPORTING["write_reports"](tmp_path, ACTUAL, PREDICTED, metrics, errors, provenance)
    assert baseline.read_bytes() == b"existing reference"
