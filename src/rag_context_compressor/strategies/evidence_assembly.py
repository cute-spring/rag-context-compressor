from __future__ import annotations

from dataclasses import dataclass

from rag_context_compressor.datasets import DocumentRecord
from rag_context_compressor.strategies.reranking import RankedPassage


@dataclass(slots=True)
class AssembledEvidence:
    evidence_ids: list[str]
    answer_text: str
    candidate_sentences: list[str]


class EvidenceAssembler:
    """Deduplicates ranked passages and assembles a baseline evidence answer."""

    def assemble(
        self,
        ranked_passages: list[RankedPassage],
        documents: list[DocumentRecord],
        *,
        top_k_passages: int = 3,
        min_score: float = 1.0,
    ) -> AssembledEvidence:
        selected: list[RankedPassage] = []
        seen_ids: set[str] = set()

        for item in ranked_passages:
            evidence_id = f"{item.doc_id}:{item.passage.passage_id}"
            if evidence_id in seen_ids:
                continue
            if item.score < min_score:
                continue
            selected.append(item)
            seen_ids.add(evidence_id)
            if len(selected) >= top_k_passages:
                break

        if not selected and documents:
            fallback_document = documents[0]
            fallback_passages = fallback_document.passages[:top_k_passages]
            fallback_text = " ".join(
                passage.text for passage in fallback_passages if passage.text.strip()
            ).strip() or fallback_document.text.strip()
            fallback_ids = [
                f"{fallback_document.doc_id}:{passage.passage_id}"
                for passage in fallback_passages
            ]
            fallback_sentences = [passage.text for passage in fallback_passages if passage.text.strip()]
            return AssembledEvidence(
                evidence_ids=fallback_ids,
                answer_text=fallback_text,
                candidate_sentences=fallback_sentences or ([fallback_text] if fallback_text else []),
            )

        answer_text = " ".join(item.passage.text for item in selected).strip()
        evidence_ids = [f"{item.doc_id}:{item.passage.passage_id}" for item in selected]
        candidate_sentences = [item.passage.text for item in selected]
        return AssembledEvidence(
            evidence_ids=evidence_ids,
            answer_text=answer_text,
            candidate_sentences=candidate_sentences,
        )
