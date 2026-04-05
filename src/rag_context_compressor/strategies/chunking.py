from __future__ import annotations

import re

from rag_context_compressor.datasets import DocumentRecord, PassageRecord


SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[.!?])\s+")


class SentenceChunker:
    """A minimal chunker that converts document text into sentence-level passages."""

    def split_documents(self, documents: list[DocumentRecord]) -> list[DocumentRecord]:
        normalized: list[DocumentRecord] = []
        for document in documents:
            if document.passages:
                normalized.append(document)
                continue

            sentences = [
                sentence.strip()
                for sentence in SENTENCE_SPLIT_PATTERN.split(document.text.strip())
                if sentence.strip()
            ]
            passages = [
                PassageRecord(
                    passage_id=f"{document.doc_id}:p{index}",
                    text=sentence,
                    title=document.title,
                    metadata={"sentence_index": index},
                )
                for index, sentence in enumerate(sentences)
            ]
            normalized.append(
                DocumentRecord(
                    doc_id=document.doc_id,
                    title=document.title,
                    text=document.text,
                    passages=passages,
                    metadata=document.metadata,
                )
            )
        return normalized
