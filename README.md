# rag-context-compressor

一个面向大 Chunk RAG 场景的上下文压缩框架，当前目标实现语言为 Python。

## 它解决什么问题

- 大 Chunk 检索后仍有大量低价值内容
- Re-ranking 之后上下文仍然偏脏
- LLM 输入 token 偏高
- 生成答案容易被无关段落干扰

## 核心思路

```text
Chunk Recall -> Chunk Re-rank -> Passage Split -> Passage Re-rank -> Compression -> Evidence Assembly -> Answer
```

## 设计原则

- `provider-agnostic`
- `adapter-first`
- `evidence-first`
- `query-aware`
- `fast path / quality path`

## 实现方向

- 交付目标是 `Python` 版本
- 当前仓库里的 `TypeScript` 代码只作为早期接口草图和 demo 参考
- 后续的 reference implementation、adapter 接入、benchmark 与 trace 都应优先围绕 Python 展开

## 当前包含的文档

- [`PRD`](./PRD.md)
- [`Architecture`](./architecture.md)
- [`Interfaces`](./interfaces.md)
- [`Roadmap`](./roadmap.md)
- [`Python Implementation Plan`](./python-implementation-plan.md)
- [`Testing Strategy`](./testing-strategy.md)
- [`Dependency Strategy`](./dependency-strategy.md)
- [`Evaluation And Open Dataset Plan`](./evaluation-and-datasets-plan.md)
- [`Enterprise RAG Context Compression`](./docs/enterprise-rag-context-compression-cn.md)
- [`Enterprise RAG Docs Index`](./docs/enterprise-rag-docs-index.md)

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
- 仓库中保留了一份 `TypeScript` 原型代码，用于帮助快速讨论 pipeline 形态
- 正式实现目标为 `Python` 版本，当前不再把 TypeScript demo 视为主线交付物
- 已补充 Python 实现计划文档，作为下一阶段开发入口
- 已具备公开数据构建器，可生成：
  - `HotpotQA` benchmark 300 条
  - `FinanceBench` benchmark 150 条
  - `BoolQ` benchmark 200 条
  - mixed benchmark 650 条
  - expanded mixed regression 150 条

## 仓库现状说明

- `package.json` 与 `tsconfig.json` 当前仍服务于历史 `TypeScript` 原型
- 它们暂时保留，仅用于参考与过渡
- 后续主线应补充 Python 项目配置，而不是继续扩展 TypeScript 构建链路

## 当前本地测试栈

- `LLM`: Ollama REST API + `qwen3.5:latest`
- `Reranker`: 待接入独立 REST rerank 服务
- `Embedding`: Ollama REST API + `nomic-embed-text-v2-moe:latest`
- `Vector Store`: `LanceDB`

当前项目中的 Ollama 集成仅保留 REST API 调用路径，不依赖 `ollama` Python SDK、CLI 命令或桌面 App 内部调用。旧的本地 prompt-based rerank 方案已移除。

云端 LLM / rerank API 测试暂不作为当前阶段前置条件。

## 下一步建议

1. 建立 Python 版核心目录与 reference implementation
2. 接入一个真实的 Python `LLM adapter`
3. 接入一个真实的 Python `rerank adapter`
4. 给 Python demo 加上 benchmark 和 trace 输出
