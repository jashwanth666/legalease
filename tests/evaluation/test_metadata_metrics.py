"""Unit tests for structured metadata extraction accuracy metrics."""

from backend.evaluation.metadata_metrics import compute_metadata_metrics


def test_compute_metadata_metrics_matches_values_and_missing():
    predicted = {
        "effective_date": {"value": "January 15, 2026", "is_missing": False, "verified": True},
        "governing_law_and_jurisdiction": {"value": "State of Delaware", "is_missing": False, "verified": True},
        "contract_value": {"value": None, "is_missing": True, "verified": False},
    }
    expected = {
        "effective_date": {"contains": "January 15, 2026"},
        "governing_law_and_jurisdiction": {"contains": "New York"},
        "contract_value": {"is_missing": True},
    }
    metrics = compute_metadata_metrics(predicted, expected)
    assert metrics["evaluated_fields"] == 3
    assert metrics["presence_matches"] == 3
    assert metrics["matched_fields"] == 2
    assert metrics["verified_fields"] == 2
    assert metrics["accuracy"] == round(2 / 3, 4)
