from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class EvaluationReport:
    run_name: str
    dataset_name: str
    metrics: dict[str, float]
    sample_count: int
    notes: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def report_to_dict(report: EvaluationReport) -> dict[str, Any]:
    return asdict(report)


def write_report_json(report: EvaluationReport, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report_to_dict(report), ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    return path
