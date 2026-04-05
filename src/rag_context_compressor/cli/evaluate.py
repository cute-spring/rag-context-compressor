from __future__ import annotations

import argparse
import json
from pathlib import Path

from rag_context_compressor.datasets import load_jsonl_dataset
from rag_context_compressor.eval import (
    PredictionRecord,
    build_evaluation_report,
    write_report_json,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run evaluation over a normalized regression or smoke dataset."
    )
    parser.add_argument("--samples", required=True, help="Path to normalized JSONL samples.")
    parser.add_argument(
        "--predictions",
        required=True,
        help="Path to predictions JSONL with sample_id, retrieved_ids, predicted_evidence_ids, predicted_answer.",
    )
    parser.add_argument("--output", required=True, help="Path to write the evaluation report JSON.")
    parser.add_argument("--run-name", required=True, help="Logical name for this evaluation run.")
    parser.add_argument("--dataset-name", required=True, help="Dataset label for the output report.")
    return parser


def load_predictions(path: str | Path) -> list[PredictionRecord]:
    prediction_path = Path(path)
    predictions: list[PredictionRecord] = []
    with prediction_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            payload = json.loads(line)
            try:
                predictions.append(
                    PredictionRecord(
                        sample_id=payload["sample_id"],
                        retrieved_ids=payload["retrieved_ids"],
                        predicted_evidence_ids=payload["predicted_evidence_ids"],
                        predicted_answer=payload["predicted_answer"],
                    )
                )
            except KeyError as exc:
                raise ValueError(
                    f"Missing required field {exc!s} in predictions file {prediction_path} line {line_number}"
                ) from exc
    return predictions


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    samples = load_jsonl_dataset(args.samples)
    predictions = load_predictions(args.predictions)
    report = build_evaluation_report(
        run_name=args.run_name,
        dataset_name=args.dataset_name,
        samples=samples,
        predictions=predictions,
    )
    write_report_json(report, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
