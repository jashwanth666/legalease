"""Evidence grounding and citation verification metrics."""

from typing import Any


def compute_evidence_metrics(
    risk_findings: list[dict[str, Any]],
    verification_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Measure verbatim evidence presence, location anchoring, and verification rate."""
    scored = [
        f for f in risk_findings if (f.get("risk_level") or "").lower() != "no_notable_risk"
    ]
    total_scored = len(scored)

    with_quote = sum(1 for f in scored if bool((f.get("original_clause") or "").strip()))
    with_location = sum(
        1
        for f in scored
        if f.get("page_number") is not None or f.get("paragraph_index") is not None
    )
    verified = sum(1 for f in scored if bool(f.get("verified", False)))

    grounding_rate = round(verified / total_scored, 4) if total_scored > 0 else 1.0
    citation_rate = round(with_quote / total_scored, 4) if total_scored > 0 else 1.0
    location_rate = round(with_location / total_scored, 4) if total_scored > 0 else 1.0

    summary_rate = None
    if verification_summary and "verification_rate_percent" in verification_summary:
        summary_rate = round(float(verification_summary["verification_rate_percent"]) / 100.0, 4)

    return {
        "scored_findings": total_scored,
        "verified_findings": verified,
        "findings_with_quote": with_quote,
        "findings_with_location": with_location,
        "grounding_rate": grounding_rate,
        "citation_rate": citation_rate,
        "location_rate": location_rate,
        "summary_verification_rate": summary_rate,
    }
