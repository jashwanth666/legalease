"""Integration test for the offline evaluation runner and report generator."""

import json
from pathlib import Path

from backend.evaluation.dataset_loader import load_eval_manifest, load_evaluation_dataset
from backend.evaluation.report_generator import run_offline_evaluation


def test_offline_evaluation_runner_generates_reports(tmp_path: Path):
    manifest = load_eval_manifest()
    assert len(manifest["contracts"]) >= 2

    cases = load_evaluation_dataset()
    assert len(cases) == 4

    summary = run_offline_evaluation(output_dir=tmp_path)
    assert summary["cases_evaluated"] == 4

    json_path = Path(summary["json_report"])
    md_path = Path(summary["markdown_report"])
    assert json_path.exists()
    assert md_path.exists()

    report_data = json.loads(json_path.read_text(encoding="utf-8"))
    assert report_data["mode"] == "offline_deterministic"
    assert report_data["aggregate"]["total_cases"] == 4
    assert report_data["aggregate"]["all_fallback_labels_consistent"] is True
    assert "LegalEase Offline Evaluation Report" in md_path.read_text(encoding="utf-8")
