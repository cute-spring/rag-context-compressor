# 企业 RAG 文档导航

## 主入口

- [`OpenAI 企业客服 RAG 模板`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-template.md) - 选型与决策
- [`OpenAI 企业客服 RAG 示例与实现`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-examples.md) - request/response、summary、retrieval、Python 骨架
- [`OpenAI 企业客服 RAG Python Orchestrator`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-orchestrator-python.md) - 可运行的 Python 编排骨架
- [`OpenAI 企业客服 RAG TypeScript Orchestrator`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-orchestrator-typescript.md) - 可运行的 TypeScript 编排骨架
- [`Claude Code 长期记忆经验与企业客服 RAG 推荐方案`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/claude-code-long-memory-lessons-and-recommendations.md) - Claude Code 源码经验与迁移建议
- [`Claude Code 长期记忆速查表`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/claude-code-long-memory-cheatsheet.md) - 快速回顾
- [`企业内部 RAG 大 Chunk 场景下的上下文压缩方案`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/enterprise-rag-context-compression-cn.md) - 大 Chunk 提纯与证据压缩建议

## 推荐顺序

1. 先看 [`OpenAI 企业客服 RAG 模板`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-template.md)
2. 再看 [`Claude Code 长期记忆经验与企业客服 RAG 推荐方案`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/claude-code-long-memory-lessons-and-recommendations.md)
3. 然后看 [`OpenAI 企业客服 RAG 示例与实现`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-examples.md)
4. 再看 [`OpenAI 企业客服 RAG Python Orchestrator`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/openai-enterprise-customer-service-rag-orchestrator-python.md)
5. 当前 `rag-context-compressor` 项目落地方向以 Python 为主，TypeScript Orchestrator 可仅作为补充参考
6. 最后用 [`Claude Code 长期记忆速查表`](/Users/gavinzhang/ws-ai-recharge-2026/claude-code/docs/claude-code-long-memory-cheatsheet.md) 做回顾

## 核心结论

- 默认推荐：`hybrid rolling window + summary + latest retrieval/tool result`
- 简化方案：`previous_response_id`
- 长期记忆关键：`summary`、retrieval 裁剪、compaction、token budget
- 跨模型场景：优先 application-managed
