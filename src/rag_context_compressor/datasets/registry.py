from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .loader import DatasetLoader, FinanceBenchLoader, HotpotQALoader, JsonlDatasetLoader
from .schema import EvaluationSample


@dataclass(slots=True)
class DatasetRegistryEntry:
    name: str
    loader: DatasetLoader
    path_hint: str | None = None
    description: str | None = None


class DatasetRegistry:
    """Maps dataset names to loader implementations and default paths."""

    def __init__(self) -> None:
        self._entries: dict[str, DatasetRegistryEntry] = {}

    def register(
        self,
        name: str,
        loader: DatasetLoader,
        *,
        path_hint: str | None = None,
        description: str | None = None,
    ) -> None:
        self._entries[name] = DatasetRegistryEntry(
            name=name,
            loader=loader,
            path_hint=path_hint,
            description=description,
        )

    def get(self, name: str) -> DatasetRegistryEntry:
        try:
            return self._entries[name]
        except KeyError as exc:
            raise KeyError(f"Dataset '{name}' is not registered") from exc

    def names(self) -> list[str]:
        return sorted(self._entries)

    def load(self, name: str, path: str | Path | None = None) -> list[EvaluationSample]:
        entry = self.get(name)
        if path is None:
            if not entry.path_hint:
                raise ValueError(f"Dataset '{name}' requires an explicit path")
            path = entry.path_hint
        return entry.loader.load(path)


def build_default_registry() -> DatasetRegistry:
    registry = DatasetRegistry()
    registry.register(
        "normalized_jsonl",
        JsonlDatasetLoader(),
        description="Normalized JSONL evaluation data that already matches the internal schema.",
    )
    registry.register(
        "hotpotqa",
        HotpotQALoader(),
        description="HotpotQA raw JSON converted into the internal evaluation schema.",
    )
    registry.register(
        "financebench",
        FinanceBenchLoader(),
        description="FinanceBench raw JSONL or JSON converted into the internal evaluation schema.",
    )
    return registry
