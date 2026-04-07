"""Structured passage splitting for a ranked chunk."""

from __future__ import annotations

import re

from .types import Chunk, Passage


class PassageSplitter:
    """Split chunks into sentence-like passages with stable ids."""

    _sentence_splitter = re.compile(r"[^。！？!?\.]+[。！？!?\.]?")

    def split(self, chunks: list[Chunk]) -> list[Passage]:
        passages: list[Passage] = []
        for chunk in chunks:
            sentences = self._split_text(chunk.text)
            for position, sentence in enumerate(sentences):
                passages.append(
                    Passage(
                        passage_id=f"{chunk.chunk_id}:p{position}",
                        chunk_id=chunk.chunk_id,
                        doc_id=chunk.doc_id,
                        text=sentence,
                        title=chunk.title,
                        position=position,
                        metadata=dict(chunk.metadata),
                    )
                )
        return passages

    def _split_text(self, text: str) -> list[str]:
        cleaned = text.strip()
        if not cleaned:
            return [""]

        parts = [part.strip() for part in self._sentence_splitter.findall(cleaned) if part.strip()]
        return parts or [cleaned]
