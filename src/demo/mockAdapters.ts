import type {
  Chunker,
  Compressor,
  EvidenceAssembler,
  LLMClient,
  LLMRequest,
  LLMResponse,
  PolicyRouter,
  Reranker,
} from "../core/interfaces.js";
import type {
  Document,
  Evidence,
  EvidenceBlock,
  Passage,
  QueryMeta,
  RetrievalStats,
  RouteDecision,
} from "../core/types.js";

function tokenize(text: string): string[] {
  return text
    .toLowerCase()
    .split(/[^a-z0-9\u4e00-\u9fff]+/u)
    .map((token) => token.trim())
    .filter(Boolean);
}

function scoreOverlap(query: string, candidate: string): number {
  const queryTokens = new Set(tokenize(query));
  const candidateTokens = tokenize(candidate);
  if (queryTokens.size === 0 || candidateTokens.length === 0) {
    return 0;
  }

  let hits = 0;
  for (const token of candidateTokens) {
    if (queryTokens.has(token)) {
      hits += 1;
    }
  }

  return hits / candidateTokens.length;
}

function bestSentence(query: string, text: string): string {
  const sentences = text.split(/(?<=[。！？.!?])\s*/u).map((sentence) => sentence.trim()).filter(Boolean);
  if (sentences.length === 0) {
    return text.trim();
  }

  let best = sentences[0] ?? text.trim();
  let bestScore = -1;
  for (const sentence of sentences) {
    const score = scoreOverlap(query, sentence);
    if (score > bestScore) {
      best = sentence;
      bestScore = score;
    }
  }
  return best;
}

export class SimpleChunker implements Chunker {
  split(document: Document): Passage[] {
    const parts = document.text
      .split(/\n{2,}/u)
      .map((part) => part.trim())
      .filter(Boolean);

    return parts.map((text, index) => ({
      passageId: `${document.id}_p_${index + 1}`,
      chunkId: `${document.id}_chunk_1`,
      text,
    }));
  }
}

export class KeywordReranker implements Reranker {
  async rerank(query: string, candidates: string[]): Promise<Array<{ id: string; score: number }>> {
    return candidates
      .map((candidate, index) => ({
        id: `candidate_${index + 1}`,
        score: scoreOverlap(query, candidate),
      }))
      .sort((left, right) => right.score - left.score);
  }
}

export class SimpleCompressor implements Compressor {
  async compress(query: string, blocks: EvidenceBlock[]): Promise<Evidence[]> {
    const evidences: Evidence[] = [];
    for (const block of blocks) {
      for (const passage of block.passages.slice(0, 2)) {
        evidences.push({
          evidenceId: `ev_${passage.passageId}`,
          quote: bestSentence(query, passage.text),
          sourceId: passage.chunkId,
          score: passage.score,
        });
      }
    }

    return evidences;
  }
}

export class SimpleEvidenceAssembler implements EvidenceAssembler {
  assemble(query: string, evidences: Evidence[]) {
    const deduped = new Map<string, Evidence>();
    for (const evidence of evidences) {
      const key = `${evidence.sourceId}:${evidence.quote}`;
      if (!deduped.has(key)) {
        deduped.set(key, evidence);
      }
    }

    return {
      query,
      evidences: [...deduped.values()],
    };
  }
}

export class HeuristicRouter implements PolicyRouter {
  route(query: QueryMeta, retrieval: RetrievalStats): RouteDecision {
    const queryType = query.queryType ?? "factoid";
    const strongTopScore = (retrieval.topScore ?? 0) >= 0.25;
    const clearGap = (retrieval.scoreGap ?? 0) >= 0.05;

    if (queryType === "factoid" && strongTopScore && clearGap) {
      return { route: "fast_path", reason: "high confidence factoid" };
    }

    return { route: "quality_path", reason: "needs compression or broader evidence" };
  }
}

export class MockLLMClient implements LLMClient {
  async generate(input: LLMRequest): Promise<LLMResponse> {
    const preview = input.input.slice(0, 240);
    return {
      text: `Mock answer from ${input.model} based on evidence:\n${preview}`,
    };
  }
}
