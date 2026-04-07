# Evidence Trace and Evaluation Gaps

## Summary

证据组装、trace / provenance、以及 CLI 评测闭环目前是可用的，但字段级和 schema 级验证还可以更强。

## Why This Matters

- trace 不完整会让问题排查变难
- provenance 不稳会让证据溯源失真
- CLI 产物如果缺字段，会让评测闭环在后期回归时才暴露

## Scope

- evidence assembly
- provenance construction
- trace payload
- `process_evidence`
- `predict_mock`
- `evaluate`
- `evaluate_rerank`

## Planned Checks

- 重复 evidence / passage 不重复输出
- route reason 和 rerank health 正确记录
- CLI JSONL / JSON 输出字段完整
- 评测闭环可稳定读取和比较

## Acceptance Criteria

- 关键输出字段都有测试
- trace / provenance 至少覆盖核心字段值
- CLI 输出可直接用于下游评测

