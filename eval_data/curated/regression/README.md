# Regression Sets

`curated/regression/` 用来放稳定的回归集。

回归集要求：

- 样本数量可控
- 每次运行都固定不变
- 覆盖我们最担心的失败模式

建议至少维护：

- `hotpotqa-regression.jsonl`
- `financebench-regression.jsonl`
- `mixed-regression.jsonl`

其中 `mixed-regression.jsonl` 应优先用于日常回归。
