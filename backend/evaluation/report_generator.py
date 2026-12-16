"""Offline evaluation runner and JSON/Markdown report generator."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from backend.agents.classification_agent import ClassificationAgent
from backend.agents.metadata_agent import MetadataAgent
from backend.agents.risk_agent import RiskAgent
from backend.agents.summary_agent import SummaryAgent, detect_contract_type
from backend.config import BASE_DIR
from backend.evaluation.clause_metrics import compute_missing_clause_metrics
from backend.evaluation.dataset_loader import (
    DEFAULT_EVAL_DIR,
    EvaluationCase,
    load_evaluation_dataset,
)
from backend.evaluation.evidence_metrics import compute_evidence_metrics
from backend.evaluation.fallback_metrics import compute_fallback_metrics
from backend.evaluation.metadata_metrics import compute_metadata_metrics
from backend.evaluation.risk_metrics import compute_risk_metrics
from backend.ingestion.clause_splitter import split_pages_into_clauses
from backend.services.llm_service import LLMService


DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs" / "evaluation"


def _evaluate_single_case(case: EvaluationCase) -> dict[str, Any]:
    """Run the offline deterministic pipeline on a synthetic contract and score against ground truth."""
    pages = [{"page_number": 1, "location_type": "pdf_page", "text": case.contract_text}]
    clauses = split_pages_into_clauses(pages)

    # Force deterministic offline execution without external API calls
    offline_llm = LLMService(api_key="")
    offline_llm.provider = "none"

    classifier = ClassificationAgent(llm_service=offline_llm)
    classified, cls_mode = classifier.classify_clauses(clauses)

    risk_agent = RiskAgent(llm_service=offline_llm)
    risk_findings, risk_mode = risk_agent.assess_clauses(clauses, classified)

    detected_type = detect_contract_type(case.contract_path.name, case.contract_text)
    classified_dicts = [c.model_dump() for c in classified]
    clause_dicts = [c.model_dump() for c in clauses]
    risk_dicts = [r.model_dump() for r in risk_findings]

    missing_summary = SummaryAgent.detect_missing_clauses(detected_type, classified_dicts, clauses=clause_dicts)

    meta_agent = MetadataAgent(llm_service=offline_llm)
    metadata_obj = meta_agent.extract_metadata(
        full_text=case.contract_text,
        clauses=clause_dicts,
        document_id=case.case_id,
        filename=case.contract_path.name,
    )
    metadata_dict = metadata_obj.to_dict()

    verification_summary = SummaryAgent.verify_evidence(
        pages=pages,
        clauses=clause_dicts,
        classified_clauses=classified_dicts,
        risk_results=risk_dicts,
        retrieved_references={},
        comparison_results=[],
        missing_clauses=missing_summary,
        contract_metadata=metadata_dict,
        extracted_text=case.contract_text,
    )

    gt = case.ground_truth
    risk_metrics = compute_risk_metrics(
        risk_findings=risk_dicts,
        expected_risk_keywords=gt.get("expected_risk_keywords", []),
        max_critical_findings=gt.get("max_critical_findings"),
    )
    predicted_missing_cats = [
        m["category"] if isinstance(m, dict) else m
        for m in missing_summary.get("missing_categories", [])
    ]
    clause_metrics = compute_missing_clause_metrics(
        predicted_detected=missing_summary.get("detected_categories", []),
        predicted_missing=predicted_missing_cats,
        expected_detected=gt.get("expected_detected_categories", []),
        expected_missing=gt.get("expected_missing_categories", []),
    )
    evidence_metrics = compute_evidence_metrics(
        risk_findings=risk_dicts,
        verification_summary=verification_summary,
    )
    metadata_metrics = compute_metadata_metrics(
        predicted_metadata=metadata_dict,
        expected_fields=gt.get("expected_metadata", {}),
    )
    fallback_metrics = compute_fallback_metrics(
        analysis_payload={
            "analysis_mode": risk_mode if risk_mode == cls_mode else "deterministic_fallback",
            "fallback_used": True,
            "gemini_status": risk_agent.last_run_meta.get("gemini_status", "missing_key"),
        },
        expect_offline=True,
    )

    return {
        "case_id": case.case_id,
        "contract_type": detected_type,
        "clause_count": len(clauses),
        "risk_metrics": risk_metrics,
        "clause_metrics": clause_metrics,
        "evidence_metrics": evidence_metrics,
        "metadata_metrics": metadata_metrics,
        "fallback_metrics": fallback_metrics,
    }


def generate_evaluation_report(
    results: list[dict[str, Any]],
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> tuple[Path, Path]:
    """Write JSON and Markdown evaluation reports to outputs/evaluation/."""
    output_dir.mkdir(parents=True, exist_ok=True)
    n = max(len(results), 1)

    aggregate = {
        "total_cases": len(results),
        "avg_risk_keyword_recall": round(
            sum(r["risk_metrics"]["keyword_recall"] for r in results) / n, 4
        ),
        "avg_missing_clause_f1": round(
            sum(r["clause_metrics"]["missing_categories"]["f1"] for r in results) / n, 4
        ),
        "avg_evidence_grounding_rate": round(
            sum(r["evidence_metrics"]["grounding_rate"] for r in results) / n, 4
        ),
        "avg_metadata_accuracy": round(
            sum(r["metadata_metrics"]["accuracy"] for r in results) / n, 4
        ),
        "all_fallback_labels_consistent": all(
            r["fallback_metrics"]["label_consistent"] for r in results
        ),
    }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "offline_deterministic",
        "aggregate": aggregate,
        "cases": results,
    }

    json_path = output_dir / "evaluation_report.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md_lines = [
        "# LegalEase Offline Evaluation Report",
        "",
        f"- **Generated At:** {payload['generated_at']}",
        f"- **Mode:** `{payload['mode']}`",
        f"- **Total Cases:** {aggregate['total_cases']}",
        f"- **Avg Risk Keyword Recall:** {aggregate['avg_risk_keyword_recall']:.1%}",
        f"- **Avg Missing-Clause F1:** {aggregate['avg_missing_clause_f1']:.1%}",
        f"- **Avg Evidence Grounding Rate:** {aggregate['avg_evidence_grounding_rate']:.1%}",
        f"- **Avg Metadata Accuracy:** {aggregate['avg_metadata_accuracy']:.1%}",
        f"- **Fallback Labels Consistent:** {aggregate['all_fallback_labels_consistent']}",
        "",
        "| Case | Clauses | Risk Keyword Recall | Missing-Clause F1 | Evidence Grounding | Metadata Accuracy |",
        "|------|---------|---------------------|-------------------|--------------------|-------------------|",
    ]
    for r in results:
        md_lines.append(
            f"| {r['case_id']} | {r['clause_count']} | "
            f"{r['risk_metrics']['keyword_recall']:.1%} | "
            f"{r['clause_metrics']['missing_categories']['f1']:.1%} | "
            f"{r['evidence_metrics']['grounding_rate']:.1%} | "
            f"{r['metadata_metrics']['accuracy']:.1%} |"
        )

    md_path = output_dir / "evaluation_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return json_path, md_path


def run_offline_evaluation(
    eval_dir: Path = DEFAULT_EVAL_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Any]:
    """Load synthetic ground-truth dataset, evaluate all cases, and generate reports."""
    cases = load_evaluation_dataset(eval_dir=eval_dir)
    results = [_evaluate_single_case(c) for c in cases]
    json_path, md_path = generate_evaluation_report(results, output_dir=output_dir)
    return {
        "cases_evaluated": len(results),
        "json_report": str(json_path),
        "markdown_report": str(md_path),
        "results": results,
    }


if __name__ == "__main__":
    summary = run_offline_evaluation()
    print(json.dumps(summary, indent=2))
