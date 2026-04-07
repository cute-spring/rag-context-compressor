# Execution Governance

这份文档定义本项目后续执行时必须遵守的 `Codex skill` 使用制度。

目标很简单：

- 把原始目标方案持续固定住
- 防止阶段性 baseline 被说成最终方案
- 防止没有真实效果验证的工作被误判为“已完成”
- 让跨轮次、跨线程、跨阶段执行都能持续对齐同一目标

## Core Rule

后续凡是涉及主链路方向、阶段收口、主模块改造、测试口径调整、跨线程延续，都不能只靠口头共识推进。

必须通过明确的计划、审查、执行和交接流程来约束。

## Required Skills

本项目后续默认使用以下四个 skill：

- `$plan`
- `$review`
- `$refactor-with-plan`
- `$thread-handoff-starter`

## Skill Roles

### `$plan`

用途：

- 在实现前形成正式计划
- 固定目标边界、阶段目标、验收标准
- 明确当前工作属于主路径、baseline、fallback 还是配套工作

在本项目里，以下情况必须先用 `$plan`：

- 要调整主链路定义
- 要新增或删除主链路步骤
- 要改变 `fast / quality` 路由含义
- 要修改测试口径或“完成”定义
- 要推进中大型阶段性工作

推荐模式：

- 常规阶段规划：`$plan`
- 高风险或容易跑偏的阶段：`$plan --consensus`

### `$review`

用途：

- 对已写好的计划做 reviewer-only 审查
- 强制区分“计划作者”和“计划批准者”

在本项目里，以下情况必须过 `$review`：

- 任何主链路相关计划
- 任何涉及“小模型抽取式压缩”的计划
- 任何会改变评测结论口径的计划
- 任何会影响“完成度”或“阶段收口”表述的计划

规则：

- 写计划的人不能自己批准计划
- 没有 `$review` 通过，不宣称方向收口

### `$refactor-with-plan`

用途：

- 对中大型代码调整执行“先计划、后实施、再回写”的闭环

在本项目里，以下情况必须用 `$refactor-with-plan`：

- 改 `pipeline` 主编排
- 改 `routing`
- 改 `compression`
- 改 `evidence assembly`
- 改主输出 contract
- 改影响主链路的多文件重构

规则：

- 先写 `docs/plans/` 下的计划文档
- 用户确认后再改代码
- 改完后回写实际偏差与验证结果

### `$thread-handoff-starter`

用途：

- 跨线程继续工作时固定上下文，避免重新发散

在本项目里，以下情况必须用 `$thread-handoff-starter`：

- 要结束当前线程并在新线程继续
- 当前阶段边界已经确定，下一阶段要开始
- 已经形成正式计划，但执行要切换上下文

规则：

- handoff 文档里必须明确：
  - 当前已确认目标
  - 当前 baseline 是什么
  - 什么还不是最终方案
  - 下一线程唯一目标是什么

## Required Workflow

后续主链路相关工作默认遵循以下顺序：

```text
1. 用 $plan 固定阶段目标
2. 用 $review 审查计划
3. 如涉及主模块改造，用 $refactor-with-plan 执行
4. 阶段结束或切线程前，用 $thread-handoff-starter 固定上下文
```

## Mandatory Gates

### Gate 1: No Plan, No Mainline Work

没有正式计划，不进入主链路实现。

适用范围：

- rerank 主链路调整
- passage split 主模块调整
- neighbor expansion 主模块调整
- small-LLM compression 引入或改造
- evaluation 口径升级

### Gate 2: No Review, No Direction Closure

没有 reviewer 审核通过，不宣布：

- “方案成立”
- “方向收口”
- “主路径已定”
- “可以进入执行”

### Gate 3: No Real-Effect Evidence, No Production Claim

没有真实效果证据，不允许写出以下表述：

- “生产可用”
- “最终方案成立”
- “主链路已完成”
- “已经对下游有价值”

## Mapping To This Project

针对当前项目，skill 使用制度应重点约束以下几类事项：

### 1. 主链路设计变更

必须：

- 先 `$plan --consensus`
- 再 `$review`

### 2. 小模型抽取式压缩引入

必须：

- 先 `$plan --consensus`
- 再 `$review`
- 执行时走 `$refactor-with-plan`

### 3. 测试体系从 mock 走向生产效果验证

必须：

- 先 `$plan`
- 若要改变阶段门禁或验收定义，必须 `$review`

### 4. 多阶段、多线程推进

必须：

- 每次切线程前用 `$thread-handoff-starter`

## What This Governance Prevents

这套制度主要防止以下问题再次发生：

- baseline 被误写成最终方案
- mock 结果被误写成生产效果
- 状态页、路线图和原始目标方案脱节
- 多轮推进中目标边界逐渐漂移
- 代码先改了，文档和验收标准才被动追认

## Operating Reminder

后续在本项目里，只要出现以下情况，就应该主动停下来检查是否该启用 skill 流程：

- 想修改主链路
- 想改完成定义
- 想把某个阶段说成“收口”
- 想开始一轮中大型改造
- 想切到新线程继续

如果答案是“会影响主线”，就不要直接开干，先走 skill 流程。

