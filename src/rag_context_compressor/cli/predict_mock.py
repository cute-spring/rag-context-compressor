from __future__ import annotations

import argparse

from rag_context_compressor.pipeline.mock import run_mock_pipeline_from_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate heuristic baseline predictions from normalized JSONL samples."
    )
    parser.add_argument("--samples", required=True, help="Path to normalized JSONL samples.")
    parser.add_argument("--output", required=True, help="Path to predictions JSONL output.")
    parser.add_argument(
        "--rerank-base-url",
        default=None,
        help="Optional external rerank REST service base URL, for example http://127.0.0.1:8009.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    from rag_context_compressor.pipeline.mock import MockPipelineConfig

    run_mock_pipeline_from_jsonl(
        args.samples,
        args.output,
        config=MockPipelineConfig(rerank_base_url=args.rerank_base_url),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
