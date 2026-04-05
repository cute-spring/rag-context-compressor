import type {
  Document,
  Evidence,
  EvidenceBlock,
  EvaluationReport,
  FinalContext,
  LLMChunk,
  LLMRequest,
  LLMResponse,
  Passage,
  PipelineRun,
  QueryMeta,
  RetrievalStats,
  RouteDecision,
  ScoredCandidate,
} from "./types.js";

export interface LLMClient {
  generate(input: LLMRequest): Promise<LLMResponse>;
  stream?(input: LLMRequest): AsyncIterable<LLMChunk>;
}

export interface Reranker {
  rerank(query: string, candidates: string[]): Promise<ScoredCandidate[]>;
}

export interface Chunker {
  split(document: Document): Passage[];
}

export interface Compressor {
  compress(query: string, blocks: EvidenceBlock[]): Promise<Evidence[]>;
}

export interface EvidenceAssembler {
  assemble(query: string, evidences: Evidence[]): FinalContext;
}

export interface PolicyRouter {
  route(query: QueryMeta, retrieval: RetrievalStats): RouteDecision;
}

export interface Evaluator {
  evaluate(run: PipelineRun): Promise<EvaluationReport> | EvaluationReport;
}
