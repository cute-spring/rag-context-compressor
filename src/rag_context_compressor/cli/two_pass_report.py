"""Run the full two-pass judge workflow and emit a ready-to-read report."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from . import evaluate_rerank, export_judge_recommendations, process_evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-two-pass-report")
    parser.add_argument("output_dir", help="Directory where report artifacts will be written")
    parser.add_argument("--samples", default="eval_data/normalized/demo-smoke.jsonl")
    parser.add_argument("--rerank-provider", default="http", choices=["http", "openrouter"])
    parser.add_argument("--rerank-base-url", default="http://127.0.0.1:8009")
    parser.add_argument("--rerank-model")
    parser.add_argument("--rerank-api-key")
    parser.add_argument("--rerank-site-url")
    parser.add_argument("--rerank-site-name")
    parser.add_argument("--dataset-name", default="demo")
    parser.add_argument("--run-prefix", default="two-pass")
    parser.add_argument("--route-policy", default="quality")
    parser.add_argument("--llm-judge-provider", default="openrouter", choices=["ollama", "openrouter", "deepseek"])
    parser.add_argument("--llm-judge-model", default="qwen/qwen3.6-plus:free")
    parser.add_argument("--llm-judge-critic-provider", default="deepseek", choices=["ollama", "openrouter", "deepseek"])
    parser.add_argument("--llm-judge-critic-model", default="deepseek-chat")
    parser.add_argument("--llm-judge-timeout", type=float, default=240.0)
    parser.add_argument("--llm-judge-critic-timeout", type=float, default=240.0)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument(
        "--require-rerank-healthy",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Require the rerank service health check to pass before running",
    )
    args = parser.parse_args(argv)

    _ensure_env("OPENROUTER_API_KEY")
    _ensure_env("DEEPSEEK_API_KEY")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    compressed_output = output_dir / "compressed-evidence.jsonl"
    compressed_judge_output = output_dir / "compressed-evidence-judge.jsonl"
    rerank_dir = output_dir / "rerank"
    rerank_dir.mkdir(parents=True, exist_ok=True)
    rerank_judge_output = rerank_dir / f"{args.run_prefix}-judge.jsonl"
    recommendation_jsonl = output_dir / "recommendations.jsonl"
    recommendation_csv = output_dir / "recommendations.csv"
    recommendation_summary = output_dir / "recommendations-summary.json"
    recommendation_markdown = output_dir / "report.md"

    process_evidence.main(
        [
            "--samples",
            args.samples,
            "--output",
            str(compressed_output),
            "--route-policy",
            args.route_policy,
            "--rerank-base-url",
            args.rerank_base_url,
            "--rerank-provider",
            args.rerank_provider,
            *(
                ["--rerank-model", args.rerank_model]
                if args.rerank_model is not None
                else []
            ),
            *(
                ["--rerank-api-key", args.rerank_api_key]
                if args.rerank_api_key is not None
                else []
            ),
            *(
                ["--rerank-site-url", args.rerank_site_url]
                if args.rerank_site_url is not None
                else []
            ),
            *(
                ["--rerank-site-name", args.rerank_site_name]
                if args.rerank_site_name is not None
                else []
            ),
            "--require-rerank-healthy",
            "--concurrency",
            str(args.concurrency),
        ]
    )

    evaluate_rerank.main(
        [
            "--samples",
            args.samples,
            "--output-dir",
            str(rerank_dir),
            "--rerank-base-url",
            args.rerank_base_url,
            "--rerank-provider",
            args.rerank_provider,
            *(
                ["--rerank-model", args.rerank_model]
                if args.rerank_model is not None
                else []
            ),
            *(
                ["--rerank-api-key", args.rerank_api_key]
                if args.rerank_api_key is not None
                else []
            ),
            *(
                ["--rerank-site-url", args.rerank_site_url]
                if args.rerank_site_url is not None
                else []
            ),
            *(
                ["--rerank-site-name", args.rerank_site_name]
                if args.rerank_site_name is not None
                else []
            ),
            "--dataset-name",
            args.dataset_name,
            "--run-prefix",
            args.run_prefix,
            "--llm-judge-mode",
            "two-pass",
            "--llm-judge-provider",
            args.llm_judge_provider,
            "--llm-judge-model",
            args.llm_judge_model,
            "--llm-judge-critic-provider",
            args.llm_judge_critic_provider,
            "--llm-judge-critic-model",
            args.llm_judge_critic_model,
            "--llm-judge-timeout",
            str(args.llm_judge_timeout),
            "--llm-judge-critic-timeout",
            str(args.llm_judge_critic_timeout),
            "--llm-judge-output",
            str(rerank_judge_output),
            "--concurrency",
            str(args.concurrency),
        ]
    )

    export_judge_recommendations.main(
        [
            "--input",
            str(rerank_judge_output),
            "--output-jsonl",
            str(recommendation_jsonl),
            "--output-csv",
            str(recommendation_csv),
            "--summary-json",
            str(recommendation_summary),
            "--summary-md",
            str(recommendation_markdown),
        ]
    )

    print(
        json.dumps(
            {
                "output_dir": str(output_dir),
                "report": str(recommendation_markdown),
                "summary_json": str(recommendation_summary),
                "recommendations_csv": str(recommendation_csv),
            },
            ensure_ascii=False,
        )
    )
    return 0


def _ensure_env(name: str) -> None:
    if not os.environ.get(name):
        raise ValueError(f"{name} must be set")


if __name__ == "__main__":
    raise SystemExit(main())
