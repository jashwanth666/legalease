"""Precision, recall, F1, and severity accuracy metrics for contract risk detection."""

from typing import Any, Iterable


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def compute_precision_recall_f1(
    predicted: Iterable[str],
    expected: Iterable[str],
) -> dict[str, Any]:
    """Compute set-based precision, recall, and F1 score."""
    pred_set = {item.strip().lower() for item in predicted if str(item).strip()}
    exp_set = {item.strip().lower() for item in expected if str(item).strip()}

    tp = len(pred_set & exp_set)
    fp = len(pred_set - exp_set)
    fn = len(exp_set - pred_set)

    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)

    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def compute_risk_metrics(
    risk_findings: list[dict[str, Any]],
    expected_risk_keywords: list[str],
    expected_elevated_levels: Iterable[str] = ("medium", "high", "critical"),
    max_critical_findings: int | None = None,
) -> dict[str, Any]:
    """Evaluate detected risk findings against expected risk keywords and bounds."""
    elevated_set = {lvl.lower() for lvl in expected_elevated_levels}
    active_findings = [
        f for f in risk_findings if (f.get("risk_level") or "").lower() != "no_notable_risk"
    ]
    elevated_findings = [
        f for f in active_findings if (f.get("risk_level") or "").lower() in elevated_set
    ]
    critical_count = sum(
        1 for f in active_findings if (f.get("risk_level") or "").lower() == "critical"
    )

    combined_text = " ".join(
        f"{f.get('risk_title', '')} {f.get('explanation', '')} {f.get('original_clause', '')}"
        for f in active_findings
    ).lower()

    matched_keywords = [kw for kw in expected_risk_keywords if kw.lower() in combined_text]
    keyword_recall = _safe_div(len(matched_keywords), len(expected_risk_keywords))

    within_critical_bound = (
        True if max_critical_findings is None else critical_count <= max_critical_findings
    )

    return {
        "total_findings": len(risk_findings),
        "active_findings": len(active_findings),
        "elevated_findings": len(elevated_findings),
        "critical_findings": critical_count,
        "expected_keywords": len(expected_risk_keywords),
        "matched_keywords": len(matched_keywords),
        "keyword_recall": keyword_recall,
        "within_critical_bound": within_critical_bound,
    }
