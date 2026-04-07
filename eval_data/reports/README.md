# Reports

`reports/` 用来保存每次评测运行的输出结果。

历史旧口径报告已经清理，当前目录只保留运行产物的存放规范。

推荐至少保存：

- `report.md`
- `recommendations-summary.json`
- `recommendations.csv`
- `recommendations.jsonl`
- 本次 run 使用的数据集名称
- 运行说明和备注

## Recommended Workflow

当前推荐入口：

- [`Quickstart`](../../docs/02-evaluation/quickstart.md)
- [`Testing Strategy`](../../docs/02-evaluation/testing-strategy.md)
- [`Data And Eval Usage Plan`](../../docs/02-evaluation/data-and-eval-usage-plan.md)

标准生成方式：

```bash
./scripts/test-and-report
```

这会把完整 two-pass judge 流程跑完，并把可直接阅读的 `report.md` 和配套汇总文件写入指定目录。

## Current Directory Rule

- 当前目录允许为空，只保留 `.gitkeep`
- 只保留当前主线下仍有意义的评测产物
- 不再长期堆积旧的 lexical / mock / strict 历史文件
- 报告目录优先保留最新一次完整测试产物，历史结果建议按日期或 run name 分目录归档
