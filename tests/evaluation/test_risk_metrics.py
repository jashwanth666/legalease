"""Unit tests for risk detection precision, recall, F1, and keyword recall metrics."""

from backend.evaluation.risk_metrics import compute_precision_recall_f1, compute_risk_metrics


def test_precision_recall_f1_exact_and_partial():
    exact = compute_precision_recall_f1(["Liability", "Termination"], ["liability", "termination"])
    assert exact["precision"] == 1.0
    assert exact["recall"] == 1.0
    assert exact["f1"] == 1.0

    partial = compute_precision_recall_f1(["Liability", "Warranty"], ["Liability", "Termination"])
    assert partial["true_positives"] == 1
    assert partial["false_positives"] == 1
    assert partial["false_negatives"] == 1
    assert partial["precision"] == 0.5
    assert partial["recall"] == 0.5
    assert partial["f1"] == 0.5


def test_compute_risk_metrics_respects_bounds_and_excludes_no_notable_risk():
    findings = [
        {"risk_level": "high", "risk_title": "Broad Liability", "explanation": "Uncapped liability", "original_clause": "..."},
        {"risk_level": "critical", "risk_title": "Auto-Renewal", "explanation": "Automatic renewal trap", "original_clause": "..."},
        {"risk_level": "no_notable_risk", "risk_title": "Definitions", "explanation": "Routine", "original_clause": "..."},
    ]
    metrics = compute_risk_metrics(
        risk_findings=findings,
        expected_risk_keywords=["liability", "renewal", "indemnif"],
        max_critical_findings=1,
    )
    assert metrics["total_findings"] == 3
    assert metrics["active_findings"] == 2
    assert metrics["critical_findings"] == 1
    assert metrics["within_critical_bound"] is True
    assert metrics["matched_keywords"] == 2
    assert metrics["keyword_recall"] == round(2 / 3, 4)
