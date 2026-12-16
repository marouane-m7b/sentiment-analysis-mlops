"""Evaluate binary sentiment predictions on held-out data."""

from collections.abc import Sequence
from typing import TypedDict

from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from sentiment_analysis.data import LABELS


class EvaluationMetrics(TypedDict):
    accuracy: float
    precision: float
    recall: float
    f1: float
    confusion_matrix: list[list[int]]
    labels: list[str]


def evaluate(expected: Sequence[str], predicted: Sequence[str]) -> EvaluationMetrics:
    """Use positive as the binary target and fixed negative/positive matrix axes."""
    precision, recall, f1, _ = precision_recall_fscore_support(
        expected, predicted, average="binary", pos_label="positive", zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(expected, predicted)),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "confusion_matrix": confusion_matrix(expected, predicted, labels=LABELS).tolist(),
        "labels": list(LABELS),
    }
