"""Unit tests for AI vs deterministic/hybrid fallback labeling metrics."""

from backend.evaluation.fallback_metrics import compute_fallback_metrics


def test_compute_fallback_metrics_offline_and_live():
    offline_ok = compute_fallback_metrics(
        {
            "analysis_mode": "deterministic_fallback",
            "fallback_used": True,
            "gemini_status": "missing_key",
        },
        expect_offline=True,
    )
    assert offline_ok["valid_mode"] is True
    assert offline_ok["label_consistent"] is True
    assert offline_ok["expected_mode_ok"] is True

    mislabeled = compute_fallback_metrics(
        {
            "analysis_mode": "gemini",
            "fallback_used": True,
            "gemini_status": "rate_limited",
        },
        expect_offline=False,
    )
    assert mislabeled["label_consistent"] is False
