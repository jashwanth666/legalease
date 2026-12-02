"""Unit tests for evidence grounding and citation verification metrics."""

from backend.evaluation.evidence_metrics import compute_evidence_metrics


def test_compute_evidence_metrics_rates():
    findings = [
        {"risk_level": "high", "original_clause": "Clause A text", "page_number": 1, "verified": True},
        {"risk_level": "medium", "original_clause": "", "page_number": None, "paragraph_index": None, "verified": False},
        {"risk_level": "no_notable_risk", "original_clause": "Routine", "page_number": 2, "verified": True},
    ]
    metrics = compute_evidence_metrics(
        risk_findings=findings,
        verification_summary={"verification_rate_percent": 75.0},
    )
    assert metrics["scored_findings"] == 2
    assert metrics["verified_findings"] == 1
    assert metrics["findings_with_quote"] == 1
    assert metrics["findings_with_location"] == 1
    assert metrics["grounding_rate"] == 0.5
    assert metrics["summary_verification_rate"] == 0.75
