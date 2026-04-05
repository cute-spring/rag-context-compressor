from __future__ import annotations

from rag_context_compressor.datasets import DocumentRecord
from rag_context_compressor.strategies.reranking import RankedPassage


def expand_ranked_passages_with_neighbors(
    ranked_passages: list[RankedPassage],
    documents: list[DocumentRecord],
    *,
    window: int = 1,
    top_k_seed_passages: int = 3,
) -> list[RankedPassage]:
    """Expand top-ranked passages with local neighbors from the same document."""

    document_map = {document.doc_id: document for document in documents}
    selected: list[RankedPassage] = []
    seen_ids: set[str] = set()

    for ranked in ranked_passages[:top_k_seed_passages]:
        document = document_map.get(ranked.doc_id)
        if not document:
            continue

        sentence_index = ranked.passage.metadata.get("sentence_index")
        if sentence_index is None:
            evidence_id = f"{ranked.doc_id}:{ranked.passage.passage_id}"
            if evidence_id not in seen_ids:
                selected.append(ranked)
                seen_ids.add(evidence_id)
            continue

        lower = max(0, int(sentence_index) - window)
        upper = min(len(document.passages) - 1, int(sentence_index) + window)

        for neighbor_index in range(lower, upper + 1):
            passage = document.passages[neighbor_index]
            evidence_id = f"{ranked.doc_id}:{passage.passage_id}"
            if evidence_id in seen_ids:
                continue
            selected.append(
                RankedPassage(
                    doc_id=ranked.doc_id,
                    passage=passage,
                    score=ranked.score if neighbor_index == sentence_index else max(ranked.score - 0.25, 0.0),
                )
            )
            seen_ids.add(evidence_id)

    return selected
