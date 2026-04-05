from __future__ import annotations

from dataclasses import dataclass

from rag_context_compressor.strategies.reranking import tokenize


@dataclass(slots=True)
class CompressedEvidence:
    kept_sentences: list[str]
    compressed_text: str


class ExtractiveCompressor:
    """Keeps high-overlap sentences and preserves short local context."""

    def compress(
        self,
        *,
        query: str,
        candidate_sentences: list[str],
        max_sentences: int = 4,
    ) -> CompressedEvidence:
        query_terms = tokenize(query)
        scored: list[tuple[str, float]] = []

        for sentence in candidate_sentences:
            score = float(len(query_terms & tokenize(sentence)))
            if score > 0:
                scored.append((sentence, score))

        if not scored:
            kept = candidate_sentences[:max_sentences]
            return CompressedEvidence(kept_sentences=kept, compressed_text=" ".join(kept).strip())

        scored.sort(key=lambda item: item[1], reverse=True)
        kept = [sentence for sentence, _ in scored[:max_sentences]]
        return CompressedEvidence(kept_sentences=kept, compressed_text=" ".join(kept).strip())
