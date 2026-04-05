import { RagContextCompressionPipeline } from "./pipeline.js";
import { HeuristicRouter, KeywordReranker, MockLLMClient, SimpleChunker, SimpleCompressor, SimpleEvidenceAssembler } from "./demo/mockAdapters.js";
import type { Document, QueryMeta } from "./core/types.js";

const demoDocument: Document = {
  id: "demo-policy-001",
  text: [
    "跨部门权限申请需要满足正式员工身份，并且最近 6 个月绩效没有 C 及以下记录。",
    "申请流程为：员工先在系统中提交申请，再由直属主管审核，最后由目标部门负责人确认。",
    "如果涉及敏感数据访问，还需要额外通过信息安全审批。",
    "审批时效通常为 3 个工作日，复杂场景可能延长。",
  ].join("\n\n"),
};

const demoQuery: QueryMeta = {
  query: "跨部门权限申请需要哪些前置条件和流程？",
  queryType: "procedure",
  normalizedQuery: "跨部门权限申请 前置条件 流程",
};

async function main() {
  const pipeline = new RagContextCompressionPipeline({
    chunker: new SimpleChunker(),
    reranker: new KeywordReranker(),
    compressor: new SimpleCompressor(),
    assembler: new SimpleEvidenceAssembler(),
    router: new HeuristicRouter(),
  });

  const context = await pipeline.run(demoQuery, demoDocument);
  const llm = new MockLLMClient();
  const answer = await llm.generate({
    model: "mock-llm",
    input: JSON.stringify(context, null, 2),
  });

  console.log("# Route");
  console.log(demoQuery.queryType);
  console.log("");
  console.log("# Evidence Context");
  console.log(JSON.stringify(context, null, 2));
  console.log("");
  console.log("# Answer");
  console.log(answer.text);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
