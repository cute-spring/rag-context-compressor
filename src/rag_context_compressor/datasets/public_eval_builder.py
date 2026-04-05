from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, TypeVar

from .loader import (
    sample_from_boolq_payload,
    sample_from_financebench_payload,
    sample_from_hotpotqa_payload,
)
from .schema import EvaluationSample
from .serialization import write_samples_jsonl

T = TypeVar("T")


@dataclass(slots=True)
class PublicEvalBuildSummary:
    hotpotqa_count: int
    financebench_count: int
    boolq_count: int
    scanned_hotpotqa_count: int
    scanned_financebench_count: int
    scanned_boolq_count: int
    regression_hotpotqa_count: int
    regression_financebench_count: int
    regression_boolq_count: int
    mixed_regression_count: int
    mixed_benchmark_count: int
    sources: dict[str, dict[str, str | int]]
    outputs: dict[str, str]


def build_public_eval_sets(
    output_root: str | Path,
    *,
    hotpotqa_limit: int = 300,
    financebench_limit: int = 150,
    boolq_limit: int = 200,
    regression_per_dataset: int = 50,
    hotpotqa_split: str = "validation",
) -> PublicEvalBuildSummary:
    datasets_module = _import_hf_datasets()
    root = Path(output_root)

    source_revisions = _fetch_source_revisions(
        {
            "hotpotqa": "hotpotqa/hotpot_qa",
            "financebench": "PatronusAI/financebench",
            "boolq": "super_glue",
        }
    )
    hotpotqa_rows = list(
        datasets_module.load_dataset(
            "hotpotqa/hotpot_qa",
            "fullwiki",
            split=hotpotqa_split,
            streaming=True,
        )
    )
    financebench_rows = list(
        datasets_module.load_dataset(
            "PatronusAI/financebench",
            split="train",
        )
    )
    boolq_rows = list(
        datasets_module.load_dataset(
            "super_glue",
            "boolq",
            split="train",
            streaming=True,
        )
    )

    hotpotqa_samples = [sample_from_hotpotqa_payload(dict(row)) for row in hotpotqa_rows]
    financebench_samples = [
        sample_from_financebench_payload(dict(row)) for row in financebench_rows
    ]
    boolq_samples = [sample_from_boolq_payload(dict(row)) for row in boolq_rows]

    hotpotqa_selected = _stable_stratified_sample(
        hotpotqa_samples,
        limit=hotpotqa_limit,
        group_key=lambda sample: (
            str(sample.metadata.get("type") or "unknown"),
            str(sample.metadata.get("level") or "unknown"),
        ),
        item_key=lambda sample: sample.sample_id,
    )
    financebench_selected = _stable_sample(
        financebench_samples,
        limit=financebench_limit,
        item_key=lambda sample: sample.sample_id,
    )
    boolq_selected = _stable_sample(
        boolq_samples,
        limit=boolq_limit,
        item_key=lambda sample: sample.sample_id,
    )

    regression_hotpotqa = _stable_stratified_sample(
        hotpotqa_selected,
        limit=min(regression_per_dataset, len(hotpotqa_selected)),
        group_key=lambda sample: (
            str(sample.metadata.get("type") or "unknown"),
            str(sample.metadata.get("level") or "unknown"),
        ),
        item_key=lambda sample: sample.sample_id,
    )
    regression_financebench = _stable_sample(
        financebench_selected,
        limit=min(regression_per_dataset, len(financebench_selected)),
        item_key=lambda sample: sample.sample_id,
    )
    regression_boolq = _stable_sample(
        boolq_selected,
        limit=min(regression_per_dataset, len(boolq_selected)),
        item_key=lambda sample: sample.sample_id,
    )

    mixed_regression = sorted(
        regression_hotpotqa + regression_financebench + regression_boolq,
        key=lambda sample: (sample.dataset, _stable_digest(sample.sample_id)),
    )
    mixed_benchmark = sorted(
        hotpotqa_selected + financebench_selected + boolq_selected,
        key=lambda sample: (sample.dataset, _stable_digest(sample.sample_id)),
    )

    outputs = {
        "normalized_hotpotqa": str(
            write_samples_jsonl(
                hotpotqa_selected,
                root / "normalized" / f"hotpotqa-{hotpotqa_split}-{len(hotpotqa_selected)}.jsonl",
            )
        ),
        "normalized_financebench": str(
            write_samples_jsonl(
                financebench_selected,
                root / "normalized" / f"financebench-train-{len(financebench_selected)}.jsonl",
            )
        ),
        "normalized_boolq": str(
            write_samples_jsonl(
                boolq_selected,
                root / "normalized" / f"boolq-train-{len(boolq_selected)}.jsonl",
            )
        ),
        "regression_hotpotqa": str(
            write_samples_jsonl(
                regression_hotpotqa,
                root
                / "curated"
                / "regression"
                / f"hotpotqa-regression-expanded-{len(regression_hotpotqa)}.jsonl",
            )
        ),
        "regression_financebench": str(
            write_samples_jsonl(
                regression_financebench,
                root
                / "curated"
                / "regression"
                / f"financebench-regression-expanded-{len(regression_financebench)}.jsonl",
            )
        ),
        "regression_boolq": str(
            write_samples_jsonl(
                regression_boolq,
                root
                / "curated"
                / "regression"
                / f"boolq-regression-expanded-{len(regression_boolq)}.jsonl",
            )
        ),
        "regression_mixed": str(
            write_samples_jsonl(
                mixed_regression,
                root
                / "curated"
                / "regression"
                / f"mixed-regression-expanded-{len(mixed_regression)}.jsonl",
            )
        ),
        "benchmark_hotpotqa": str(
            write_samples_jsonl(
                hotpotqa_selected,
                root
                / "curated"
                / "benchmark"
                / f"hotpotqa-benchmark-{len(hotpotqa_selected)}.jsonl",
            )
        ),
        "benchmark_financebench": str(
            write_samples_jsonl(
                financebench_selected,
                root
                / "curated"
                / "benchmark"
                / f"financebench-benchmark-{len(financebench_selected)}.jsonl",
            )
        ),
        "benchmark_boolq": str(
            write_samples_jsonl(
                boolq_selected,
                root
                / "curated"
                / "benchmark"
                / f"boolq-benchmark-{len(boolq_selected)}.jsonl",
            )
        ),
        "benchmark_mixed": str(
            write_samples_jsonl(
                mixed_benchmark,
                root
                / "curated"
                / "benchmark"
                / f"mixed-benchmark-{len(mixed_benchmark)}.jsonl",
            )
        ),
    }

    summary = PublicEvalBuildSummary(
        hotpotqa_count=len(hotpotqa_selected),
        financebench_count=len(financebench_selected),
        boolq_count=len(boolq_selected),
        scanned_hotpotqa_count=len(hotpotqa_samples),
        scanned_financebench_count=len(financebench_samples),
        scanned_boolq_count=len(boolq_samples),
        regression_hotpotqa_count=len(regression_hotpotqa),
        regression_financebench_count=len(regression_financebench),
        regression_boolq_count=len(regression_boolq),
        mixed_regression_count=len(mixed_regression),
        mixed_benchmark_count=len(mixed_benchmark),
        sources={
            "hotpotqa": {
                "repo_id": "hotpotqa/hotpot_qa",
                "config": "fullwiki",
                "split": hotpotqa_split,
                "revision": source_revisions["hotpotqa"],
                "sample_strategy": "full-stream-stable-stratified",
                "content_hash": _samples_content_hash(hotpotqa_selected),
            },
            "financebench": {
                "repo_id": "PatronusAI/financebench",
                "config": "",
                "split": "train",
                "revision": source_revisions["financebench"],
                "sample_strategy": "full-split-stable-sample",
                "content_hash": _samples_content_hash(financebench_selected),
            },
            "boolq": {
                "repo_id": "super_glue",
                "config": "boolq",
                "split": "train",
                "revision": source_revisions["boolq"],
                "sample_strategy": "full-stream-stable-sample",
                "content_hash": _samples_content_hash(boolq_selected),
            },
        },
        outputs=outputs,
    )
    _write_manifest(root / "curated" / "benchmark" / "manifest.json", summary)
    return summary


def _write_manifest(path: Path, summary: PublicEvalBuildSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(asdict(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _import_hf_datasets():
    try:
        import datasets
    except ImportError as exc:
        raise RuntimeError(
            "The 'datasets' package is required for public dataset downloads. "
            "Install it with `pip install -e \".[public-datasets]\"`."
        ) from exc
    return datasets


def _fetch_source_revisions(dataset_repos: dict[str, str]) -> dict[str, str]:
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise RuntimeError(
            "The 'huggingface-hub' package is required to record upstream dataset revisions."
        ) from exc

    api = HfApi()
    revisions: dict[str, str] = {}
    for key, repo_id in dataset_repos.items():
        revisions[key] = api.dataset_info(repo_id).sha
    return revisions


def _stable_sample(
    items: Iterable[T],
    *,
    limit: int,
    item_key: Callable[[T], str],
) -> list[T]:
    ordered = sorted(items, key=lambda item: _stable_digest(item_key(item)))
    return ordered[:limit]


def _stable_stratified_sample(
    items: Iterable[T],
    *,
    limit: int,
    group_key: Callable[[T], tuple[str, ...] | str],
    item_key: Callable[[T], str],
) -> list[T]:
    groups: dict[tuple[str, ...], list[T]] = defaultdict(list)
    for item in items:
        raw_group = group_key(item)
        normalized_group = (raw_group,) if isinstance(raw_group, str) else raw_group
        groups[normalized_group].append(item)

    if not groups:
        return []

    for group_items in groups.values():
        group_items.sort(key=lambda item: _stable_digest(item_key(item)))

    selected: list[T] = []
    group_names = sorted(groups, key=lambda group: _stable_digest("|".join(group)))
    while len(selected) < limit:
        made_progress = False
        for group_name in group_names:
            group_items = groups[group_name]
            if not group_items:
                continue
            selected.append(group_items.pop(0))
            made_progress = True
            if len(selected) >= limit:
                break
        if not made_progress:
            break
    return selected


def _stable_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _samples_content_hash(samples: list[EvaluationSample]) -> str:
    digest = hashlib.sha256()
    for sample in samples:
        digest.update(sample.sample_id.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sample.query.encode("utf-8"))
        digest.update(b"\0")
        for answer in sample.answer_aliases():
            digest.update(answer.encode("utf-8"))
            digest.update(b"\0")
    return digest.hexdigest()
