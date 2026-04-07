# Python Implementation Plan

## Goal

为 `rag-context-compressor` 提供一个 Python-first 的 reference implementation，用于在企业 RAG 场景下把大 Chunk 检索结果压缩为证据级上下文。

## Implementation Principles

- 先做可运行的最小闭环，再逐步引入真实 adapter
- 保持 `provider-agnostic` 与 `adapter-first`
- 默认优先抽取式压缩，不做自由摘要
- 先保证可解释性、trace 与评测接口，再追求复杂策略
- 小模型抽取式压缩只作为条件触发的增强能力，不作为所有请求的默认步骤

## Recommended Package Layout

```text
rag_context_compressor/
  pyproject.toml
  README.md
  src/
    rag_context_compressor/
      __init__.py
      core/
        types.py
        interfaces.py
        pipeline.py
      strategies/
        chunking.py
        reranking.py
        compression.py
        evidence_assembly.py
        routing.py
      adapters/
        reranker/
        embeddings/
      telemetry/
        trace.py
        token_stats.py
      cli/
        main.py
  tests/
    test_pipeline.py
    test_chunking.py
    test_compression.py
  examples/
    mock_demo.py
```

## Packaging Strategy

- 默认按“最小依赖 + optional extras + dev extras”组织
- 具体依赖拆分策略见 [`Dependency Strategy`](./dependency-strategy.md)
- `core` 必须保持轻依赖，避免 adapter 与测试工具泄漏到最小安装面

## Phase 1: MVP

目标是拿到一个可运行的 Python demo，能够走通：

```text
Chunk Recall -> Chunk Re-rank -> Passage Split -> Passage Re-rank -> Neighbor Expansion -> Downstream Answer Layer
```

MVP 包含：

- `types.py`: Document、Passage、Evidence、RouteDecision、PipelineRun 等数据结构
- `interfaces.py`: `Chunker`、`Reranker`、`Compressor`、`EvidenceAssembler`、`PolicyRouter`
- `pipeline.py`: 主编排逻辑
- `mock adapters`: 先用启发式或假实现跑通 demo
- `cli/main.py`: 接收 query 和 mock retrieval 输入，输出 evidence、trace

## Phase 2: Compression

在 MVP 可运行后，再加入真正的压缩层：

- 结构化 Passage split
- Passage rerank 后的邻域扩展
- query-aware extractive compression
- evidence assembly
- token stats 输出

这一阶段的重点不是追求复杂模型，而是验证：

- token 是否显著下降
- evidence density 是否提升
- evidence 是否更稳定

## Phase 3: Production Adapters

把 mock 实现替换为真实 adapter：

- rerank adapter
- embedding provider adapter
- vector store adapter

适配原则：

- core 不依赖具体厂商 SDK
- 每个 adapter 都通过统一接口接入
- 配置与 runtime 参数分离

## Phase 4: Evaluation And Benchmark

补齐离线验证能力：

- benchmark 数据集
- 可复现实验配置
- quality / cost / latency 报告
- trace 回放

建议最少比较三条链路：

- baseline: top chunks -> downstream consumer
- phase 1: chunk rerank + passage split + passage rerank + neighbor expansion -> downstream consumer
- optional enhancement: extractive compression + evidence assembly -> compressed evidence

## Immediate Next Tasks

1. 新建 Python package skeleton
2. 把当前 `interfaces.md` 中的接口落实为 `Protocol` 或 `ABC`
3. 把现有参考实现中的核心数据流落实到 Python `pipeline.py`
4. 实现 mock `Chunker`、`Reranker`、`EvidenceAssembler`
5. 增加一个最小 CLI demo
6. 补 3 到 5 个单元测试，确保 pipeline 行为稳定

## Testing First Strategy

在正式写 Python 实现前，先完善测试设计，并优先落地：

- unit tests
- contract tests
- API smoke tests
- offline evaluation dataset

具体方案见 [`Testing Strategy`](../02-evaluation/testing-strategy.md)。

集成测试可以按需接入真实 `reranker`、`embedding` 和 `vector store`，但单元测试与主干流水线应保持自包含，不依赖外部服务。

## Notes On Existing TypeScript Code

- 当前 `src/` 下的 TypeScript 文件可以作为逻辑参考
- 这些文件不再代表主线实现方向
- 在 Python 版本稳定前，建议保留它们作为设计草图
- 如果后续继续演进仓库结构，应明确把 TypeScript 标记为 `prototype` 或迁移到独立目录
