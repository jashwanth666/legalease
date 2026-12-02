# AI Evaluation & Grounding

LegalEase separates **offline deterministic evaluation** from **live model evaluation**:

- **Offline Tests (`tests/test_evaluation.py`, `tests/evaluation/`):** Verify metric calculations, evidence grounding, fallback labeling consistency, and pipeline integration without external API calls.
- **Model Evaluation:** Run live predictions (Groq `qwen/qwen3.8-27b` or Gemini `gemini-2.5-flash`) against annotated contracts in `data/evaluation/` and compare against `ground_truth/` annotations.

## Evaluation Modules (`backend/evaluation/`)

| Module | Purpose |
|--------|---------|
| `dataset_loader.py` | Loads `data/evaluation/eval_manifest.json` and paired `contracts/*.txt` + `ground_truth/*.json` |
| `risk_metrics.py` | Precision, recall, F1, keyword recall, and critical-finding bounds |
| `clause_metrics.py` | Detected and missing clause category precision, recall, and F1 |
| `evidence_metrics.py` | Verbatim quote presence, page/paragraph anchoring, and verification rate |
| `metadata_metrics.py` | 16-field metadata extraction accuracy and presence/missing accuracy |
| `fallback_metrics.py` | Consistency between `analysis_mode`, `fallback_used`, and `gemini_status` |
| `report_generator.py` | Runs offline evaluation and writes `outputs/evaluation/evaluation_report.{json,md}` |

## Running Evaluation Locally

```bash
python -m backend.evaluation.report_generator
```

Generated reports are written to `outputs/evaluation/` and ignored by Git.
