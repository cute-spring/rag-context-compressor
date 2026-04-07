# Answer Window Contract v2

## Goal

`answer-window.v2` 是面向下游回答层的结构化窗口契约草案。

它的目标不是替代已有的 `compressed-evidence.v1`，而是在保持兼容迁移空间的前提下，提供更适合最终答案生成的结构化输入。

推荐策略：

- `compressed-evidence.v1` 继续保留兼容
- 新实现逐步迁移到 `answer-window.v2`

## Design Principles

- 直接服务下游 LLM 生成最终答案
- 保留结构化证据，而不只保留拼接后的纯文本
- 同时支持 chunk 级、passage 级和用户自定义 metadata
- 支持 trace、judge 与 routing 的可解释信息

## Metadata Boundary

`answer-window.v2` 中的 metadata 需要明确分层，避免系统字段和业务自定义字段混在一起。

第一版正式约束如下：

- 标准字段只保留少量核心键
- 系统生成字段不与用户自定义字段混平
- 用户自定义字段统一放在独立的 `user_metadata` 中

推荐理解方式：

- `chunk_metadata`: 系统和数据标准化流程保留下来的 chunk 级核心信息
- `passage_metadata`: passage 级核心信息
- `user_metadata`: 业务方自定义扩展字段

不建议：

- 把所有 metadata 平铺到 item 顶层
- 把用户字段和系统字段写进同一个无边界字典

这样做的目的，是让 contract 在后续扩展时保持稳定，不因为字段膨胀而变乱。

## Top-Level Fields

推荐包含：

- `contract_version`
- `query_id`
- `query`
- `intent`
- `window_mode`
- `window_text`
- `items`
- `trace`

## Field Semantics

### `contract_version`

固定值：

```text
answer-window.v2
```

### `query_id`

请求或样本稳定标识。

### `query`

用户原始问题。

### `intent`

当前采用的单标签意图分类结果。

建议值：

- `INTENT_ENUMERATION`
- `INTENT_PROCEDURE`
- `INTENT_INFORMATION`
- `INTENT_COMPARISON`
- `INTENT_POLICY`

### `window_mode`

窗口生成模式。

建议值：

- `core`
- `enhancement`
- `degraded`

### `window_text`

给下游模型直接消费的拼接文本窗口。

### `items`

结构化证据项列表。每项建议包含：

- `item_id`
- `doc_id`
- `chunk_id`
- `passage_id`
- `title`
- `passage_text`
- `chunk_metadata`
- `passage_metadata`
- `user_metadata`

其中建议约束如下：

- `chunk_metadata` 只放少量 chunk 级标准字段
- `passage_metadata` 只放少量 passage 级标准字段
- `user_metadata` 专门承载调用方或业务方扩展字段
- 调用方如需透传更多上下文，请优先放入 `user_metadata`

### `trace`

记录生成窗口的关键中间信息。

至少建议包含：

- `intent`
- `route_reason`
- `judge_status`
- `judge_result`
- `window_budget`
- `retrieved_doc_scores`
- `ranked_passage_scores`
- `degraded`

## Example

```json
{
  "contract_version": "answer-window.v2",
  "query_id": "sample-001",
  "query": "Who can apply?",
  "intent": "INTENT_POLICY",
  "window_mode": "core",
  "window_text": "Employees can apply. Contractors need approval.",
  "items": [
    {
      "item_id": "doc-1:p0",
      "doc_id": "doc-1",
      "chunk_id": "doc-1:c0",
      "passage_id": "doc-1:p0",
      "title": "Policy",
      "passage_text": "Employees can apply.",
      "chunk_metadata": {
        "section": "Eligibility"
      },
      "passage_metadata": {
        "position": 0
      },
      "user_metadata": {
        "source_type": "policy"
      }
    }
  ],
  "trace": {
    "intent": "INTENT_POLICY",
    "route_reason": "core path with policy-safe budget",
    "judge_status": "pass",
    "degraded": false
  }
}
```

## Migration Guidance

- 老接口或旧 CLI 继续可以输出 `compressed-evidence.v1`
- 新的下游回答接入优先对接 `answer-window.v2`
- 在迁移期间，允许同时产出 `v1` 与 `v2`
