# LegalEase Evaluation Dataset

This directory contains synthetic, non-confidential contracts and manually annotated ground-truth files used to measure extraction, missing-clause detection, risk screening, evidence grounding, and fallback labeling accuracy.

## Contents

- `eval_manifest.json` — Baseline API evaluation thresholds for `sample_nda.pdf` and `sample_service_agreement.pdf` (used by `tests/test_evaluation.py`).
- `contracts/` — Synthetic plain-text contracts covering NDA, Employment, Service, and Partnership agreements.
- `ground_truth/` — Paired JSON annotations specifying expected detected/missing categories, risk keywords, critical-finding bounds, and metadata substrings.

## Running Offline Evaluation

```bash
python -m backend.evaluation.report_generator
```

Generated reports are saved under `outputs/evaluation/` (`evaluation_report.json` and `evaluation_report.md`) and are excluded from version control via `.gitignore`.
