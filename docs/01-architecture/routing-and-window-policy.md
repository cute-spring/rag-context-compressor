# Routing And Window Policy

## Status

当前文档定位为 `v1.0 working baseline`。

它用于收口：

- 路由决策
- 动态窗口预算
- 增强路径触发
- LLM 反向验证
- 二次调整与兜底

这份文档定义当前阶段的正式默认策略。参数允许后续按真实样本修正，但本版默认值即为第一版生效值。

## 1. General Rules

1. 本规范是 routing、window 构建、增强路径准入与反向验证的统一执行规则。
2. 核心原则是：不采用全局统一固定 `Top-K`，而是按意图、相关性分布与窗口预算动态决策。
3. 当前阶段默认先完成核心路径；增强路径只在满足条件时触发。
4. 核心路径不保留当前规则压缩作为正式组成部分。

统一术语如下：

- `Chunk`: 上游召回的原始大块文本
- `Passage`: 从高分 chunk 内结构化切分出的片段
- `Window`: 经筛选、邻域扩展和必要校验后，最终送入下游回答层的上下文窗口

正式文档中不再引入 `Trunk` 作为并行术语。

## 2. Scope

本规范适用的执行链路为：

```text
Intent Identification
-> Chunk Retrieval Input
-> Chunk Re-rank
-> In-Chunk Passage Split
-> Passage Re-rank
-> Window Construction
-> Optional Reverse Validation
-> Optional Adjustment
-> Downstream Answer Layer
```

增强路径仅在需要时插入：

```text
-> Optional Enhancement Path
-> Re-retrieval / Wider Expansion / Small-LLM Compression / Evidence Assembly
```

## 3. Intent Taxonomy

系统应先完成问题意图识别，并将其作为后续预算与路由决策的核心输入。

当前建议的一级分类如下：

- `INTENT_ENUMERATION`
  - 用户关注可执行事项、解决思路、候选方案、实现路径
- `INTENT_PROCEDURE`
  - 用户关注执行流程、步骤顺序、具体操作方式
- `INTENT_INFORMATION`
  - 用户关注概念解释、事实确认、背景说明、一般信息查询
- `INTENT_COMPARISON`
  - 用户关注多对象对比、优劣判断、选择建议
- `INTENT_POLICY`
  - 用户关注规则、权限、审批、约束、例外、适用范围

其中 `INTENT_POLICY` 应视为高风险意图，默认采用更保守的窗口构建策略。

## 4. Routing Principles

路由决策不应只依赖固定 `top_k` 参数，而应综合以下因素：

- query 意图类型
- chunk / passage 与 query 的语义相关度分布
- 当前窗口长度预算
- 是否需要覆盖多种候选方案
- 是否需要保留连续步骤或限制条件
- 当前系统负载与延迟预算

当前统一执行原则：

- 低风险、单点事实类问题优先走核心路径
- 高风险、约束密集、证据分散的问题优先进入增强路径或反向验证
- 当核心路径输出不足以支撑回答时，必须允许升级

### 4.1 Language Strategy

第一版语言策略正式约束如下：

- 中文和英文先共用一套默认预算参数
- 语言信息只作为路由、judge 和 trace 的辅助信号
- 当前版本不单独维护中文预算表和英文预算表

这意味着：

- 不因为输入语言不同而切换到另一套 passage cap / threshold 默认值
- 预算逻辑先保持统一，后续再基于真实样本决定是否需要拆分 profile

如果后续发现语言差异已经实质影响效果，再单独演进为多 profile 机制；第一版不提前复杂化。

## 5. Dynamic Window Budget

### 5.1 Budget Rule

不采用“所有问题统一固定保留 N 条 passage”的策略。

采用以下更稳定的规则：

- 先对 chunk 做相关性排序
- 在高分 chunk 内切分 passage
- 再按意图类型与 passage 相关性分布动态构建 window
- 始终保留安全上限，避免窗口无限扩张

### 5.2 Intent-Specific Policy

`INTENT_ENUMERATION`

- 优先保障覆盖度
- 保留不同方案路径对应的有效 passage
- 不因单一高分结果过早裁掉其他候选方向

`INTENT_PROCEDURE`

- 优先保障步骤连续性与执行完整性
- 只保留高相关且具备步骤逻辑的 passage
- 邻域扩展应更保守地保留前后步骤依赖

`INTENT_INFORMATION`

- 在完整性与简洁性之间平衡
- 保留核心解释性 passage
- 降低无关背景噪声

`INTENT_COMPARISON`

- 保证不同对比对象得到均衡覆盖
- 不允许只保留单边证据就直接输出 window

`INTENT_POLICY`

- 优先保障限制条件、例外条款、适用范围
- 不允许为了压缩而激进删减约束信息
- 默认比 `INTENT_INFORMATION` 使用更保守窗口策略

### 5.3 Default Parameter Profile

下面的数字作为第一版默认生效参数，不作为永久固定标准：

- `INTENT_ENUMERATION`
  - relevance threshold: `>= 0.50`
  - window passage cap: `<= 12`
- `INTENT_PROCEDURE`
  - relevance threshold: `>= 0.70`
  - window passage target: `3-6`
- `INTENT_INFORMATION`
  - relevance threshold: `>= 0.60`
  - window passage cap: `<= 8`
- `INTENT_COMPARISON`
  - relevance threshold: `>= 0.60`
  - per-object passage target: `2-4`
  - total passage cap: `<= 8`
- `INTENT_POLICY`
  - relevance threshold: `>= 0.65`
  - window passage cap: `<= 10`
  - keep-neighbor bias: `higher`

全局底线：

- relevance `< 0.50` 的 passage 默认丢弃
- 如果没有任何达标 passage，不直接输出最终 window

这些参数应被实现为可配置默认值；当前版本先按以下默认值生效，待真实样本跑过后再修正。

## 6. Enhancement Path Admission

满足任一条件时，应允许进入增强路径：

1. 初始召回 chunk 整体质量偏低，无法形成可用 window
2. `INTENT_PROCEDURE` 下无法形成连续、完整的步骤信息
3. `INTENT_ENUMERATION` 下只覆盖单一路径，缺少基本方案广度
4. `INTENT_COMPARISON` 下只覆盖单边对比对象
5. `INTENT_POLICY` 下缺少关键限制条件、例外说明或适用范围
6. LLM 反向验证判定 window 不足以支撑回答

增强路径可执行的动作包括：

- 扩大上游 chunk 召回范围
- 重新进行更细粒度的 passage 切分
- 扩大邻域扩展范围
- 定向补充相关章节或文档片段
- 在增强版本中接入小模型抽取式压缩与 evidence assembly

增强路径准入逻辑先保持简单实现，只保留一个用户自定义回调入口。

推荐提供类似能力：

- `enhancement_decision_mode = builtin | callback`
- `enhancement_decision_callback.decide(query, intent, chunks, passages, window, trace) -> decision`

其中：

- `builtin`: 仅使用系统默认规则
- `callback`: 完全交由用户回调决定

第一版不强制实现 `hybrid` 编排，避免把主线做复杂；如果后续确实需要，再从 `callback` 语义上自然扩展即可。

## 7. Reverse Validation

### 7.1 Principle

LLM 反向验证的作用不是替代回答模型，而是判断当前 window 是否合理。

判断重点是：

- 当前 window 是否足以支撑回答
- 是否遗漏了关键信息
- 冗余是否已经降到合理水平
- 是否符合该问题的意图需求

### 7.2 Input

推荐输入：

- 用户原始问题
- 意图分类结果
- 原始 chunk 列表
- 候选 window

### 7.3 Required Dimensions

必须评估：

- completeness
- relevance
- intent fit
- redundancy
- answerability

### 7.4 Verdict Levels

- `PASS`
  - 当前 window 可直接用于下游回答
- `WARNING`
  - 有轻微冗余或少量信息缺失，可做局部修正
- `FAIL`
  - 关键信息缺失、意图明显不匹配或冗余严重，必须调整

### 7.5 Invocation Rule

LLM 反向验证在当前版本中默认在线必跑。

这意味着：

- 每个最终候选 window 都需要进入 judge 验证
- judge 结果直接参与是否放行、局部调整或升级到增强路径
- 后续若有性能压力，可通过配置调优，但当前默认行为不做抽样跳过

在线必跑场景下，必须同时定义：

- judge timeout
- judge failure fallback
- 最大调整次数
- 最终兜底输出策略

当前第一版默认值：

- `judge_timeout_seconds = 3.0`
- `judge_failure_mode = fail_soft`

这里的 `fail_soft` 指：

- judge 超时或失败时，不静默放过
- 优先进入保守兜底或增强路径
- 如果增强路径也不可用，允许输出核心路径结果
- 但必须在 trace 中明确标记为降级放行

## 8. Adjustment Policy

### 8.1 Missing Information

如果判定为关键信息缺失：

- 下调相关性阈值一个小步长
- 补充次高分且语义相关的 passage
- 如果仍不达标，进入增强路径

### 8.2 Severe Redundancy

如果判定为冗余过高：

- 上调相关性阈值一个小步长
- 剔除低分或重复 passage
- 按意图收紧窗口上限

### 8.3 Intent Mismatch

如果判定为意图不匹配：

- 按修正后的意图重新执行筛选
- 废弃当前候选 window
- 重新构建上下文

### 8.4 Mild Warning

如果只是轻微冗余或轻微缺失：

- 小范围裁剪或补充 `1-2` 条 passage
- 不强制进入增强路径

### 8.5 Retry Limit

为避免循环调整，必须设置最大重试次数：

- 最多一次局部调整
- 最多一次增强路径升级
- 仍未通过时，输出增强路径结果并终止

## 9. Execution Flow

```text
User Query
-> Intent Identification
-> Chunk Input
-> Chunk Re-rank
-> In-Chunk Passage Split
-> Passage Re-rank
-> Window Construction
-> Enhancement Admission Check
-> Optional Reverse Validation
-> Optional Adjustment
-> Final Window
-> Downstream Answer Layer
```

## 10. What Is Stable Vs Configurable

稳定规则：

- 使用统一术语 `Chunk / Passage / Window`
- 意图驱动预算
- 高风险问题保守保留约束
- LLM 反向验证在线必跑
- 反向验证失败允许升级
- 必须设置重试与终止条件

可配置项：

- relevance threshold
- per-intent passage cap
- neighbor expansion size
- judge timeout / fallback policy
- 增强路径触发的默认阈值
- enhancement decision callback

## 11. Adoption Notes

这份规范适合当前阶段直接采纳，但建议按以下方式执行：

1. 先作为执行草案生效
2. 先落核心路径相关规则
3. 再逐步补增强路径和自动二次调整
4. 参数通过真实评测样本持续校正

只有在完成若干轮真实数据验证后，才建议升级为严格冻结的 `v1.0`。
