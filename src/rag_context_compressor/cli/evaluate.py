"""Evaluate mock predictions against gold answers."""

from __future__ import annotations

import argparse
import json

from ._shared import load_jsonl, summarize_predictions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-eval")
    parser.add_argument("--samples", required=True)
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--dataset-name", required=True)
    args = parser.parse_args(argv)

    samples = load_jsonl(args.samples)
    predictions = load_jsonl(args.predictions)
    summary = summarize_predictions(samples, predictions)
    report = {
        "run_name": args.run_name,
        "dataset_name": args.dataset_name,
        **summary,
    }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

