# Reports

这一层现在只保留报告目录说明。

历史展示页和旧口径报告已经清理，避免把过时结论误读成当前主线结论。

当前建议：

- 新结果优先从 [`02-evaluation`](../02-evaluation/README.md) 进入
- 运行产物统一写回 [`eval_data/reports`](../../eval_data/reports/README.md)
- 需要新的老板版结果时，直接跑 `./scripts/test-and-report` 触发测试并生成默认最新报表
- 如果只想补跑报表，再用 `./scripts/report`
- 如果要指定回归目录，再用 `./scripts/two_pass_report.py <output-dir>`

标准产物建议至少包括：

- `report.md`
- `recommendations-summary.json`
- `recommendations.csv`
- `recommendations.jsonl`

目录使用原则：

- 完整测试结束后，优先保留最新一次自动生成的报表
- 历史结果建议按日期或 run name 单独归档
- 不再长期堆积旧的 lexical / mock / strict 历史文件
- CI 默认会在测试成功后上传对应的报表产物
