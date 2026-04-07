"""Core rebuilt pipeline from query to answer-window.v2."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from ..core.budget import WindowBudgetPolicy
from ..core.contracts import AnswerWindowBuilder
from ..core.expand import NeighborExpander
from ..core.intent import IntentClassifier
from ..core.rerank import ChunkRanker, PassageRanker
from ..core.splitter import PassageSplitter
from ..core.types import AnswerWindowItem, Chunk, EnhancementDecision, FinalWindow, Passage
from ..judge.protocol import DefaultJudge, JudgeProtocol, JudgeRequest, JudgeTimeoutError
from .fail_soft import fail_soft_response


@dataclass(slots=True)
class CorePipelineConfig:
    enable_enhancement_callback: bool = False
    enhancement_strategy: Any | None = None
    judge_timeout_seconds: float = 3.0
    judge_failure_mode: str = "fail_soft"


class CorePipeline:
    def __init__(
        self,
        *,
        config: CorePipelineConfig | None = None,
        judge: JudgeProtocol | None = None,
        intent_classifier: IntentClassifier | None = None,
        budget_policy: WindowBudgetPolicy | None = None,
        chunk_ranker: ChunkRanker | None = None,
        passage_ranker: PassageRanker | None = None,
        splitter: PassageSplitter | None = None,
        expander: NeighborExpander | None = None,
        builder: AnswerWindowBuilder | None = None,
    ) -> None:
        self.config = config or CorePipelineConfig()
        self.judge = judge or DefaultJudge()
        self.intent_classifier = intent_classifier or IntentClassifier()
        self.budget_policy = budget_policy or WindowBudgetPolicy()
        self.chunk_ranker = chunk_ranker or ChunkRanker()
        self.passage_ranker = passage_ranker or PassageRanker()
        self.splitter = splitter or PassageSplitter()
        self.expander = expander or NeighborExpander()
        self.builder = builder or AnswerWindowBuilder()

    def run(
        self,
        *,
        query: str,
        query_id: str,
        chunks: list[Chunk],
        user_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        user_metadata = dict(user_metadata or {})
        classification = self.intent_classifier.classify(query)
        intent = classification.intent
        budget = self.budget_policy.for_intent(intent)
        raw_chunk_ids = [chunk.chunk_id for chunk in chunks]

        ranked_chunks = self.chunk_ranker.rank(query=query, chunks=chunks, intent=intent)
        selection_fallback = False
        selected_ranked_chunks = [item for item in ranked_chunks if item.score >= budget.relevance_threshold][
            : budget.window_cap
        ]
        selected_chunks = [item.chunk for item in selected_ranked_chunks]
        if not selected_chunks and ranked_chunks:
            selected_ranked_chunks = [ranked_chunks[0]]
            selected_chunks = [ranked_chunks[0].chunk]
            selection_fallback = True

        passages = self.splitter.split(selected_chunks)
        ranked_passages = self.passage_ranker.rank(query=query, passages=passages, intent=intent)
        selected_ranked_passages = [item for item in ranked_passages if item.score >= budget.relevance_threshold][
            : budget.window_cap
        ]
        seed_passages = [item.passage for item in selected_ranked_passages]
        if not seed_passages and ranked_passages:
            selected_ranked_passages = [ranked_passages[0]]
            seed_passages = [ranked_passages[0].passage]
            selection_fallback = True
        expanded_passages = self.expander.expand(seed_passages=seed_passages, all_passages=passages, window=1)

        if not expanded_passages and passages:
            expanded_passages = passages[: budget.window_cap]

        retained_chunk_ids = list(dict.fromkeys(item.chunk_id for item in selected_chunks))
        filtered_chunk_ids = [chunk_id for chunk_id in raw_chunk_ids if chunk_id not in retained_chunk_ids]
        raw_passage_ids = [passage.passage_id for passage in passages]
        retained_passage_ids = [passage.passage_id for passage in expanded_passages]
        filtered_passage_ids = [passage_id for passage_id in raw_passage_ids if passage_id not in retained_passage_ids]

        items = [self._build_item(passage, chunks, user_metadata) for passage in expanded_passages]
        window_text = " ".join(item.passage_text for item in items).strip()
        window_mode = "core"
        trace: dict[str, Any] = {
            "intent": intent,
            "secondary_intents": classification.secondary_intents,
            "route_reason": "core path",
            "window_budget": {
                "relevance_threshold": budget.relevance_threshold,
                "window_cap": budget.window_cap,
                "keep_neighbor_bias": budget.keep_neighbor_bias,
            },
            "retrieved_doc_scores": [
                {"chunk_id": ranked.chunk.chunk_id, "score": ranked.score, "rank": ranked.rank}
                for ranked in ranked_chunks
            ],
            "ranked_passage_scores": [
                {"passage_id": ranked.passage.passage_id, "score": ranked.score, "rank": ranked.rank}
                for ranked in ranked_passages
            ],
            "degraded": False,
            "selection_fallback": selection_fallback,
            "filter_audit": {
                "filter_strategy": "threshold_then_neighbor_expand",
                "raw_chunk_ids": raw_chunk_ids,
                "retained_chunk_ids": retained_chunk_ids,
                "filtered_chunk_ids": filtered_chunk_ids,
                "raw_passage_ids": raw_passage_ids,
                "retained_passage_ids": retained_passage_ids,
                "filtered_passage_ids": filtered_passage_ids,
                "chunk_reasons": [
                    {
                        "chunk_id": ranked.chunk.chunk_id,
                        "score": ranked.score,
                        "threshold": budget.relevance_threshold,
                        "reason": "fallback_best_chunk" if selection_fallback and ranked is ranked_chunks[0] else (
                            "score_above_threshold" if ranked in selected_ranked_chunks else "score_below_threshold"
                        ),
                    }
                    for ranked in ranked_chunks
                ],
                "passage_reasons": [
                    {
                        "passage_id": ranked.passage.passage_id,
                        "score": ranked.score,
                        "threshold": budget.relevance_threshold,
                        "reason": "fallback_best_passage" if selection_fallback and ranked is ranked_passages[0] else (
                            "score_above_threshold" if ranked in selected_ranked_passages else "score_below_threshold"
                        ),
                    }
                    for ranked in ranked_passages
                ],
            },
        }

        judge_response = self._evaluate_judge(query=query, query_id=query_id, intent=intent, chunks=chunks, window_text=window_text, trace=trace)
        trace["judge_status"] = judge_response.judge_status
        trace["judge_result"] = judge_response.verdict
        trace["judge_reason"] = judge_response.reason

        if judge_response.judge_status == "timeout":
            window_mode = "degraded"
            trace["degraded"] = True
            trace["verification_state"] = "degraded"
        else:
            trace["verification_state"] = "verified"

        window = FinalWindow(
            query_id=query_id,
            query=query,
            intent=intent,
            window_mode=window_mode,
            window_text=window_text,
            items=items,
            trace=trace,
        )

        enhancement_decision = self._decide_enhancement(
            query=query,
            intent=intent,
            chunks=chunks,
            passages=expanded_passages,
            window=window,
            trace=trace,
        )
        trace["enhancement_decision"] = asdict(enhancement_decision)
        return self.builder.build(window)

    def _evaluate_judge(
        self,
        *,
        query: str,
        query_id: str,
        intent: str,
        chunks: list[Chunk],
        window_text: str,
        trace: dict[str, Any],
    ):
        request = JudgeRequest(
            query=query,
            intent=intent,
            original_chunks=[chunk.text for chunk in chunks],
            candidate_window=window_text,
            query_id=query_id,
            trace=trace,
        )
        try:
            response = self.judge.evaluate(request)
        except JudgeTimeoutError as exc:
            if self.config.judge_failure_mode != "fail_soft":
                raise
            response = fail_soft_response(error=exc, trace=trace)
        except Exception as exc:
            if self.config.judge_failure_mode != "fail_soft":
                raise
            response = fail_soft_response(error=exc, trace=trace)
        return response

    def _decide_enhancement(
        self,
        *,
        query: str,
        intent: str,
        chunks: list[Chunk],
        passages: list[Passage],
        window: FinalWindow,
        trace: dict[str, Any],
    ) -> EnhancementDecision:
        if not self.config.enable_enhancement_callback or self.config.enhancement_strategy is None:
            return EnhancementDecision(
                should_enhance=False,
                reason="callback disabled",
                action="keep",
            )
        decision = self.config.enhancement_strategy.decide(
            query=query,
            intent=intent,
            chunks=chunks,
            passages=passages,
            window=window,
            trace=trace,
        )
        if not isinstance(decision, EnhancementDecision):
            raise TypeError("enhancement strategy must return EnhancementDecision")
        return decision

    def _build_item(self, passage: Passage, chunks: list[Chunk], user_metadata: dict[str, Any]) -> AnswerWindowItem:
        chunk = next((candidate for candidate in chunks if candidate.chunk_id == passage.chunk_id and candidate.doc_id == passage.doc_id), None)
        chunk_metadata = dict(chunk.metadata) if chunk is not None else {}
        return AnswerWindowItem(
            item_id=passage.passage_id,
            doc_id=passage.doc_id,
            chunk_id=passage.chunk_id,
            passage_id=passage.passage_id,
            title=passage.title,
            passage_text=passage.text,
            chunk_metadata=chunk_metadata,
            passage_metadata={**dict(passage.metadata), "position": passage.position},
            user_metadata=dict(user_metadata),
        )
