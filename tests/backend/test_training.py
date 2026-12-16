import json

import pytest

from sentiment_analysis.config import BaselineConfig
from sentiment_analysis.data import load_dataset
from sentiment_analysis.evaluation import evaluate
from sentiment_analysis.inference import load_model, predict
from sentiment_analysis.training import split_dataset, train_baseline


def test_stratified_split_is_repeatable_and_disjoint(sample_config: BaselineConfig) -> None:
    dataset = load_dataset(sample_config.paths.dataset, sample_config.dataset)
    training, holdout = split_dataset(dataset, sample_config.training)
    again_training, again_holdout = split_dataset(dataset, sample_config.training)

    assert training.equals(again_training)
    assert holdout.equals(again_holdout)
    assert set(training.index).isdisjoint(holdout.index)
    assert training["sentiment"].value_counts().to_dict() == {"negative": 6, "positive": 6}
    assert holdout["sentiment"].value_counts().to_dict() == {"negative": 2, "positive": 2}


def test_training_persists_metrics_and_never_fits_holdout(sample_config: BaselineConfig) -> None:
    dataset = load_dataset(sample_config.paths.dataset, sample_config.dataset)
    _, holdout = split_dataset(dataset, sample_config.training)

    metrics = train_baseline(sample_config)
    artifact = load_model(sample_config.paths.model)
    vocabulary = artifact.estimator.named_steps["tfidf"].vocabulary_

    assert set(holdout["text"].str.split().str[-1]).isdisjoint(vocabulary)
    assert json.loads(sample_config.paths.metrics.read_text(encoding="utf-8")) == metrics
    assert sum(map(sum, metrics["confusion_matrix"])) == len(holdout)
    assert predict(artifact, "An excellent and enjoyable movie").sentiment == "positive"


def test_metrics_have_fixed_matrix_axes_and_positive_target() -> None:
    metrics = evaluate(
        ["negative", "negative", "positive", "positive", "positive"],
        ["negative", "negative", "negative", "positive", "positive"],
    )
    assert metrics["accuracy"] == pytest.approx(0.8)
    assert metrics["precision"] == pytest.approx(1.0)
    assert metrics["recall"] == pytest.approx(2 / 3)
    assert metrics["f1"] == pytest.approx(0.8)
    assert metrics["labels"] == ["negative", "positive"]
    assert metrics["confusion_matrix"] == [[2, 0], [1, 2]]


def test_normalized_duplicates_do_not_cross_the_split(training_config: BaselineConfig) -> None:
    training_config.paths.dataset.write_text(
        "text,sentiment\nGood movie!,positive\ngood movie,positive\nBad movie,negative\n",
        encoding="utf-8",
    )
    dataset = load_dataset(training_config.paths.dataset, training_config.dataset)
    assert dataset["text"].tolist() == ["Good movie!", "Bad movie"]
    with pytest.raises(ValueError, match="stratified split"):
        split_dataset(dataset, training_config.training)


@pytest.mark.parametrize(
    ("content", "error"),
    [
        ("review,rating\nGood,positive\n", "missing columns"),
        ("text,sentiment\nGood,positive\n!!!,negative\n", "without any words"),
        ("text,sentiment\nGood,positive\nBad,neutral\n", "both negative and positive"),
        ("text,sentiment\nGood!,positive\ngood,negative\n", "conflicting labels"),
    ],
)
def test_rejects_invalid_data(training_config: BaselineConfig, content: str, error: str) -> None:
    training_config.paths.dataset.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_dataset(training_config.paths.dataset, training_config.dataset)


def test_missing_dataset_fails_without_artifacts(training_config: BaselineConfig) -> None:
    with pytest.raises(ValueError, match="Cannot read dataset"):
        train_baseline(training_config)
    assert not training_config.paths.metrics.exists()
    assert not training_config.paths.model.exists()
