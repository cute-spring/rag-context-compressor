`curated/benchmark/` 用来放中等规模到较大规模的公开评测集。

建议用途：
- 用于版本间对比
- 用于 rerank / compression / answer synthesis 的真实收益验证
- 用于避免只在极小 regression 集上“看起来正确”

当前推荐：
- `mixed-benchmark-*.jsonl` 作为主要离线评测集
- `hotpotqa-benchmark-*.jsonl` 验证多跳证据链
- `financebench-benchmark-*.jsonl` 验证企业文档问答与 groundedness
- `boolq-benchmark-*.jsonl` 验证单文档证据判断与是/否问答
