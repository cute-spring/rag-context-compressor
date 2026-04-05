# Interfaces

以下接口以 Python 实现为目标；当前示例使用 Python typing 表达，而不是 TypeScript。

## LLMClient

```python
from typing import AsyncIterable, Protocol


class LLMClient(Protocol):
    async def generate(self, input: "LLMRequest") -> "LLMResponse": ...

    def stream(self, input: "LLMRequest") -> AsyncIterable["LLMChunk"]: ...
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

## Compressor

```python
from typing import Protocol


class Compressor(Protocol):
    async def compress(self, query: str, blocks: list["EvidenceBlock"]) -> list["Evidence"]: ...
```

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

## Evaluator

```python
from typing import Protocol


class Evaluator(Protocol):
    def evaluate(self, run: "PipelineRun") -> "EvaluationReport": ...
```
