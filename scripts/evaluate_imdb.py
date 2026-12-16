"""Reproduce the saved IMDb baseline scores and write derived reports.

Run from the repository root:
uv run --locked --no-sync --with matplotlib==3.11.2 python scripts/evaluate_imdb.py
"""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from hashlib import file_digest
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from sklearn.metrics import classification_report

from sentiment_analysis.config import TrainingPaths, load_config
from sentiment_analysis.data import LABELS, OFFICIAL_SPLITS, load_dataset
from sentiment_analysis.evaluation import EvaluationMetrics, evaluate
from sentiment_analysis.inference import load_model
from sentiment_analysis.preprocessing import normalize_text, tokenize_words

OUTPUT_NAMES = (
    "classification-report.json",
    "classification-report.txt",
    "confusion-matrix.png",
    "error-analysis.json",
)
SCORE_NAMES = ("accuracy", "precision", "recall", "f1")
CUES = {
    "negation": frozenset({"not", "no", "never", "neither", "nor", "cannot"}),
    "contrast": frozenset({"but", "however", "although", "though", "whereas", "despite", "yet"}),
}


def verify_inputs(paths: TrainingPaths) -> dict[str, str]:
    """Hash the three local inputs and refuse to evaluate unlocked artifacts."""
    stages = yaml.safe_load(Path("dvc.lock").read_bytes())["stages"]
    outputs = {
        Path(item["path"]).resolve(): item for stage in stages.values() for item in stage["outs"]
    }
    hashes = {}
    for name, path in (
        ("dataset", paths.dataset),
        ("model", paths.model),
        ("metrics", paths.metrics),
    ):
        if not path.is_file():
            if name == "dataset":
                help_text = "Prepare it from a local verified Stanford archive after approval."
            else:
                help_text = "Recover the artifact using the scoped DVC pull in docs/dataset.md."
            raise FileNotFoundError(f"Missing {name}: {path}. {help_text}")
        locked = outputs.get(path.resolve())
        with path.open("rb") as source:
            md5 = file_digest(source, "md5").hexdigest()
            source.seek(0)
            hashes[name] = file_digest(source, "sha256").hexdigest()
        if locked is None or locked["md5"] != md5 or locked["size"] != path.stat().st_size:
            raise ValueError(f"{name} does not match dvc.lock: {path}")
    return hashes


def verify_reference(metrics: EvaluationMetrics, reference: dict) -> None:
    """Compare numerical scores at full precision and counts exactly."""
    for field in ("labels", "confusion_matrix"):
        if metrics[field] != reference[field]:
            raise ValueError(f"Recomputed {field} differs from the verified report.")
    for field in SCORE_NAMES:
        if not isclose(metrics[field], reference[field], abs_tol=1e-12, rel_tol=0):
            raise ValueError(f"Recomputed {field} differs from the verified report.")
    for label in LABELS:
        actual, saved = metrics["per_class"][label], reference["per_class"][label]
        if actual["support"] != saved["support"]:
            raise ValueError(f"Recomputed {label} support differs from the verified report.")
        for field in SCORE_NAMES[1:]:
            if not isclose(actual[field], saved[field], abs_tol=1e-12, rel_tol=0):
                raise ValueError(f"Recomputed {label} {field} differs from the verified report.")


def observed_cues(text: str) -> dict[str, list[str]]:
    """Identify lexical markers without classifying the review's meaning."""
    tokens = set(tokenize_words(normalize_text(text)))
    return {
        "negation": sorted(
            tokens & CUES["negation"] | {word for word in tokens if word.endswith("n't")}
        ),
        "contrast": sorted(tokens & CUES["contrast"]),
    }


def rate(errors: int, total: int) -> float | None:
    return errors / total if total else None


def analyze_errors(
    expected: Sequence[str],
    predicted: Sequence[str],
    texts: Sequence[str],
    confidences: Sequence[float],
) -> dict:
    pairs: Counter[tuple[str, str]] = Counter()
    cue_counts: Counter[tuple[str, str, bool, bool]] = Counter()
    examples = {}
    for row, (actual, prediction, review, confidence) in enumerate(
        zip(expected, predicted, texts, confidences, strict=True), start=1
    ):
        pairs[actual, prediction] += 1
        wrong = actual != prediction
        for cue, markers in observed_cues(review).items():
            cue_counts[cue, actual, bool(markers), wrong] += 1
            if wrong and markers:
                key = (actual, cue)
                existing = examples.get(key)
                if existing is None or confidence < existing["predicted_probability"]:
                    examples[key] = {
                        "test_row_1_based": row,
                        "actual_label": actual,
                        "predicted_label": prediction,
                        "predicted_probability": confidence,
                        "cue": cue,
                        "observed_markers": markers,
                        "hypothesis": {
                            "negation": "A negator may qualify a nearby sentiment-bearing phrase.",
                            "contrast": "A connective may link clauses with different polarity.",
                        }[cue],
                    }

    tn, fp = pairs["negative", "negative"], pairs["negative", "positive"]
    fn, tp = pairs["positive", "negative"], pairs["positive", "positive"]
    by_cue = {}
    for cue in CUES:
        by_cue[cue] = {}
        for label in LABELS:
            groups = {}
            for present in (True, False):
                errors = cue_counts[cue, label, present, True]
                total = errors + cue_counts[cue, label, present, False]
                groups["present" if present else "absent"] = {
                    "samples": total,
                    "errors": errors,
                    "error_rate": rate(errors, total),
                }
            by_cue[cue][label] = groups

    return {
        "evaluated_samples": len(expected),
        "counts": {
            "true_negative": tn,
            "false_positive": fp,
            "false_negative": fn,
            "true_positive": tp,
        },
        "misclassifications": fp + fn,
        "error_rate": rate(fp + fn, len(expected)),
        "by_actual_class": {
            "negative": {"support": tn + fp, "errors": fp, "error_rate": rate(fp, tn + fp)},
            "positive": {"support": tp + fn, "errors": fn, "error_rate": rate(fn, tp + fn)},
        },
        "observations": [
            f"The model predicted positive for {fp:,} negative reviews and negative for "
            f"{fn:,} positive reviews.",
            "Cue rates are compared within each actual class. A review can contain both cues.",
        ],
        "lexical_audit": {
            "rules": {
                "negation": {"tokens": sorted(CUES["negation"]), "suffix": "n't"},
                "contrast": {"tokens": sorted(CUES["contrast"])},
            },
            "by_cue_and_actual_class": by_cue,
            "example_selection": "Lowest winning probability for each actual label and cue among "
            "misclassifications, with ties broken by first occurrence. Row numbers refer to the "
            "test split in CSV order, starting at 1. No review passages are included.",
            "examples": list(examples.values()),
            "limitations": "Cues are token matches, not annotations of negation scope, mixed "
            "sentiment or sarcasm. The example hypotheses are unverified and "
            "these comparisons do not establish causality.",
        },
    }


def plot_confusion_matrix(metrics: EvaluationMetrics, path: Path) -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    matrix = metrics["confusion_matrix"]
    labels = [label.capitalize() for label in metrics["labels"]]
    peak = max(max(row) for row in matrix)
    fig = Figure(figsize=(6.4, 5), layout="constrained", facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=peak, interpolation="nearest")
    fig.suptitle("IMDb baseline confusion matrix", fontsize=16, weight="bold", color="#0f2940")
    ax.set_title(f"Official test split · {sum(map(sum, matrix)):,} reviews", fontsize=10, pad=12)
    ax.set_xticks(range(len(labels)), labels=labels, fontsize=11)
    ax.set_yticks(range(len(labels)), labels=labels, fontsize=11)
    ax.set_xlabel("Predicted sentiment", fontsize=11, labelpad=10)
    ax.set_ylabel("Actual sentiment", fontsize=11, labelpad=10)
    ax.tick_params(length=0, pad=5)
    for row_index, row in enumerate(matrix):
        for col_index, count in enumerate(row):
            color = "white" if count > peak * 0.6 else "#0f2940"
            ax.text(
                col_index,
                row_index - 0.06,
                f"{count:,}",
                ha="center",
                va="center",
                fontsize=18,
                weight="bold",
                color=color,
            )
            if sum(row):
                ax.text(
                    col_index,
                    row_index + 0.13,
                    f"{count / sum(row):.1%} of actual class",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color=color,
                )
    fig.colorbar(image, ax=ax, shrink=0.8, pad=0.04, label="Reviews")
    fig.savefig(path, dpi=450, format="png")


def write_reports(
    directory: Path,
    actual: Sequence[str],
    predicted: Sequence[str],
    metrics: EvaluationMetrics,
    analysis: dict,
    provenance: dict[str, str],
) -> None:
    contents = classification_report(
        actual, predicted, labels=LABELS, output_dict=True, zero_division=0
    )
    if not isclose(contents["accuracy"], metrics["accuracy"], abs_tol=1e-12, rel_tol=0):
        raise ValueError("Classification report accuracy differs from the recomputed accuracy.")
    for label in LABELS:
        score = contents[label]
        for report_field, key in (
            ("precision", "precision"),
            ("recall", "recall"),
            ("f1-score", "f1"),
        ):
            if not isclose(score[report_field], metrics["per_class"][label][key], abs_tol=1e-12):
                raise ValueError(f"Classification report {report_field} differs for {label}.")
        if score["support"] != metrics["per_class"][label]["support"]:
            raise ValueError(f"Classification report support differs for {label}.")
    if sum(map(sum, metrics["confusion_matrix"])) != len(actual):
        raise ValueError("Confusion matrix total differs from the test size.")
    if sum(analysis["counts"].values()) != len(actual):
        raise ValueError("Error-analysis counts differ from the test size.")
    counts = analysis["counts"]
    independent_matrix = [
        [counts["true_negative"], counts["false_positive"]],
        [counts["false_negative"], counts["true_positive"]],
    ]
    if independent_matrix != metrics["confusion_matrix"]:
        raise ValueError("Error-analysis counts differ from the recomputed confusion matrix.")
    text = classification_report(actual, predicted, labels=LABELS, digits=4, zero_division=0)
    for name in OUTPUT_NAMES:
        path = directory / name
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Report already exists: {path}. Use a new --output-dir.")
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temporary:
        pending = Path(temporary)
        report = {
            "provenance": provenance,
            "label_order": metrics["labels"],
            "confusion_matrix": metrics["confusion_matrix"],
            "classification": contents,
        }
        for filename, payload in (
            ("classification-report.json", report),
            ("error-analysis.json", {"provenance": provenance, **analysis}),
        ):
            (pending / filename).write_text(
                json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )
        (pending / "classification-report.txt").write_text(
            f"{provenance['model_version']} | Stanford IMDb official test split\n"
            f"Model SHA-256: {provenance['model_sha256']}\n\n{text}",
            encoding="utf-8",
        )
        plot_confusion_matrix(metrics, pending / "confusion-matrix.png")
        for filename in OUTPUT_NAMES:
            (pending / filename).rename(directory / filename)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/baseline.toml"))
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        paths = config.paths
        hashes = verify_inputs(paths)
        reference = json.loads(paths.metrics.read_bytes())
        model = load_model(paths.model)
        if model.artifact_sha256 != reference["model_sha256"]:
            raise ValueError("Model SHA-256 differs from the verified report.")
        if (
            model.version != reference["model_version"]
            or model.version != config.training.model_version
        ):
            raise ValueError("Model version differs from the verified report or configuration.")
        if reference["dataset"]["split_strategy"] != "official":
            raise ValueError("The verified report does not describe the official split.")
        dataset = load_dataset(paths.dataset, config.dataset)
        expected_groups = {(split, label): 12_500 for split in OFFICIAL_SPLITS for label in LABELS}
        if (
            "split" not in dataset
            or dataset.groupby(["split", "sentiment"]).size().to_dict() != expected_groups
        ):
            raise ValueError("Dataset does not contain the official balanced train/test split.")
        holdout = dataset.loc[dataset["split"] == "test"]
        actual = holdout["sentiment"].tolist()
        texts = holdout["text"].tolist()
        probabilities = model.estimator.predict_proba(texts)
        predicted = model.estimator.classes_[probabilities.argmax(axis=1)].tolist()
        metrics = evaluate(actual, predicted)
        verify_reference(metrics, reference)
        errors = analyze_errors(actual, predicted, texts, probabilities.max(axis=1).tolist())
        if verify_inputs(paths) != hashes:
            raise ValueError("A source artifact changed during evaluation.")
        provenance = {
            "model_version": model.version,
            "model_sha256": hashes["model"],
            "dataset_sha256": hashes["dataset"],
            "reference_metrics_sha256": hashes["metrics"],
            "split": "Stanford IMDb official test",
        }
        write_reports(
            args.output_dir or paths.metrics.parent, actual, predicted, metrics, errors, provenance
        )
    except (OSError, ValueError, KeyError, ImportError) as exc:
        print(f"Evaluation stopped: {exc}", file=sys.stderr)
        return 1
    print(
        f"Verified {len(actual):,} official test predictions at {metrics['accuracy']:.2%} accuracy."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
