export type QueryType = "factoid" | "procedure" | "policy" | "comparison" | "multi_hop";

export type RouteKind = "fast_path" | "quality_path";

export interface QueryMeta {
  query: string;
  normalizedQuery?: string;
  queryType?: QueryType;
}

export interface Passage {
  passageId: string;
  chunkId: string;
  text: string;
  score?: number;
}

export interface EvidenceBlock {
  blockId: string;
  passages: Passage[];
}

export interface Evidence {
  evidenceId: string;
  quote: string;
  sourceId: string;
  score?: number;
}

export interface FinalContext {
  query: string;
  evidences: Evidence[];
}

export interface RouteDecision {
  route: RouteKind;
  reason?: string;
}

export interface RetrievalStats {
  candidateCount: number;
  topScore?: number;
  scoreGap?: number;
}

export interface ScoredCandidate {
  id: string;
  score: number;
}

export interface LLMRequest {
  model: string;
  input: string;
}

export interface LLMResponse {
  text: string;
}

export interface LLMChunk {
  text: string;
}

export interface Document {
  id: string;
  text: string;
}

export interface PipelineRun {
  query: QueryMeta;
  route: RouteDecision;
  finalContext: FinalContext;
}

export interface EvaluationReport {
  score: number;
  notes?: string;
}
