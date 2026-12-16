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
    assert metrics["per_class"]["negative"] == {
        "precision": pytest.approx(2 / 3),
        "recall": 1.0,
        "f1": pytest.approx(0.8),
        "support": 2,
    }


def test_official_split_training_preserves_test_and_blocks_overlap(
    training_config: BaselineConfig,
) -> None:
    training_config.paths.dataset.write_text(
        "text,sentiment,split\n"
        "excellent enjoyable cinema,positive,train\n"
        "boring awful cinema,negative,train\n"
        "Wonderful sharedreview!,positive,train\n"
        "wonderful sharedreview,positive,test\n"
        "excellent onlypositiveholdout,positive,test\n"
        "awful onlynegativeholdout,negative,test\n",
        encoding="utf-8",
    )
    dataset = load_dataset(training_config.paths.dataset, training_config.dataset)
    train, test = split_dataset(dataset, training_config.training)
    assert len(dataset) == 6
    assert train.index.tolist() == [0, 1]
    assert test.index.tolist() == [3, 4, 5]
    assert set(train["review_key"]).isdisjoint(test["review_key"])

    report = train_baseline(training_config)
    model = load_model(training_config.paths.model)
    vocabulary = model.estimator.named_steps["tfidf"].vocabulary_
    assert {"sharedreview", "onlypositiveholdout", "onlynegativeholdout"}.isdisjoint(vocabulary)
    assert sum(map(sum, report["confusion_matrix"])) == 3
    assert report["model_sha256"] == model.artifact_sha256
    assert report["training_duration_seconds"] >= 0
    assert report["dataset"] == {
        "records": 6,
        "train_rows": 2,
        "test_rows": 3,
        "train_by_label": {"negative": 1, "positive": 1},
        "test_by_label": {"negative": 1, "positive": 2},
        "excluded_train_overlap": 1,
        "split_strategy": "official",
    }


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
        ("text,sentiment,split\nGood,positive,train\nBad,negative,valid\n", "train and test"),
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
