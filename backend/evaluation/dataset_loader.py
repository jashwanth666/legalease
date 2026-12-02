"""Dataset loader for LegalEase evaluation manifest, synthetic contracts, and ground truth."""

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from backend.config import BASE_DIR


DEFAULT_EVAL_DIR = BASE_DIR / "data" / "evaluation"
DEFAULT_MANIFEST_PATH = DEFAULT_EVAL_DIR / "eval_manifest.json"


@dataclass(frozen=True)
class EvaluationCase:
    """Paired synthetic contract text and manually annotated ground truth."""

    case_id: str
    contract_type: str
    contract_path: Path
    contract_text: str
    ground_truth: dict[str, Any]


def load_eval_manifest(manifest_path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, Any]:
    """Load and validate the existing evaluation manifest JSON."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Evaluation manifest not found: {manifest_path}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def load_evaluation_dataset(eval_dir: Path = DEFAULT_EVAL_DIR) -> list[EvaluationCase]:
    """Load paired synthetic contracts and ground-truth JSON annotations."""
    contracts_dir = eval_dir / "contracts"
    gt_dir = eval_dir / "ground_truth"
    if not contracts_dir.exists() or not gt_dir.exists():
        return []

    cases: list[EvaluationCase] = []
    for gt_path in sorted(gt_dir.glob("*.json")):
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
        case_id = gt_data.get("case_id") or gt_path.stem
        contract_filename = gt_data.get("contract_file") or f"{gt_path.stem}.txt"
        contract_path = contracts_dir / contract_filename
        if not contract_path.exists():
            raise FileNotFoundError(
                f"Ground truth {gt_path.name} references missing contract {contract_path}"
            )
        cases.append(
            EvaluationCase(
                case_id=case_id,
                contract_type=gt_data.get("contract_type", "General Commercial Agreement"),
                contract_path=contract_path,
                contract_text=contract_path.read_text(encoding="utf-8"),
                ground_truth=gt_data,
            )
        )
    return cases
