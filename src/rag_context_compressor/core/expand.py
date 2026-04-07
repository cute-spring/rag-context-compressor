"""Neighbor expansion over structured passages."""

from __future__ import annotations

from .types import Passage


class NeighborExpander:
    def expand(self, *, seed_passages: list[Passage], all_passages: list[Passage], window: int = 1) -> list[Passage]:
        if not seed_passages:
            return []

        selected: dict[str, Passage] = {}
        seeds = {(passage.chunk_id, passage.doc_id, passage.position) for passage in seed_passages}
        for passage in all_passages:
            for chunk_id, doc_id, position in seeds:
                if passage.chunk_id != chunk_id or passage.doc_id != doc_id:
                    continue
                if abs(passage.position - position) <= window:
                    selected[passage.passage_id] = passage
                    break

        return sorted(selected.values(), key=lambda item: (item.doc_id, item.chunk_id, item.position, item.passage_id))
