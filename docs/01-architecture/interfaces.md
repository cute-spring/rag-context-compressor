# Interfaces

以下接口以 Python 实现为目标；当前示例使用 Python typing 表达，而不是 TypeScript。

当前项目范围不独立承担最终答案生成，但目标方案包含“轻量小模型抽取式压缩”这一可选增强能力。  
以下接口覆盖 retrieval post-processing / evidence compression 主链路。

### `RouteDecision`

`RouteDecision` 表示当前 post-processing engine 在 `fast` 与 `quality` 之间的路径选择结果。

- `fast`: 走不依赖小模型抽取压缩的轻量路径
- `quality`: 在适当条件下进入包含小模型抽取式压缩与证据组装的增强路径

这里的 router 只负责决定后处理模式，不负责 first-stage retrieval。
它的决策输入不应只是一组固定 `top_k` 参数，还应包括：

- query 的意图类型
- chunk / passage 与 query 的语义相关度分布
- 当前窗口预算与长度约束
- 是否需要覆盖多种可行方案，还是只保留高精度步骤信息

当前默认建议：

- 意图分类先采用单标签策略
- 一个 query 只有一个主意图进入正式路由决策
- 如有次级意图，可记录在 trace 中，但不直接参与第一版主路由
- 中文和英文第一版共用一套默认预算参数
- 语言仅作为路由和 judge 的辅助信号，不单独拆预算表

### `EmbeddingProvider`

```python
from typing import Protocol, Sequence


class EmbeddingProvider(Protocol):
    @property
    def dimension(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...
```

### `VectorStore`

```python
from typing import Protocol, Sequence


class VectorStore(Protocol):
    @property
    def dimension(self) -> int: ...

    def upsert(self, records: Sequence["VectorRecord"]) -> None: ...

    def query(self, vector: Sequence[float], top_k: int = 5) -> list["VectorMatch"]: ...
```

### `RetrievalAdapter`

```python
from typing import Protocol, Sequence


class RetrievalAdapter(Protocol):
    def index(self, candidates: Sequence["RetrievalCandidate"]) -> None: ...

    def retrieve(self, query: str, top_k: int = 5) -> list["RetrievalCandidate"]: ...
```

## Reranker

```python
from typing import Protocol


class Reranker(Protocol):
    async def rerank(self, query: str, candidates: list[str]) -> list["ScoredCandidate"]: ...
```

## Chunker

```python
from typing import Protocol


class Chunker(Protocol):
    def split(self, document: "Document") -> list["Passage"]: ...
```

这里的 `Chunker` 指的是“高分 chunk 内结构化切分”，属于本项目内部核心步骤，而不是上游前置输入。

## Compressor

```python
from typing import Protocol


class Compressor(Protocol):
    async def compress(self, query: str, blocks: list["EvidenceBlock"]) -> list["Evidence"]: ...
```

这里的 `Compressor` 指向增强路径中的“小模型抽取式压缩器”。它是条件触发的增强能力，不是所有请求都必须经过的默认步骤；如果保留纯规则压缩器，则应明确标记为 baseline / fallback 或过渡实现。

## EvidenceAssembler

```python
from typing import Protocol


class EvidenceAssembler(Protocol):
    def assemble(self, query: str, evidences: list["Evidence"]) -> "FinalContext": ...
```

## PolicyRouter

```python
from typing import Protocol


class PolicyRouter(Protocol):
    def route(self, query: "QueryMeta", retrieval: "RetrievalStats") -> "RouteDecision": ...
```

## EnhancementDecisionCallback

```python
from typing import Protocol


class EnhancementDecisionCallback(Protocol):
    def decide(
        self,
        query: "QueryMeta",
        intent: str,
        chunks: list["Document"],
        passages: list["Passage"],
        window: "FinalContext",
        trace: dict,
    ) -> "EnhancementDecision": ...
```

推荐返回结构：

```json
{
  "should_enhance": true,
  "reason": "missing constraints",
  "action": "upgrade",
  "override_intent": null,
  "override_threshold": null,
  "override_window_cap": null
}
```

建议字段：

- `should_enhance`
- `reason`
- `action`
- `override_intent`
- `override_threshold`
- `override_window_cap`

当前第一版建议只保留 `builtin / callback` 两种开关语义，先不要求 `hybrid` 编排。这样用户可以直接提供自己的策略类，系统在配置里决定是否启用它。

## Evaluator

```python
from typing import Protocol


class Evaluator(Protocol):
    def evaluate(self, run: "PipelineRun") -> "EvaluationReport": ...
```
