from __future__ import annotations

import re
from dataclasses import dataclass

from rag_context_compressor.datasets import DocumentRecord, PassageRecord


TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+")


@dataclass(slots=True)
class RankedDocument:
    document: DocumentRecord
    score: float


@dataclass(slots=True)
class RankedPassage:
    doc_id: str
    passage: PassageRecord
    score: float


def tokenize(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_PATTERN.findall(text)}


class LexicalReranker:
    """A deterministic reranker based on term overlap for local baselines."""

    def rank_documents(
        self, query: str, documents: list[DocumentRecord]
    ) -> list[RankedDocument]:
        query_terms = tokenize(query)
        ranked = [
            RankedDocument(document=document, score=self._score(query_terms, document.text))
            for document in documents
        ]
        return sorted(ranked, key=lambda item: item.score, reverse=True)

    def rank_passages(
        self, query: str, documents: list[DocumentRecord]
    ) -> list[RankedPassage]:
        query_terms = tokenize(query)
        ranked: list[RankedPassage] = []
        for document in documents:
            for passage in document.passages:
                ranked.append(
                    RankedPassage(
                        doc_id=document.doc_id,
                        passage=passage,
                        score=self._score(query_terms, passage.text),
                    )
                )
        return sorted(ranked, key=lambda item: item.score, reverse=True)

    def _score(self, query_terms: set[str], text: str) -> float:
        if not text.strip():
            return 0.0
        return float(len(query_terms & tokenize(text)))
