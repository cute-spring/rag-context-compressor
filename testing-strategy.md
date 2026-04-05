# Testing Strategy

## Goal

为 Python 版 `rag-context-compressor` 提供一套可执行、可扩展、可落地的测试方案，确保我们在本地模型、局域开发环境以及后续云端 API 接入阶段都能稳定验证：

- pipeline 是否正确
- 上下文压缩是否真的降低 token
- 回答是否更 grounded
- 不同 adapter 替换后是否还能保持行为稳定

## Testing Principles

- 先测 deterministic logic，再测外部 API 集成
- 单元测试必须不依赖网络
- 集成测试允许依赖真实 API，但必须可按环境变量开关
- benchmark 与质量评测要能复现，不能只靠人工感觉
- 所有测试结果都应尽量输出 trace、token stats、cost 估算

## Current Test Environment Decision

当前阶段先不依赖云端 API。

我们先采用以下本地测试技术栈：

- 本地 `LLM`：`qwen3.5:latest` via Ollama
- 本地 `Reranker`：独立 REST rerank 服务
- 本地 `Embedding`：`nomic-embed-text-v2-moe:latest` 或 `qwen3-embedding:latest` via Ollama
- 本地 `Vector Store`：`LanceDB`

这意味着：

- 单元测试和大部分集成测试都可以在离线或半离线环境下进行
- 当前不把 `OpenAI API` 和欧拉 rerank API 作为前置依赖
- 云端 API 测试放到后续阶段单独补充

## Test Layers

### 1. Unit Tests

目标：验证纯本地逻辑，不依赖任何真实模型或外部服务。

覆盖范围：

- `types.py` 数据结构合法性
- `chunking.py` 的结构化切分逻辑
- `reranking.py` 的排序与去重逻辑
- `compression.py` 的证据抽取与过滤规则
- `evidence_assembly.py` 的证据去重、合并、排序逻辑
- `routing.py` 的 fast path / quality path 决策
- `pipeline.py` 在 mock adapters 下的端到端控制流

重点断言：

- 输出对象结构正确
- 排序结果稳定
- 相邻段扩展规则正确
- 压缩后 evidence 数量、长度、来源字段符合预期
- trace 中保留关键中间结果
- 错误输入时能给出清晰异常

结论：这一层应该在本地和 CI 中默认全量运行。

### 2. Contract Tests

目标：验证 core 与 adapter 的接口契约，而不是验证某个厂商 API 的效果。

覆盖范围：

- `LLMClient` 是否返回统一的 response shape
- `Reranker` 是否返回带分数、可排序的 candidates
- `EmbeddingProvider` 是否返回固定维度向量
- `VectorStore` 是否支持统一的 query / topK 输出

重点断言：

- 所有 adapter 都遵守 `interfaces.py`
- mock adapter 与真实 adapter 的返回结构一致
- 失败场景下异常类型、错误信息、重试语义一致

结论：这一层能帮助我们后续替换 OpenAI、欧拉 rerank 或其他供应商时不改 core。

### 3. Integration Tests

目标：验证真实 adapter 接入后，整条链路可跑通。

建议拆成两类：

- `local integration`: 使用 mock retrieval + 本地 Ollama REST LLM / embedding + 独立 rerank REST 服务
- `full integration`: 使用真实 retrieval + 本地 LanceDB + 本地 Ollama models

首批建议覆盖：

- query -> chunk rerank -> passage rerank -> answer
- query -> chunk rerank -> passage rerank -> extractive compression -> answer
- rerank API 超时 / 降级
- LLM 返回格式异常 / 空结果
- token budget 触发后的裁剪路径
- LanceDB 检索结果为空 / topK 不足 / metadata 缺失

重点断言：

- pipeline 能在真实 API 下稳定返回结果
- trace 和 token stats 能输出
- rerank / compression 确实影响最终输入上下文
- 降级逻辑工作正常

结论：本地 integration tests 可以作为日常开发验证的一部分；较慢的 full integration tests 适合在手工回归或 nightly 中运行。

### 4. Golden Dataset Tests

目标：用固定问题和固定文档，比较不同方案输出的可解释质量。

每条样本建议包含：

- `query`
- `source documents`
- `expected evidence ids`
- `must_include facts`
- `must_not_include facts`
- `gold answer` 或参考答案

建议至少覆盖这几类企业问答：

- 制度类：谁可以申请、前置条件是什么
- 流程类：步骤顺序、审批链、时限
- 权限类：哪些角色能做什么
- 例外类：特殊情况、豁免条件
- 对比类：A 和 B 的区别

重点指标：

- evidence recall
- evidence precision
- answer groundedness
- answer completeness
- token reduction ratio

结论：这是评估“压缩是否真的有效”的关键层，不应只看最终 answer。

### 5. Benchmark / Evaluation Tests

目标：量化对比不同策略在质量、成本、延迟上的收益。

建议对比三条链路：

- baseline: top chunks -> answer
- rerank path: chunk rerank + passage rerank + neighbor expansion -> answer
- compression path: rerank path + extractive compression + evidence assembly -> answer

每次跑评测都应输出：

- 平均输入 token
- 平均输出 token
- 平均延迟
- 平均 rerank 耗时
- 平均压缩耗时
- groundedness score
- completeness score
- hallucination / unsupported claim count

结论：这层是上线决策依据，不能用单次 demo 替代。

### 6. Manual Acceptance Tests

目标：做人类可读的最终验收，防止系统在指标好看时依然“不好用”。

建议人工检查：

- evidence 是否清楚显示来源
- 答案是否引用了错误段落
- 压缩后是否丢了限制条件和例外说明
- 同一个 query 多次运行是否表现稳定
- 失败时 fallback 是否合理

结论：每个阶段上线前至少做一轮人工验收。

## Test Data Plan

## Phase 1 Data

- 先构造 10 到 20 条小型 mock 样本
- 每条样本包含 2 到 5 个 chunk
- 每个 chunk 内包含相关段、噪声段、邻域依赖段

目的：

- 快速验证 chunk split / rerank / neighbor expansion / evidence assembly

## Phase 2 Data

- 构造 30 到 50 条企业问答样本
- 尽量包含长文档、FAQ、制度文档、流程文档
- 给每条样本标出 gold evidence span

目的：

- 验证 extractive compression 的收益和风险

## Phase 3 Data

- 接入真实内部知识库或脱敏样本
- 覆盖多文档、多来源、多段依赖问题

目的：

- 验证生产可行性

## How We Will Use Your APIs

基于当前决定，测试先以本地 Ollama + LanceDB 为主，建议分三步推进：

### Step 1

先用 mock reranker + mock llm 跑通所有 unit tests 和基础 integration tests。

价值：

- 不被外部 API 阻塞
- 可以先把 core、trace、数据结构做稳定

### Step 2

接入本地 `Ollama LLM adapter`，但 rerank 先保留 mock。

价值：

- 先验证 answer generation、token stats、prompt 组织、上下文组装

### Step 3

接入独立 `rerank` REST adapter 和 `LanceDB vector store adapter`，再跑对比测试：

- mock rerank vs 本地 rerank
- no compression vs compression
- fast path vs quality path

价值：

- 能直接看出 rerank 质量对 evidence 提纯和最终 answer 的影响
- 能验证本地检索、排序、压缩、回答链路是否完整闭环

## Local Stack Recommendation

推荐固定以下本地组件，减少变量：

- `LLM`: `qwen3.5:latest`
- `Reranker`: 独立 REST rerank 服务
- `Embedding`: `nomic-embed-text-v2-moe:latest`
- `Vector Store`: `LanceDB`

如果本地资源不足，可降级为：

- `LLM`: `qwen3.5:0.8b` 仅做 smoke test
- `Embedding`: `nomic-embed-text:latest`

## Dependency List

下面按“必须”和“可选增强”列依赖。

依赖分层原则与 extras 设计见 `dependency-strategy.md`。本节更偏测试视角，而不是发布视角。

### Runtime Dependencies

- `python>=3.11`
- `pydantic`
用途：定义与校验 `Document`、`Passage`、`Evidence`、`PipelineRun`

- `httpx`
用途：调用 Ollama 本地 HTTP 接口，后续也可复用到云端 API，支持 timeout、重试、async

- 当前不依赖 `ollama` Python 包，直接使用 `httpx`

- `tiktoken`
用途：计算 token stats，衡量压缩收益

- `typing_extensions`
用途：补充 `Protocol`、类型兼容能力

- `orjson`
用途：更快地处理 trace、评测结果与样本数据

- `lancedb`
用途：本地向量存储与检索

- `pyarrow`
用途：LanceDB 依赖的数据读写基础设施

### Test Dependencies

- `pytest`
用途：主测试框架

- `pytest-asyncio`
用途：测试 async pipeline 和 async adapters

- `pytest-cov`
用途：测试覆盖率报告

- `respx`
用途：mock `httpx` 请求，测试外部 API 行为与异常路径

- `dirty-equals` 或 `inline-snapshot`
用途：更方便校验复杂 JSON / trace 输出

- `freezegun`
用途：冻结时间，稳定测试 trace、日志、缓存时间戳

### Optional Evaluation Dependencies

- `pandas`
用途：整理 benchmark 结果

- `numpy`
用途：统计汇总

- `scikit-learn`
用途：做基础指标分析或聚类实验

- `rich`
用途：更好地展示 CLI 测试和 benchmark 输出

- `typer`
用途：构建测试用 CLI 和 demo CLI

### Optional NLP / Retrieval Dependencies

这部分不是测试必须，但在后续真实实验中大概率会用到：

- `rank-bm25`
- `numpy`
- `sentence-transformers`
- `faiss-cpu` 或你们已有向量库 SDK

## Local Services / APIs We Need

当前阶段需要的“API”不是云端 API，而是本地可调用能力：

- `Ollama` 本地服务
- `qwen3.5:latest`
- `nomic-embed-text-v2-moe:latest`
- 独立 rerank REST 服务
- `LanceDB` 本地持久化目录

建议额外约定这些环境变量：

- `OLLAMA_BASE_URL`
- `OLLAMA_LLM_MODEL`
- `RERANK_BASE_URL`
- `OLLAMA_EMBED_MODEL`
- `LANCEDB_URI`

### Environment Variables

建议约定这些环境变量：

- `OLLAMA_BASE_URL`
- `OLLAMA_LLM_MODEL`
- `RERANK_BASE_URL`
- `OLLAMA_EMBED_MODEL`
- `LANCEDB_URI`
- `RAG_COMPRESSOR_TEST_MODE`
可选值建议：`unit`、`integration`、`eval`

## Recommended Test Commands

建议后续统一成类似命令：

```bash
pytest tests/unit -q
pytest tests/contracts -q
pytest tests/integration -q
pytest tests/eval -q -m eval
```

再加 marker：

- `@pytest.mark.unit`
- `@pytest.mark.contract`
- `@pytest.mark.integration`
- `@pytest.mark.eval`
- `@pytest.mark.external_api`

## Minimum Feasible Test Plan

如果我们追求“先可行、再完善”，第一批最小可执行测试建议是：

1. `test_chunking.py`
验证标题、段落、列表切分是否稳定

2. `test_reranking.py`
验证排序、去重、topK 裁剪

3. `test_evidence_assembly.py`
验证邻域合并、source 保留、去重

4. `test_pipeline_mock.py`
验证 mock adapters 下 end-to-end 跑通

5. `test_openai_adapter.py`
用 `respx` mock Ollama HTTP 响应，验证 `LLM adapter` 契约

6. `test_rerank_adapter.py`
用 `respx` mock 独立 rerank REST 响应，验证 `Reranker adapter` 契约

7. `test_local_stack_smoke.py`
只在本地模型和 `LanceDB` 环境可用时运行，做最小真实联调

## Recommended Order

建议我们按这个顺序实施：

1. 先把 unit tests 与 contract tests 做全
2. 再写 API adapter 的 mock integration tests
3. 然后接你的 OpenAI 和欧拉 rerank 做 smoke tests
4. 最后补 benchmark / evaluation dataset

## Current Recommendation

在你已经有 `OpenAI`、且欧拉 rerank API 很快可用的前提下，我建议：

- 核心实现阶段必须安装：`pydantic`、`httpx`、`tiktoken`、`lancedb`、`pyarrow`
- 测试阶段必须安装：`pytest`、`pytest-asyncio`、`pytest-cov`、`respx`
- 如果我们希望测试结果可直接拿来做方案决策，再加：`pandas`、`numpy`、`rich`

这会是一套足够稳、又不会一开始就过重的依赖组合。
