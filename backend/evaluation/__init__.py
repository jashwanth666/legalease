"""LegalEase 3.0 evaluation metrics, dataset loading, and reporting package."""

from backend.evaluation.clause_metrics import compute_missing_clause_metrics
from backend.evaluation.dataset_loader import (
    EvaluationCase,
    load_eval_manifest,
    load_evaluation_dataset,
)
from backend.evaluation.evidence_metrics import compute_evidence_metrics
from backend.evaluation.fallback_metrics import compute_fallback_metrics
from backend.evaluation.metadata_metrics import compute_metadata_metrics
from backend.evaluation.report_generator import (
    generate_evaluation_report,
    run_offline_evaluation,
)
from backend.evaluation.risk_metrics import compute_risk_metrics

__all__ = [
    "EvaluationCase",
    "compute_evidence_metrics",
    "compute_fallback_metrics",
    "compute_metadata_metrics",
    "compute_missing_clause_metrics",
    "compute_risk_metrics",
    "generate_evaluation_report",
    "load_eval_manifest",
    "load_evaluation_dataset",
    "run_offline_evaluation",
]
