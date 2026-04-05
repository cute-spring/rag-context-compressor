from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from rag_context_compressor.adapters import RerankServiceClient
from rag_context_compressor.datasets import EvaluationSample, load_jsonl_dataset
from rag_context_compressor.eval import PredictionRecord
from rag_context_compressor.strategies.answer_synthesis import RuleBasedAnswerSynthesizer
from rag_context_compressor.strategies.chunking import SentenceChunker
from rag_context_compressor.strategies.compression import ExtractiveCompressor
from rag_context_compressor.strategies.evidence_assembly import EvidenceAssembler
from rag_context_compressor.strategies.neighbor_expansion import expand_ranked_passages_with_neighbors
from rag_context_compressor.strategies.reranking import LexicalReranker, RankedPassage


@dataclass(slots=True)
class MockPipelineConfig:
    top_k_docs: int = 3
    top_k_passages: int = 3
    min_passage_score: float = 1.0
    neighbor_window: int = 1
    top_k_seed_passages: int = 2
    max_compressed_sentences: int = 4
    rerank_base_url: str | None = None


def run_mock_pipeline(
    samples: list[EvaluationSample], config: MockPipelineConfig | None = None
) -> list[PredictionRecord]:
    cfg = config or MockPipelineConfig()
    chunker = SentenceChunker()
    reranker = LexicalReranker()
    assembler = EvidenceAssembler()
    compressor = ExtractiveCompressor()
    synthesizer = RuleBasedAnswerSynthesizer()
    rerank_client = (
        RerankServiceClient(base_url=cfg.rerank_base_url) if cfg.rerank_base_url else None
    )
    predictions: list[PredictionRecord] = []

    for sample in samples:
        normalized_documents = chunker.split_documents(sample.documents)
        ranked_documents = reranker.rank_documents(sample.query, normalized_documents)
        top_documents = [item.document for item in ranked_documents[: cfg.top_k_docs]]
        retrieved_ids = [document.doc_id for document in top_documents]

        ranked_passages = reranker.rank_passages(sample.query, top_documents)
        if rerank_client is not None:
            ranked_passages = _rerank_passages_with_service(
                query=sample.query,
                ranked_passages=ranked_passages,
                rerank_client=rerank_client,
            )
        expanded_passages = expand_ranked_passages_with_neighbors(
            ranked_passages,
            top_documents,
            window=cfg.neighbor_window,
            top_k_seed_passages=cfg.top_k_seed_passages,
        )
        assembled = assembler.assemble(
            expanded_passages or ranked_passages,
            top_documents,
            top_k_passages=cfg.top_k_passages,
            min_score=cfg.min_passage_score,
        )
        compressed = compressor.compress(
            query=sample.query,
            candidate_sentences=assembled.candidate_sentences,
            max_sentences=cfg.max_compressed_sentences,
        )
        synthesized_answer = synthesizer.synthesize(
            query=sample.query,
            evidence_text=compressed.compressed_text or assembled.answer_text,
        )

        predictions.append(
            PredictionRecord(
                sample_id=sample.sample_id,
                retrieved_ids=retrieved_ids,
                predicted_evidence_ids=assembled.evidence_ids,
                predicted_answer=synthesized_answer,
            )
        )

    return predictions


def write_predictions_jsonl(
    predictions: list[PredictionRecord], output_path: str | Path
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for prediction in predictions:
            payload = {
                "sample_id": prediction.sample_id,
                "retrieved_ids": list(prediction.retrieved_ids),
                "predicted_evidence_ids": list(prediction.predicted_evidence_ids),
                "predicted_answer": prediction.predicted_answer,
            }
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
    return path


def run_mock_pipeline_from_jsonl(
    input_path: str | Path,
    output_path: str | Path,
    config: MockPipelineConfig | None = None,
) -> Path:
    samples = load_jsonl_dataset(input_path)
    predictions = run_mock_pipeline(samples, config=config)
    return write_predictions_jsonl(predictions, output_path)


def _rerank_passages_with_service(
    *,
    query: str,
    ranked_passages: list[RankedPassage],
    rerank_client: RerankServiceClient,
) -> list[RankedPassage]:
    documents = [item.passage.text for item in ranked_passages]
    reranked = rerank_client.rerank(query=query, documents=documents)
    rescored = [
        RankedPassage(
            doc_id=ranked_passages[item.index].doc_id,
            passage=ranked_passages[item.index].passage,
            score=item.score,
        )
        for item in reranked
        if 0 <= item.index < len(ranked_passages)
    ]
    if rescored:
        return rescored
    return ranked_passages
