"""Dataset schema and loader interfaces for evaluation."""

from .loader import (
    DatasetLoader,
    FinanceBenchLoader,
    HotpotQALoader,
    JsonlDatasetLoader,
    load_jsonl_dataset,
    sample_from_boolq_payload,
    sample_from_financebench_payload,
    sample_from_hotpotqa_payload,
)
from .normalize_hotpotqa import normalize_hotpotqa_to_jsonl
from .public_eval_builder import PublicEvalBuildSummary, build_public_eval_sets
from .regression import build_regression_subset
from .registry import DatasetRegistry, DatasetRegistryEntry, build_default_registry
from .schema import (
    DocumentRecord,
    EvaluationSample,
    EvidenceRecord,
    PassageRecord,
    QrelRecord,
)

__all__ = [
    "DatasetLoader",
    "DatasetRegistry",
    "DatasetRegistryEntry",
    "DocumentRecord",
    "EvaluationSample",
    "EvidenceRecord",
    "FinanceBenchLoader",
    "HotpotQALoader",
    "JsonlDatasetLoader",
    "PassageRecord",
    "PublicEvalBuildSummary",
    "QrelRecord",
    "build_regression_subset",
    "build_public_eval_sets",
    "build_default_registry",
    "load_jsonl_dataset",
    "normalize_hotpotqa_to_jsonl",
    "sample_from_boolq_payload",
    "sample_from_financebench_payload",
    "sample_from_hotpotqa_payload",
]
