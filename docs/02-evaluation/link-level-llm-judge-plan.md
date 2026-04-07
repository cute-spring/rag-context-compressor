# Link-Level LLM Judge Plan

## Purpose

这一份是当前主线的“防漂移”评估方案。

目标不是只看最终答案，而是让 LLM 对**单个 test case 的整条处理链路**做诊断和打分，判断：

- 关键证据是否被保留下来
- 多余噪声是否被清理掉
- 每一步的筛选、重排、扩展是否合理
- 最终窗口是否适合下游消费

## Scope

每个样本跑完后，评估输入应包含：

- 原始 query
- 原始 documents / chunks
- chunk rerank 结果
- passage split 结果
- passage rerank 结果
- neighbor expansion 结果
- 最终 compressed window / answer window
- trace / provenance
- gold answer / gold evidence（若存在）

## Required Rubric

LLM judge 必须按固定维度打分，避免后期自由发挥造成口径漂移。

建议维度：

- `coverage`
- `noise_reduction`
- `faithfulness`
- `compression_quality`
- `overall_score`

建议总分范围：

- `0-10`

## Required Output Shape

LLM judge 的输出必须是结构化 JSON，至少包含：

- `overall_score`
- `coverage_score`
- `noise_reduction_score`
- `faithfulness_score`
- `compression_quality_score`
- `keep_critical_info`
- `missing_critical_info`
- `extra_noise_found`
- `step_by_step_assessment`
- `suggestions`

示例：

```json
{
  "overall_score": 8.5,
  "coverage_score": 9,
  "noise_reduction_score": 8,
  "faithfulness_score": 9,
  "compression_quality_score": 7,
  "keep_critical_info": true,
  "missing_critical_info": [],
  "extra_noise_found": [],
  "step_by_step_assessment": [
    {
      "step": "chunk_rerank",
      "score": 8,
      "comment": "top chunk selection is reasonable"
    }
  ],
  "suggestions": [
    "keep the exception clause",
    "reduce neighbor expansion for noisy documents"
  ]
}
```

## Operating Rules

- 评估对象是整条链路，不只看最终窗口
- 评估必须尽量保持输入完整，避免 judge 因信息不足而误判
- 评分只作为离线诊断和调参与门禁参考，不直接替代真实指标
- rubric 和输出 schema 变更时，必须同步更新测试和文档

## Anti-Drift Rules

- 这份文档是链路级 LLM 评估的优先参考
- 如果后续实现与本文冲突，以本文为准先修实现
- 如果模型 prompt 变了，输出 schema 不能随意变
- 如果新增维度，必须说明新增原因和旧维度是否废弃

## Rollout Plan

1. 先实现 `EvaluationPayloadBuilder` 的链路级扩展
2. 再接入真实 LLM judge
3. 先离线跑样本，稳定后再考虑门禁化
4. 固化成每次回归都能重复执行的 report 流程

## Acceptance Criteria

- 每个样本都有可重放的评估 payload
- 每个样本都有结构化 JSON 评分结果
- 评分结果能追溯到原始输入、trace 和窗口
- 评估口径不会因临时讨论而漂移

