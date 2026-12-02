"""Unit tests for clause classification and missing-clause metrics."""

from backend.evaluation.clause_metrics import compute_missing_clause_metrics


def test_compute_missing_clause_metrics():
    metrics = compute_missing_clause_metrics(
        predicted_detected=["Definitions", "Confidentiality", "Termination"],
        predicted_missing=["Jurisdiction", "Dispute Resolution"],
        expected_detected=["Definitions", "Confidentiality", "Termination", "Jurisdiction"],
        expected_missing=["Dispute Resolution"],
    )
    assert metrics["detected_categories"]["precision"] == 1.0
    assert metrics["detected_categories"]["recall"] == 0.75
    assert metrics["missing_categories"]["recall"] == 1.0
    assert metrics["missing_categories"]["precision"] == 0.5
