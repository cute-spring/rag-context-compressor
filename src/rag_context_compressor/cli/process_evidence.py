"""Generate compressed evidence outputs from normalized samples."""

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
    parser = argparse.ArgumentParser(prog="rag-process-evidence")
    parser.add_argument("--samples", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--route-policy", default="fast")
    parser.add_argument("--rerank-provider", default="http", choices=["http", "openrouter"])
    parser.add_argument("--rerank-base-url")
    parser.add_argument("--rerank-model")
    parser.add_argument("--rerank-api-key")
    parser.add_argument("--rerank-site-url")
    parser.add_argument("--rerank-site-name")
    parser.add_argument("--require-rerank-healthy", action="store_true")
    parser.add_argument("--concurrency", type=int, default=4)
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
    args = parser.parse_args(argv)

    samples = load_jsonl(args.samples)
    pipeline = make_pipeline(
        rerank_provider=args.rerank_provider,
        rerank_base_url=args.rerank_base_url,
        rerank_model=args.rerank_model,
        rerank_api_key=args.rerank_api_key,
        rerank_site_url=args.rerank_site_url,
        rerank_site_name=args.rerank_site_name,
        require_rerank_healthy=args.require_rerank_healthy,
    )
    effective_rerank_base_url = _normalize_rerank_base_url(
        rerank_provider=args.rerank_provider.strip().lower(),
        rerank_base_url=args.rerank_base_url,
    )
    rerank_enabled = args.rerank_provider.strip().lower() == "openrouter" or bool(effective_rerank_base_url)

    rows = []
    judge_rows = []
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
    def _process_sample(index: int, sample: dict[str, object]) -> tuple[int, dict[str, object], dict[str, object] | None]:
        chunks = flatten_documents(sample)
        window = pipeline.run(query=sample["query"], query_id=sample.get("id", ""), chunks=chunks)
        row = window_to_compressed_evidence(
            sample=sample,
            window=window,
            mode=args.route_policy,
            rerank_applied=rerank_enabled,
            rerank_require_healthy=bool(args.require_rerank_healthy),
            rerank_health="healthy" if rerank_enabled else "lexical",
        )
        judge_row: dict[str, object] | None = None
        if judge_runner is not None:
            judge_result = judge_runner.run(
                query=sample["query"],
                query_id=sample.get("id", ""),
                chunks=chunks,
                answer_window=window,
                sample=sample,
                compressed_evidence=dict(row),
            )
            row["llm_judge"] = judge_result["report"]
            if "evaluation" in judge_result:
                row["llm_judge_evaluation"] = judge_result["evaluation"]
            if "passes" in judge_result:
                row["llm_judge_two_pass"] = judge_result["passes"]
            judge_row = {
                "query_id": sample.get("id", ""),
                "payload": judge_result["payload"],
                "report": judge_result["report"],
                "evaluation": judge_result.get("evaluation"),
                "passes": judge_result.get("passes"),
            }
        return index, row, judge_row

    rows_by_index: dict[int, dict[str, object]] = {}
    judge_rows_by_index: dict[int, dict[str, object]] = {}
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = [executor.submit(_process_sample, index, sample) for index, sample in enumerate(samples)]
        completed = 0
        for future in as_completed(futures):
            index, row, judge_row = future.result()
            rows_by_index[index] = row
            if judge_row is not None:
                judge_rows_by_index[index] = judge_row
            completed += 1
            if completed % 25 == 0 or completed == len(samples):
                print(f"processed {completed}/{len(samples)} samples", flush=True)

    rows = [rows_by_index[index] for index in range(len(samples))]
    judge_rows = [judge_rows_by_index[index] for index in range(len(samples)) if index in judge_rows_by_index]

    write_jsonl(args.output, rows)
    if args.llm_judge_output and judge_rows:
        write_jsonl(args.llm_judge_output, judge_rows)
    print(json.dumps({"samples": len(rows), "output": str(Path(args.output))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
