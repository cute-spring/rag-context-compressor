# Architecture

## 分层

```text
core/
adapters/
strategies/
examples/
benchmarks/
```

以上分层以 Python 工程组织为目标，推荐对应到 Python package 结构，而不是 TypeScript-only project layout。

## 核心模块

### Core

- pipeline orchestration
- route decision
- telemetry
- shared types

### Adapters

- `Reranker`
- `EmbeddingProvider`
- `VectorStore`

### Strategies

- chunking
- reranking
- compression
- evidence assembly
- routing

### Benchmarks

- evaluation datasets
- offline runs
- quality / cost / latency reports

## 推荐执行链路

### Core Path

```text
Chunk Re-rank -> In-Chunk Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> Downstream Answer Layer
```

### Optional Enhancement Path

```text
Chunk Re-rank -> In-Chunk Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> Optional Small-LLM Extractive Compression -> Evidence Assembly -> Downstream Answer Layer
```

## 关键原则

- 适配器与策略解耦
- 证据对象贯穿全链路
- 路由必须显式可配置
- trace 必须保留中间结果
- 高分 chunk 内结构化切分属于本项目内部核心能力
- 小模型抽取式压缩是条件触发的增强能力，不是所有请求都必须进入的默认步骤

## Python 实现建议

- 优先使用 `src/` 或同等清晰的 Python package 布局承载 `core`、`adapters`、`strategies`
- 接口定义优先采用 Python `Protocol` / `ABC`
- pipeline 编排优先保持同步语义清晰，必要处再引入 `async`
- trace、evaluation、benchmark 设计要兼容 Python 后端服务与离线脚本场景
