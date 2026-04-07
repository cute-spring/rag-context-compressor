"""Placeholder public evaluation builder for the current minimal Python port."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-build-public-eval")
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--hotpotqa-limit", type=int, default=0)
    parser.add_argument("--financebench-limit", type=int, default=0)
    parser.add_argument("--boolq-limit", type=int, default=0)
    parser.add_argument("--regression-per-dataset", type=int, default=0)
    args = parser.parse_args(argv)

    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    summary = {
        "output_root": str(output_root),
        "hotpotqa_limit": args.hotpotqa_limit,
        "financebench_limit": args.financebench_limit,
        "boolq_limit": args.boolq_limit,
        "regression_per_dataset": args.regression_per_dataset,
        "status": "stub",
    }
    with (output_root / "public-eval-summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
