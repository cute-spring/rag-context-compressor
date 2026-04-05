import type {
  Compressor,
  EvidenceAssembler,
  PolicyRouter,
  QueryMeta,
  Reranker,
  Chunker,
} from "./core/interfaces.js";
import type {
  Document,
  Evidence,
  EvidenceBlock,
  FinalContext,
  RetrievalStats,
} from "./core/types.js";

export interface PipelineDeps {
  chunker: Chunker;
  reranker: Reranker;
  compressor: Compressor;
  assembler: EvidenceAssembler;
  router: PolicyRouter;
}

export class RagContextCompressionPipeline {
  constructor(private readonly deps: PipelineDeps) {}

  async run(query: QueryMeta, document: Document): Promise<FinalContext> {
    const passages = this.deps.chunker.split(document);
    const scores = await this.deps.reranker.rerank(
      query.normalizedQuery ?? query.query,
      passages.map((passage) => passage.text),
    );

    const retrieval: RetrievalStats = {
      candidateCount: scores.length,
      topScore: scores[0]?.score,
      scoreGap: scores.length > 1 ? scores[0]!.score - scores[1]!.score : undefined,
    };

    const route = this.deps.router.route(query, retrieval);
    const scoreByIndex = new Map<number, number>();
    for (const scored of scores) {
      const match = scored.id.match(/(\d+)$/u);
      if (match) {
        scoreByIndex.set(Number(match[1]) - 1, scored.score);
      }
    }

    const rankedPassages = passages
      .map((passage, index) => ({
        ...passage,
        score: scoreByIndex.get(index) ?? 0,
      }))
      .sort((left, right) => (right.score ?? 0) - (left.score ?? 0));

    if (route.route === "fast_path") {
      const evidences = this.passagesToEvidences(rankedPassages.slice(0, 3));
      return this.deps.assembler.assemble(query.query, evidences);
    }

    const blocks: EvidenceBlock[] = this.groupIntoBlocks(rankedPassages.slice(0, 6));
    const evidences = await this.deps.compressor.compress(query.query, blocks);
    return this.deps.assembler.assemble(query.query, evidences);
  }

  private passagesToEvidences(passages: Array<{ passageId: string; chunkId: string; text: string; score?: number }>): Evidence[] {
    return passages.map((passage) => ({
      evidenceId: `ev_${passage.passageId}`,
      quote: this.firstSentence(passage.text),
      sourceId: passage.chunkId,
      score: passage.score,
    }));
  }

  private groupIntoBlocks(passages: Array<{ passageId: string; chunkId: string; text: string; score?: number }>): EvidenceBlock[] {
    const byChunk = new Map<string, typeof passages>();
    for (const passage of passages) {
      const current = byChunk.get(passage.chunkId) ?? [];
      current.push(passage);
      byChunk.set(passage.chunkId, current);
    }

    return [...byChunk.entries()].map(([chunkId, items], index) => ({
      blockId: `block_${index}_${chunkId}`,
      passages: items.map((item) => ({
        passageId: item.passageId,
        chunkId: item.chunkId,
        text: item.text,
        score: item.score,
      })),
    }));
  }

  private firstSentence(text: string): string {
    const trimmed = text.trim();
    const match = trimmed.match(/[^。！？.!?]+[。！？.!?]?/);
    return match?.[0]?.trim() ?? trimmed;
  }
}
