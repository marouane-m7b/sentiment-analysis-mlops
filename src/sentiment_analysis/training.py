"""Train a deterministic TF-IDF and logistic-regression baseline."""

import argparse
import json
import logging
from pathlib import Path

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
    """Make a seeded split and ensure both labels appear on each side."""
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
    if any(set(part["sentiment"]) != set(LABELS) for part in (training, holdout)):
        raise ValueError("Both splits need both labels; check class counts and test_size")
    return training, holdout


def train_baseline(config: BaselineConfig) -> EvaluationMetrics:
    dataset = load_dataset(config.paths.dataset, config.dataset)
    training, holdout = split_dataset(dataset, config.training)
    estimator = build_pipeline(config.training)
    estimator.fit(training["text"], training["sentiment"])
    labels = estimator.predict(holdout["text"]).tolist()
    metrics = evaluate(holdout["sentiment"].tolist(), labels)
    config.paths.metrics.parent.mkdir(parents=True, exist_ok=True)
    config.paths.metrics.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    save_model(BaselineModel(config.training.model_version, estimator), config.paths.model)
    return metrics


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
