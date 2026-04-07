# rag-context-compressor

一个面向大 Chunk RAG 场景的证据提纯引擎，当前目标实现语言为 Python。

它不是一个完整的 RAG 框架，也不负责一阶段召回或最终答案生成；它的职责边界是把上游已经召回的 context 提纯成可消费的 compressed evidence。

## 它解决什么问题

- 大 Chunk 检索后仍有大量低价值内容
- Re-ranking 之后上下文仍然偏脏
- LLM 输入 token 偏高
- 生成答案容易被无关段落干扰

## 核心思路

```text
Chunk Recall -> Chunk Re-rank -> Passage Split -> Passage Re-rank -> Compression -> Evidence Assembly -> Compressed Evidence Output
```

## 项目定位

- 核心定位：独立的 `retrieval post-processing / evidence compression engine`
- 核心输入：上游已经召回的 `documents / chunks / passages`
- 核心输出：标准化、可追溯、适合下游消费的 `compressed evidence output`
- 核心价值：不是“帮你找资料”，而是“把找回来的资料提纯成高密度证据”

## 明确边界

本项目负责：

- chunk / passage filtering
- reranking
- passage split
- neighbor expansion
- extractive compression
- evidence assembly
- compressed evidence output contract
- trace / evaluation

本项目不负责：

- embedding 生成
- vector store 管理
- first-stage retrieval / recall
- 最终答案生成
- 最终回答措辞
- 面向终端用户的 response synthesis

`EmbeddingProvider`、`VectorStore`、`retrieval adapter` 如果存在，应被视为参考接入层、集成示例或测试配套件，而不是本项目的核心交付物。

## 设计原则

- `provider-agnostic`
- `adapter-first`
- `evidence-first`
- `query-aware`
- `fast path / quality path`

## 实现方向

- 交付目标是 `Python` 版本
- 早期 `TypeScript` 原型与构建链路已清理，不再保留为活跃噪音
- 后续的 reference implementation、adapter 接入、benchmark 与 trace 都应优先围绕 Python 展开

## 当前包含的文档

- [`Documentation Hub`](./docs/README.md)
- [`Eval Data README`](./eval_data/README.md)
- [`Evaluation Reports`](./docs/03-reports/README.md)

## 快速开始

当前文档已切换为 Python 实现导向，运行方式将在 Python 版本落地后补齐。

当前已经可以生成公开评测集：

```bash
./.venv/bin/python -m rag_context_compressor.cli.build_public_eval \
  --output-root eval_data \
  --hotpotqa-limit 300 \
  --financebench-limit 150 \
  --boolq-limit 200 \
  --regression-per-dataset 50
```

## 当前实现状态

- 已完成需求、架构、接口与路线图文档
- 早期 `TypeScript` 原型代码、`package.json` 和 `tsconfig.json` 已移除
- 正式实现目标为 `Python` 版本
- 已补充 Python 实现计划文档，作为下一阶段开发入口
- 已具备公开数据构建器，可生成：
  - `HotpotQA` benchmark 300 条
  - `FinanceBench` benchmark 150 条
  - `BoolQ` benchmark 200 条
  - mixed benchmark 650 条
  - expanded mixed regression 150 条

## 仓库现状说明

- 仓库已清理历史 `TypeScript` 原型与 Node 构建链路
- 后续主线完全围绕 Python 目录结构、评测与数据集展开

## 当前本地集成测试栈

- `LLM`: Ollama REST API + `qwen3.5:latest`
- `Reranker`: 独立 REST rerank 服务
- `Embedding`: Ollama REST API + `nomic-embed-text-v2-moe:latest`
- `Vector Store`: `LanceDB`

这些组件只用于本地集成验证和参考接入，不代表本项目要演进为完整 RAG runtime。当前项目中的 Ollama 集成仅保留 REST API 调用路径，不依赖 `ollama` Python SDK、CLI 命令或桌面 App 内部调用。当前正式 rerank 集成以独立 REST 服务为准，并支持 `fail-open` 与 `strict` 两种运行模式。

云端 LLM / rerank API 测试暂不作为当前阶段前置条件。

更完整的验证分层、验收标准和测试流程见 [`Testing Strategy`](./docs/02-evaluation/testing-strategy.md)。

## 下一步建议

1. 从 [`Documentation Hub`](./docs/README.md) 进入分层文档
2. 固化 compressed evidence output contract 与 schema versioning
3. 补齐 strict mode、health check、trace 与 production-style guardrails
4. 进一步强化 compression / evidence assembly 的质量上限
5. 扩充中文企业场景评测集与 CI 门禁
