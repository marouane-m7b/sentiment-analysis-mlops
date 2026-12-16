"""Evaluate binary sentiment predictions on held-out data."""

from collections.abc import Sequence
from typing import TypedDict

from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from sentiment_analysis.data import LABELS


class ClassMetrics(TypedDict):
    precision: float
    recall: float
    f1: float
    support: int


class EvaluationMetrics(TypedDict):
    accuracy: float
    precision: float
    recall: float
    f1: float
    confusion_matrix: list[list[int]]
    labels: list[str]
    per_class: dict[str, ClassMetrics]


def evaluate(expected: Sequence[str], predicted: Sequence[str]) -> EvaluationMetrics:
    """Use positive as the binary target and fixed negative/positive matrix axes."""
    precision, recall, f1, support = precision_recall_fscore_support(
        expected, predicted, labels=LABELS, average=None, zero_division=0
    )
    per_class: dict[str, ClassMetrics] = {
        label: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(n)}
        for label, p, r, f, n in zip(LABELS, precision, recall, f1, support, strict=True)
    }
    positive = per_class["positive"]
    return {
        "accuracy": float(accuracy_score(expected, predicted)),
        "precision": positive["precision"],
        "recall": positive["recall"],
        "f1": positive["f1"],
        "confusion_matrix": confusion_matrix(expected, predicted, labels=LABELS).tolist(),
        "labels": list(LABELS),
        "per_class": per_class,
    }
