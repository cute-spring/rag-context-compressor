# Dependency Strategy

## Goal

把依赖明确拆成三层：

- 作为开源库被其他项目引用时的最小依赖
- 启用特定功能时的可选依赖
- 本地开发、测试、评测时的开发依赖

这样可以避免：

- 用户只想引用 core，却被迫安装整套本地模型和测试工具
- adapter 与 benchmark 依赖污染库的最小安装面
- 后续 `pyproject.toml` 无法清晰定义 extras

## Dependency Layers

### 1. Minimal Runtime Dependencies

这一层面向：

- `pip install rag-context-compressor`
- 只想引用 core types、interfaces、pipeline orchestration 的使用方

原则：

- 能不依赖第三方就不依赖
- 不包含具体厂商 adapter
- 不包含向量库
- 不包含测试、CLI、benchmark 工具

建议最小集合：

- `typing_extensions`

可选保留：

- `pydantic`

说明：

- 如果 core types 使用 `dataclasses` + typing，则最小依赖可以只保留 `typing_extensions`
- 如果我们希望数据结构校验更强，再把 `pydantic` 放进最小依赖
- `orjson` 不建议放入最小依赖，属于性能优化而不是功能必需

## 2. Optional Feature Dependencies

这一层面向：

- 使用某种 adapter 或某组能力的项目
- 通过 extras 按需安装

建议拆分如下。

### `ollama`

用途：

- 通过 Ollama REST API 接入本地 `LLM` / `Reranker` / `Embedding`

建议包含：

- `httpx`
- 当前不依赖 `ollama` Python 包
- 当前不要求 CLI 可用

### `lancedb`

用途：

- 本地向量存储与检索

建议包含：

- `lancedb`
- `pyarrow`

### `tokens`

用途：

- token 统计、预算控制、压缩收益分析

建议包含：

- `tiktoken`

### `cli`

用途：

- demo CLI、调试命令、评测命令

建议包含：

- `typer`
- `rich`

### `eval`

用途：

- benchmark、离线评测、结果分析

建议包含：

- `pandas`
- `numpy`
- `scikit-learn`

### `retrieval`

用途：

- 本地 baseline retrieval、embedding 检索实验

建议包含：

- `rank-bm25`
- `sentence-transformers`
- `faiss-cpu`

## 3. Development And Test Dependencies

这一层只给项目开发者使用，不属于开源库的最小安装面。

建议放入 `dev` extra：

- `pytest`
- `pytest-asyncio`
- `pytest-cov`
- `respx`
- `freezegun`
- `inline-snapshot` 或 `dirty-equals`

## Recommended Extras Layout

后续 `pyproject.toml` 推荐采用类似结构：

```toml
[project]
dependencies = [
  "typing_extensions>=4.0",
]

[project.optional-dependencies]
ollama = [
  "httpx>=0.27",
]
lancedb = [
  "lancedb>=0.6",
  "pyarrow>=16.0",
]
tokens = [
  "tiktoken>=0.9",
]
cli = [
  "typer>=0.12",
  "rich>=13.0",
]
eval = [
  "pandas>=2.0",
  "numpy>=1.26",
  "scikit-learn>=1.5",
]
retrieval = [
  "rank-bm25>=0.2",
  "sentence-transformers>=3.0",
  "faiss-cpu>=1.8",
]
dev = [
  "pytest>=8.0",
  "pytest-asyncio>=0.23",
  "pytest-cov>=5.0",
  "respx>=0.21",
  "freezegun>=1.5",
]
```

## Recommended Installation Modes

### Library User

只需要 core：

```bash
pip install rag-context-compressor
```

### Local RAG Experiment User

需要本地 Ollama REST service + LanceDB：

```bash
pip install rag-context-compressor[ollama,lancedb,tokens]
```

### Project Developer

需要完整开发与测试能力：

```bash
pip install rag-context-compressor[ollama,lancedb,tokens,cli,eval,dev]
```

## Code Structure Constraints

依赖分层只有在代码结构也遵守边界时才真正成立。

因此建议：

- `core/` 不能 import `httpx`、`lancedb`、`tiktoken`
- `adapters/ollama/` 才能依赖 `httpx`
- `adapters/lancedb/` 才能依赖 `lancedb`
- `telemetry/` 才能依赖 `tiktoken`
- `cli/` 才能依赖 `typer` / `rich`
- `tests/` 才能依赖 `pytest`、`respx`

## Current Recommendation

当前阶段建议采用：

- 最小依赖：`typing_extensions`
- 本地测试主依赖：`httpx`、`lancedb`、`pyarrow`、`tiktoken`
- 开发测试依赖：`pytest`、`pytest-asyncio`、`pytest-cov`、`respx`

如果后续发现 core types 非常需要运行时校验，再把 `pydantic` 升级为最小依赖。
