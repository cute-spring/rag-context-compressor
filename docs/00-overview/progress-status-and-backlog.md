# Progress Status And Backlog

> Snapshot date: 2026-04-06

这份文档是当前项目的**总进度快照**，用于统一查看：

- 已完成什么
- 还在进行什么
- 还没做什么
- 下一步优先推进什么

它的目标不是替代 `todo.md`，而是把分散在 `project-status.md`、`roadmap.md`、`todo.md` 和各个 issue 里的状态，收拢成一页便于查阅的总表。

## At A Glance

- 已完成的主干能力：`8`
- 部分完成 / 需要继续增强：`6`
- 仍待完成的主要任务：`4`

当前阶段可以概括为：

- 核心 baseline 已跑通
- 真实 rerank、judge、two-pass report、CI 自动报表链路已接上
- 最终主线里的小模型抽取式压缩与业务级验证仍未收口

## Completed

### 1. Python-first 项目骨架已建立

已完成内容：

- Python 包结构已落地
- CLI、测试、构建链路已建立
- 旧的 TypeScript 主线已清理
- 文档主入口已切换到 Python 主线

参考：

- [`README.md`](../../README.md)
- [`Roadmap`](./roadmap.md)

### 2. 核心 retrieval post-processing 链路已跑通

已完成内容：

- chunk rerank
- in-chunk passage split
- passage rerank
- neighbor expansion
- answer-window 输出
- provenance / trace 回传

参考：

- [`Core Path Completion Definition`](../02-evaluation/core-path-completion-definition.md)
- [`Project Status`](./project-status.md)

### 3. 真实 rerank 集成已完成

已完成内容：

- 独立 REST rerank 服务接入
- strict / fail-open / health check 口径
- lexical vs rerank 对比 CLI
- rerank 结果进入评测闭环

参考：

- [`Project Status`](./project-status.md)
- [`Testing Strategy`](../02-evaluation/testing-strategy.md)

### 4. 链路级 LLM judge 与 two-pass judge 已完成

已完成内容：

- 链路级 judge payload
- OpenRouter / DeepSeek OpenAI-compatible SDK 接入
- two-pass judge
- judge 输出标准化 JSON
- judge 建议导出器

参考：

- [`Link-Level LLM Judge Plan`](../02-evaluation/link-level-llm-judge-plan.md)
- [`quickstart`](../02-evaluation/quickstart.md)

### 5. 自动报表与 CI 钩子已完成

已完成内容：

- 单命令报表脚本 `./scripts/report`
- `make report`
- `./scripts/test-and-report`
- GitHub Actions CI
- 测试结束后自动生成报表

参考：

- [`Testing Strategy`](../02-evaluation/testing-strategy.md)
- [`Reports README`](../03-reports/README.md)

### 6. 公开评测数据与基础评测链路已完成

已完成内容：

- 公开评测集构建器
- normalized demo / benchmark 数据
- `evaluate`
- `evaluate_rerank`
- `predict_mock`
- `build_public_eval`

参考：

- [`Evaluation And Datasets Plan`](../02-evaluation/evaluation-and-datasets-plan.md)
- [`Data And Eval Usage Plan`](../02-evaluation/data-and-eval-usage-plan.md)

### 7. 核心 contract 与回归测试已完成

已完成内容：

- `answer-window.v2`
- `compressed-evidence.v1`
- judge contract
- enhancement callback contract
- 核心 runtime 回归测试

参考：

- [`tests/contract`](../../tests/contract)
- [`tests/integration`](../../tests/integration)
- [`tests/unit`](../../tests/unit)

### 8. 基础验收已完成

已完成内容：

- `pytest -q` 通过
- `python -m build` 通过
- 本地 `test-and-report` 钩子可运行

## In Progress

### 1. 参考接入层仍可补充

当前已有最小 reference 接入，但还可以继续增强：

- embedding reference adapter
- vector store reference adapter
- upstream retrieval adapter

状态判断：

- `部分完成`

### 2. 主生产压缩链路还没最终收口

当前 baseline 已经可用，但最终主线还缺：

- 按条件触发的小模型抽取式压缩
- 小模型压缩与 core path baseline 的稳定路由和 fallback
- 更稳定的多跳 evidence stitching
- 更严格的 evidence quality optimization

状态判断：

- `部分完成`

### 3. 业务数据覆盖仍不够

当前公开集足够做技术验证，但还缺：

- 中文企业知识库样本
- 更贴近真实业务的内部 query / evidence 数据

状态判断：

- `部分完成`

### 4. 生产化门禁仍需增强

还可以继续补：

- 更系统化的 benchmark release / artifact 管理
- 更完整的可观测性和发布流程
- 更明确的服务级错误处理策略

状态判断：

- `部分完成`

### 5. 项目级 issue 的自动状态回写还没做

现在有总表，但 `todo.md` 仍是人工维护的 issue 索引。

状态判断：

- `部分完成`

## Not Done

下面这些是当前明确还没完成、或还需要单独补齐的主任务。

### 1. 小模型抽取式压缩增强路径

需要完成：

- 轻量小模型抽取式压缩实现
- 条件触发路由
- baseline / enhancement 的明确切换规则
- 对下游回答层的真实效果验证

状态判断：

- `未完成`

### 2. 中文企业场景评测集

需要完成：

- 更贴近目标业务的中文企业知识库样本
- 真实业务 query / evidence 验证
- 生产样本或 production-like 样本门禁

状态判断：

- `未完成`

### 3. 更强的生产级发布和观测体系

需要完成：

- 更完整的发布流程
- 更系统的 artifact 管理
- 更强的可观测性和回归保护

状态判断：

- `未完成`

### 4. 最终主线的完成定义收口

需要完成：

- 将最终主链路明确收口为
  `Chunk Re-rank -> Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> Optional Small-LLM Extractive Compression -> Evidence Assembly`
- 把当前 heuristic path 明确定位为 baseline / fallback
- 让文档、测试和实现口径完全一致

状态判断：

- `未完成`

## Backlog By Priority

### P0

- `R-001` `auto` 路由的中文问句和语言偏置问题
- `C-001` compressor fallback、去重与边界行为不足
- `E-001` evidence trace、provenance 与 CLI 评测闭环校验不足

### P1

- `R-002` `auto` 路由边界值与复杂度词覆盖不足
- `C-002` constraint support、混合语言与截断行为需补测

### P2

- `R-003` 强制 policy 优先级与 `quality` 分支一致性需补测
- `C-003` 空输入与极短输入需补测
- `E-002` 重复 evidence / passage 去重与 schema 级检查需补齐

### P3

- `E-003` `process_evidence` / `predict_mock` / trace 细粒度回归保护需增强

## Suggested Next Actions

1. 先收口小模型抽取式压缩增强路径，明确它什么时候触发、怎么 fallback。
2. 把中文企业样本和 production-like 样本补进评测集。
3. 继续增强 CI / artifact / observability，让报表和回归更稳定。
4. 再回头清理 `todo.md`，把已完成、部分完成、未完成状态同步成真正的项目级索引。

## Source Of Truth

- `project-status.md`：项目总体判断
- `roadmap.md`：路线方向
- `todo.md`：问题索引
- 本文：当前状态快照

