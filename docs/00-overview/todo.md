# Project Todo

这是本项目的项目级待办索引。

全局入口只引用这一份文档。每个主问题再拆到 `issues/` 下的单独文档里。

如果你想先看当前整体进度和哪些任务已经完成，请先打开 [`Progress Status And Backlog`](./progress-status-and-backlog.md)。

## How to Use

1. 先看本页确定当前优先级
2. 再打开对应 issue 详情文档
3. 修复前更新 issue，修复后把状态同步回这里

## Index

| ID | Priority | Area | Status | Summary | Detail |
| --- | --- | --- | --- | --- | --- |
| R-001 | P0 | route | open | `auto` 路由的中文问句和语言偏置问题 | [`route-auto-language.md`](./issues/route-auto-language.md) |
| C-001 | P0 | compressor | open | compressor fallback、去重与边界行为不足 | [`compressor-behavior.md`](./issues/compressor-behavior.md) |
| E-001 | P0 | evidence / eval | open | evidence trace、provenance 与 CLI 评测闭环校验不足 | [`evidence-trace-and-eval.md`](./issues/evidence-trace-and-eval.md) |
| A-001 | P0 | architecture | open | 按新主线完成代码保留、重写与 legacy 归档切分 | [`../01-architecture/code-retention-and-rewrite-plan.md`](../01-architecture/code-retention-and-rewrite-plan.md) |
| R-002 | P1 | route | open | `auto` 路由边界值与复杂度词覆盖不足 | [`route-auto-language.md`](./issues/route-auto-language.md) |
| C-002 | P1 | compressor | open | constraint support、混合语言与截断行为需补测 | [`compressor-behavior.md`](./issues/compressor-behavior.md) |
| R-003 | P2 | route | open | 强制 policy 优先级与 `quality` 分支一致性需补测 | [`route-auto-language.md`](./issues/route-auto-language.md) |
| C-003 | P2 | compressor | open | 空输入与极短输入需补测 | [`compressor-behavior.md`](./issues/compressor-behavior.md) |
| E-002 | P2 | evidence / eval | open | 重复 evidence / passage 去重与 schema 级检查需补齐 | [`evidence-trace-and-eval.md`](./issues/evidence-trace-and-eval.md) |
| E-003 | P3 | evidence / eval | open | `process_evidence` / `predict_mock` / trace 细粒度回归保护需增强 | [`evidence-trace-and-eval.md`](./issues/evidence-trace-and-eval.md) |

## Related Docs

- [Overview README](./README.md)
- [Project Status](./project-status.md)
- [Roadmap](./roadmap.md)
- [Issue Docs](./issues/README.md)
