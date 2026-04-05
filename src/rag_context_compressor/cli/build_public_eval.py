from __future__ import annotations

import argparse
from dataclasses import asdict, is_dataclass
import json
from pathlib import Path

from rag_context_compressor.datasets import build_public_eval_sets


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download open datasets and build larger normalized/regression/benchmark evaluation sets."
    )
    parser.add_argument(
        "--output-root",
        default="eval_data",
        help="Root directory where normalized and curated JSONL files will be written.",
    )
    parser.add_argument(
        "--hotpotqa-limit",
        type=int,
        default=300,
        help="Number of HotpotQA validation samples to keep for the benchmark suite.",
    )
    parser.add_argument(
        "--financebench-limit",
        type=int,
        default=150,
        help="Number of FinanceBench train samples to keep for the benchmark suite.",
    )
    parser.add_argument(
        "--boolq-limit",
        type=int,
        default=200,
        help="Number of BoolQ train samples to keep for the benchmark suite.",
    )
    parser.add_argument(
        "--regression-per-dataset",
        type=int,
        default=50,
        help="Number of samples per dataset to keep in the expanded regression suite.",
    )
    parser.add_argument(
        "--hotpotqa-split",
        default="validation",
        help="HotpotQA split to download. Default: validation.",
    )
    parser.add_argument(
        "--summary-output",
        default=None,
        help="Optional path to also write the build summary JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    summary = build_public_eval_sets(
        Path(args.output_root),
        hotpotqa_limit=args.hotpotqa_limit,
        financebench_limit=args.financebench_limit,
        boolq_limit=args.boolq_limit,
        regression_per_dataset=args.regression_per_dataset,
        hotpotqa_split=args.hotpotqa_split,
    )
    payload = _summary_to_dict(summary)
    if args.summary_output:
        Path(args.summary_output).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _summary_to_dict(summary: object) -> dict[str, object]:
    if is_dataclass(summary):
        return asdict(summary)
    if hasattr(summary, "__dict__") and summary.__dict__:
        return dict(summary.__dict__)

    payload: dict[str, object] = {}
    for name in dir(summary):
        if name.startswith("_"):
            continue
        value = getattr(summary, name)
        if callable(value):
            continue
        payload[name] = value
    return payload


if __name__ == "__main__":
    raise SystemExit(main())
