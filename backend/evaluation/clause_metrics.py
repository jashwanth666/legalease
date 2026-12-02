"""Clause category and missing-clause detection metrics."""

from typing import Any, Iterable

from backend.evaluation.risk_metrics import compute_precision_recall_f1


def compute_missing_clause_metrics(
    predicted_detected: Iterable[str],
    predicted_missing: Iterable[str],
    expected_detected: Iterable[str],
    expected_missing: Iterable[str],
) -> dict[str, Any]:
    """Compute precision, recall, and F1 for both detected and missing clause categories."""
    detected_metrics = compute_precision_recall_f1(predicted_detected, expected_detected)
    missing_metrics = compute_precision_recall_f1(predicted_missing, expected_missing)

    return {
        "detected_categories": detected_metrics,
        "missing_categories": missing_metrics,
    }
