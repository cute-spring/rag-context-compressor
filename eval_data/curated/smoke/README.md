# Smoke Set

`curated/smoke/` 用来放最小可运行评测集。

目标：

- 快速验证 loader
- 快速验证 metrics
- 快速验证 end-to-end pipeline 在真实公开数据上的最小闭环

当前建议第一批放：

- `hotpotqa-smoke.jsonl`

规模建议：

- 10 到 20 条
- 覆盖 bridge / comparison 两类问题
- 至少包含 1 到 2 条容易漏 supporting fact 的样本
