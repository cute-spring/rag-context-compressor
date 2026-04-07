"""Generate mock predictions for quick evaluation smoke tests."""

from __future__ import annotations

import argparse
import json

from ._shared import build_predictions, load_jsonl, write_jsonl


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-predict-mock")
    parser.add_argument("--samples", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--route-policy", default="quality")
    args = parser.parse_args(argv)

    samples = load_jsonl(args.samples)
    predictions = build_predictions(samples)
    for row in predictions:
        row["route_policy"] = args.route_policy
    write_jsonl(args.output, predictions)
    print(json.dumps({"samples": len(predictions), "output": args.output}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

