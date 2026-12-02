"""AI vs deterministic/hybrid fallback labeling transparency metrics."""

from typing import Any


VALID_MODES = {"gemini", "hybrid_fallback", "deterministic_fallback"}


def compute_fallback_metrics(
    analysis_payload: dict[str, Any],
    expect_offline: bool = True,
) -> dict[str, Any]:
    """Verify that analysis mode, fallback_used, and gemini_status are mutually consistent."""
    mode = analysis_payload.get("analysis_mode")
    fallback_used = bool(analysis_payload.get("fallback_used", False))
    gemini_status = analysis_payload.get("gemini_status")

    valid_mode = mode in VALID_MODES
    if mode == "gemini":
        label_consistent = (not fallback_used) and (gemini_status in {"ok", None})
    elif mode in {"hybrid_fallback", "deterministic_fallback"}:
        label_consistent = fallback_used and bool(gemini_status)
    else:
        label_consistent = False

    if expect_offline:
        expected_mode_ok = mode == "deterministic_fallback" and fallback_used
    else:
        expected_mode_ok = mode in {"gemini", "hybrid_fallback"}

    return {
        "analysis_mode": mode,
        "fallback_used": fallback_used,
        "gemini_status": gemini_status,
        "valid_mode": valid_mode,
        "label_consistent": label_consistent,
        "expected_mode_ok": expected_mode_ok,
    }
