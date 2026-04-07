"""Compare lexical and reranked outputs for a normalized sample set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from ._shared import (
    build_link_level_judge_runner,
    flatten_documents,
    load_jsonl,
    make_pipeline,
    _normalize_rerank_base_url,
    window_to_compressed_evidence,
    write_jsonl,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag-eval-rerank")
    parser.add_argument("--samples", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--rerank-provider", default="http", choices=["http", "openrouter"])
    parser.add_argument("--rerank-base-url")
    parser.add_argument("--rerank-model")
    parser.add_argument("--rerank-api-key")
    parser.add_argument("--rerank-site-url")
    parser.add_argument("--rerank-site-name")
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--run-prefix", required=True)
    parser.add_argument("--llm-judge-provider", default="ollama", choices=["ollama", "openrouter", "deepseek"])
    parser.add_argument("--llm-judge-base-url")
    parser.add_argument("--llm-judge-model")
    parser.add_argument("--llm-judge-mode", default="single", choices=["single", "two-pass"])
    parser.add_argument("--llm-judge-critic-provider", default="deepseek", choices=["ollama", "openrouter", "deepseek"])
    parser.add_argument("--llm-judge-critic-base-url")
    parser.add_argument("--llm-judge-critic-model")
    parser.add_argument("--llm-judge-critic-timeout", type=float)
    parser.add_argument("--llm-judge-output")
    parser.add_argument("--llm-judge-timeout", type=float, default=120.0)
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args(argv)

    samples = load_jsonl(args.samples)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    lexical_pipeline = make_pipeline()
    rerank_pipeline = make_pipeline(
        rerank_provider=args.rerank_provider,
        rerank_base_url=args.rerank_base_url,
        rerank_model=args.rerank_model,
        rerank_api_key=args.rerank_api_key,
        rerank_site_url=args.rerank_site_url,
        rerank_site_name=args.rerank_site_name,
        require_rerank_healthy=True,
    )
    effective_rerank_base_url = _normalize_rerank_base_url(
        rerank_provider=args.rerank_provider.strip().lower(),
        rerank_base_url=args.rerank_base_url,
    )
    judge_runner = None
    if args.llm_judge_model:
        judge_runner = build_link_level_judge_runner(
            provider=args.llm_judge_provider,
            base_url=args.llm_judge_base_url,
            model=args.llm_judge_model,
            timeout_seconds=args.llm_judge_timeout,
            mode=args.llm_judge_mode,
            critic_provider=args.llm_judge_critic_provider,
            critic_base_url=args.llm_judge_critic_base_url,
            critic_model=args.llm_judge_critic_model,
            critic_timeout_seconds=args.llm_judge_critic_timeout,
        )

    def _process_sample(index: int, sample: dict[str, object]) -> tuple[int, dict[str, object], dict[str, object], dict[str, object] | None]:
        chunks = flatten_documents(sample)
        lexical_window = lexical_pipeline.run(query=sample["query"], query_id=sample.get("id", ""), chunks=chunks)
        lexical_row = window_to_compressed_evidence(
            sample=sample,
            window=lexical_window,
            mode="fast",
            rerank_applied=False,
            rerank_health="lexical",
        )
        rerank_window = rerank_pipeline.run(query=sample["query"], query_id=sample.get("id", ""), chunks=chunks)
        rerank_row = window_to_compressed_evidence(
            sample=sample,
            window=rerank_window,
            mode="quality",
            rerank_applied=True,
            rerank_require_healthy=True,
            rerank_health="healthy",
        )
        judge_row: dict[str, object] | None = None
        if judge_runner is not None:
            judge_result = judge_runner.run(
                query=sample["query"],
                query_id=sample.get("id", ""),
                chunks=chunks,
                answer_window=rerank_window,
                sample=sample,
                baseline_window=lexical_row,
                compressed_evidence=dict(rerank_row),
            )
            rerank_row["llm_judge"] = judge_result["report"]
            if "evaluation" in judge_result:
                rerank_row["llm_judge_evaluation"] = judge_result["evaluation"]
            if "passes" in judge_result:
                rerank_row["llm_judge_two_pass"] = judge_result["passes"]
            judge_row = {
                "query_id": sample.get("id", ""),
                "payload": judge_result["payload"],
                "report": judge_result["report"],
                "evaluation": judge_result.get("evaluation"),
                "passes": judge_result.get("passes"),
            }
        return index, lexical_row, rerank_row, judge_row

    lexical_by_index: dict[int, dict[str, object]] = {}
    rerank_by_index: dict[int, dict[str, object]] = {}
    judge_by_index: dict[int, dict[str, object]] = {}
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = [executor.submit(_process_sample, index, sample) for index, sample in enumerate(samples)]
        completed = 0
        for future in as_completed(futures):
            index, lexical_row, rerank_row, judge_row = future.result()
            lexical_by_index[index] = lexical_row
            rerank_by_index[index] = rerank_row
            if judge_row is not None:
                judge_by_index[index] = judge_row
            completed += 1
            if completed % 25 == 0 or completed == len(samples):
                print(f"processed {completed}/{len(samples)} samples", flush=True)

    lexical_rows = [lexical_by_index[index] for index in range(len(samples))]
    rerank_rows = [rerank_by_index[index] for index in range(len(samples))]
    judge_rows = [judge_by_index[index] for index in range(len(samples)) if index in judge_by_index]

    write_jsonl(output_dir / f"{args.run_prefix}-lexical.jsonl", lexical_rows)
    write_jsonl(output_dir / f"{args.run_prefix}-rerank.jsonl", rerank_rows)
    if args.llm_judge_output and judge_rows:
        write_jsonl(args.llm_judge_output, judge_rows)
    report = {
        "dataset_name": args.dataset_name,
        "run_prefix": args.run_prefix,
        "sample_count": len(samples),
        "rerank_provider": args.rerank_provider,
        "rerank_base_url": effective_rerank_base_url,
    }
    with (output_dir / f"{args.run_prefix}-report.json").open("w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
