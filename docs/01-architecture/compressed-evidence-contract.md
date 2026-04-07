# Compressed Evidence Output Contract

`compressed-evidence.v1` 是当前 retrieval post-processing pipeline 的正式输出契约。

项目职责边界：

- 输入：初始检索返回的 documents / chunks
- 输出：更高密度、可追溯、可压缩的 evidence/context
- 不负责：最终答案生成

说明：

- 当前 `compressed-evidence.v1` 是已有实现的输出契约
- 面向下游回答层的长期目标接口，应允许携带生成最终答案所需的全部必要信息
- 除文本外，还应支持稳定传递 `id`、`title`、`passage` 级内容与用户自定义 `metadata`

## Top-Level Fields

每条 compressed evidence output 当前包含：

- `contract_version`
- `query_id`
- `query`
- `mode`
- `retrieved_doc_ids`
- `evidence_ids`
- `compressed_context`
- `compressed_sentences`
- `provenance`
- `trace`

## Field Semantics

### `contract_version`

当前固定值：

```text
compressed-evidence.v1
```

### `query_id`

上游样本或请求的稳定标识。如果没有外部 id，可为空。

### `query`

本次 post-processing 所面向的用户问题或 retrieval query。

### `mode`

当前字段保留给 `fast / quality` 路由结果记录。实现可以按阶段只输出一种模式，但 contract 本身不应把某个模式写死。

### `retrieved_doc_ids`

进入 post-processing 主链路后保留下来的 top-k document id 列表。

### `evidence_ids`

最终进入 evidence assembly 的证据 passage 标识列表。当前格式为：

```text
{doc_id}:{passage_id}
```

### `compressed_context`

最终提供给下游 answer model 或调用方的压缩后 context 文本。

### `compressed_sentences`

组成 `compressed_context` 的句子级 evidence 片段列表。

### `provenance`

证据溯源数组。每项当前包含：

- `evidence_id`
- `doc_id`
- `passage_id`
- `title`
- `text`
- `metadata`

长期方向上，`metadata` 应允许同时承载：

- 原始 chunk 级 metadata
- passage 级 metadata
- 用户自定义扩展字段

目标是让下游回答层在不回查原文的前提下，拿到生成最终答案所需的结构化证据信息。

### `trace`

调试和评测字段，当前包含：

- `retrieved_doc_scores`
- `ranked_passage_scores`
- `rerank_applied`
- `rerank_failed`
- `rerank_fail_open`
- `rerank_require_healthy`
- `rerank_health`
- `neighbor_window`
- `top_k_seed_passages`
- `top_k_passages`

`trace` 不是下游业务逻辑的稳定依赖面，但会作为评测、诊断和生产接入排障的重要信息。

## Rerank Reliability Modes

### Fail-Open

默认模式：

- `rerank_fail_open = true`
- rerank 服务失败时回退到 lexical pipeline

适合开发和离线实验。

### Strict Mode

严格模式：

- `rerank_fail_open = false`
- rerank 调用失败时直接抛错
- 通常和 `rerank_require_healthy = true` 一起使用

适合生产式集成验证、门禁和可观测性要求更高的场景。

### Health Check

当启用 `rerank_require_healthy = true` 时，pipeline 或 CLI 会先执行 rerank 服务预检查。

如果预检查失败：

- strict/required 模式下：直接失败
- 默认 fail-open 模式下：可以选择不启用预检查，继续 lexical fallback

## Example

```json
{
  "contract_version": "compressed-evidence.v1",
  "query_id": "sample-001",
  "query": "Who can apply?",
  "mode": "quality",
  "retrieved_doc_ids": ["doc-1"],
  "evidence_ids": ["doc-1:doc-1:p0"],
  "compressed_context": "Employees can apply.",
  "compressed_sentences": ["Employees can apply."],
  "provenance": [
    {
      "evidence_id": "doc-1:doc-1:p0",
      "doc_id": "doc-1",
      "passage_id": "doc-1:p0",
      "title": "Policy",
      "text": "Employees can apply.",
      "metadata": {}
    }
  ],
  "trace": {
    "rerank_applied": false,
    "rerank_failed": false
  }
}
```
