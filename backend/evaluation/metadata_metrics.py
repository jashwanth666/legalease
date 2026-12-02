"""Structured 16-field contract metadata extraction accuracy metrics."""

from typing import Any


def compute_metadata_metrics(
    predicted_metadata: dict[str, Any],
    expected_fields: dict[str, Any],
) -> dict[str, Any]:
    """Compare extracted ContractMetadata fields against ground-truth expectations."""
    if not expected_fields:
        return {
            "evaluated_fields": 0,
            "matched_fields": 0,
            "presence_matches": 0,
            "verified_fields": 0,
            "accuracy": 1.0,
            "presence_accuracy": 1.0,
        }

    matched = 0
    presence_matches = 0
    verified = 0

    for field_name, exp in expected_fields.items():
        pred_item = predicted_metadata.get(field_name) or {}
        pred_val = pred_item.get("value")
        pred_missing = bool(pred_item.get("is_missing", False)) or pred_val is None

        if isinstance(exp, dict):
            exp_missing = bool(exp.get("is_missing", False))
            exp_contains = exp.get("contains")
        else:
            exp_missing = exp is None
            exp_contains = str(exp) if exp is not None else None

        if pred_missing == exp_missing:
            presence_matches += 1

        if pred_item.get("verified"):
            verified += 1

        if exp_missing:
            if pred_missing:
                matched += 1
        elif not pred_missing:
            pred_str = (
                " ".join(str(v) for v in pred_val)
                if isinstance(pred_val, list)
                else str(pred_val)
            ).lower()
            if exp_contains:
                if str(exp_contains).lower() in pred_str:
                    matched += 1
            else:
                matched += 1

    total = len(expected_fields)
    return {
        "evaluated_fields": total,
        "matched_fields": matched,
        "presence_matches": presence_matches,
        "verified_fields": verified,
        "accuracy": round(matched / total, 4),
        "presence_accuracy": round(presence_matches / total, 4),
    }
