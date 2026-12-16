"""Train a deterministic TF-IDF and logistic-regression baseline."""

import argparse
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import TypedDict

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from sentiment_analysis.config import BaselineConfig, TrainingConfig, load_config
from sentiment_analysis.data import LABELS, load_dataset
from sentiment_analysis.evaluation import EvaluationMetrics, evaluate
from sentiment_analysis.inference import BaselineModel, save_model
from sentiment_analysis.preprocessing import normalize_text, tokenize_words

logger = logging.getLogger(__name__)


class DatasetSummary(TypedDict):
    records: int
    train_rows: int
    test_rows: int
    train_by_label: dict[str, int]
    test_by_label: dict[str, int]
    excluded_train_overlap: int
    split_strategy: str


class TrainingReport(EvaluationMetrics):
    model_version: str
    model_sha256: str
    training_duration_seconds: float
    dataset: DatasetSummary


def build_pipeline(config: TrainingConfig) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=normalize_text,
                    tokenizer=tokenize_words,
                    token_pattern=None,
                    ngram_range=config.ngram_range,
                    max_features=config.max_features,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    alpha=config.regularization, max_iter=config.max_iter, random_state=config.seed
                ),
            ),
        ]
    )


def split_dataset(
    dataset: pd.DataFrame, config: TrainingConfig
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Use official assignments when present, otherwise use a seeded stratified split."""
    if "split" in dataset:
        training = dataset.loc[dataset["split"] == "train"]
        holdout = dataset.loc[dataset["split"] == "test"]
        # Compare text fingerprints only. Keep the official test set intact.
        overlaps = training["review_key"].isin(holdout["review_key"])
        if overlaps.any():
            logger.warning("Excluding %d official train rows duplicated in test", overlaps.sum())
        training = training.loc[~overlaps]
    else:
        training, holdout = stratified_split(dataset, config)
    if any(set(part["sentiment"]) != set(LABELS) for part in (training, holdout)):
        raise ValueError("Both splits need both labels; check assignments, counts and test_size")
    return training, holdout


def stratified_split(
    dataset: pd.DataFrame, config: TrainingConfig
) -> tuple[pd.DataFrame, pd.DataFrame]:
    try:
        training, holdout = train_test_split(
            dataset,
            test_size=config.test_size,
            random_state=config.seed,
            stratify=dataset["sentiment"],
        )
    except ValueError as exc:
        raise ValueError(
            "Cannot make a stratified split; check class counts and test_size"
        ) from exc
    return training, holdout


def train_baseline(config: BaselineConfig) -> TrainingReport:
    dataset = load_dataset(config.paths.dataset, config.dataset)
    training, holdout = split_dataset(dataset, config.training)
    estimator = build_pipeline(config.training)
    started = perf_counter()
    estimator.fit(training["text"], training["sentiment"])
    training_duration = perf_counter() - started
    labels = estimator.predict(holdout["text"]).tolist()
    metrics = evaluate(holdout["sentiment"].tolist(), labels)
    model_version = config.training.model_version
    model_sha256 = save_model(BaselineModel(model_version, estimator), config.paths.model)
    official = "split" in dataset
    report: TrainingReport = {
        **metrics,
        "model_version": model_version,
        "model_sha256": model_sha256,
        "training_duration_seconds": training_duration,
        "dataset": {
            "records": len(dataset),
            "train_rows": len(training),
            "test_rows": len(holdout),
            "train_by_label": training["sentiment"].value_counts().sort_index().to_dict(),
            "test_by_label": holdout["sentiment"].value_counts().sort_index().to_dict(),
            "excluded_train_overlap": len(dataset) - len(training) - len(holdout),
            "split_strategy": "official" if official else "stratified",
        },
    }
    metrics_path = config.paths.metrics
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=metrics_path.parent) as directory:
        pending = Path(directory) / metrics_path.name
        pending.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        pending.replace(metrics_path)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Path to the baseline TOML file")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        metrics = train_baseline(load_config(args.config))
    except (OSError, ValueError) as exc:
        logger.error("Training failed: %s", exc)
        return 1
    logger.info("Holdout metrics: %s", json.dumps(metrics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
