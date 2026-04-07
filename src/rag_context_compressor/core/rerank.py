"""Deterministic chunk and passage reranking."""

from __future__ import annotations

from .types import Chunk, Passage, RankedChunk, RankedPassage


class ChunkRanker:
    def rank(self, *, query: str, chunks: list[Chunk], intent: str) -> list[RankedChunk]:
        scored = [
            RankedChunk(chunk=chunk, score=self._score_text(query, chunk.title, chunk.text), rank=index)
            for index, chunk in enumerate(chunks)
        ]
        return sorted(scored, key=lambda item: (-item.score, item.rank))

    @staticmethod
    def _score_text(query: str, *texts: str) -> float:
        query_terms = {term for term in _tokenize(query)}
        if not query_terms:
            return 0.0
        text_terms = set()
        for text in texts:
            text_terms.update(_tokenize(text))
        overlap = len(query_terms & text_terms)
        if overlap == 0:
            return 0.0
        denominator = max(len(query_terms), len(text_terms), 1)
        return round(overlap / denominator, 4)


class PassageRanker:
    def rank(self, *, query: str, passages: list[Passage], intent: str) -> list[RankedPassage]:
        scored = [
            RankedPassage(passage=passage, score=ChunkRanker._score_text(query, passage.title, passage.text), rank=index)
            for index, passage in enumerate(passages)
        ]
        return sorted(scored, key=lambda item: (-item.score, item.rank))


def _tokenize(text: str) -> list[str]:
    lowered = text.lower().strip()
    if not lowered:
        return []
    tokens: list[str] = []
    current = []
    for char in lowered:
        if char.isalnum() or "\u4e00" <= char <= "\u9fff":
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens
