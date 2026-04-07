# Core Path Completion Definition

## Goal

这份文档定义“核心路径何时算完成”。

这里的核心路径指：

```text
Chunk Re-rank -> In-Chunk Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> Downstream Answer Layer
```

增强路径中的“小模型抽取式压缩 -> Evidence Assembly”不属于当前完成定义的必选项。当前规则压缩也不属于正式核心路径定义。

## Guiding Principle

核心路径的完成，不应只看规则实现是否跑通，也不应只看 token 是否下降。

更合理的标准是：

- 输出结构没有坏掉
- 过滤后的上下文窗口更适合下游回答层使用
- 高风险问题上没有明显丢失关键约束与例外

因此，完成定义采用三层验证：

1. 结构底线检查
2. 下游回答效果 A/B 评估
3. LLM judge 的上下文窗口质量盲评

## Dynamic Recall Budget

核心路径中的 reranking，不建议长期采用固定条数的强制保留池。

更合理的原则是：

- 以窗口片段与当前问题的语义相关度为主
- 结合问题意图类型动态决定保留规模
- 在覆盖度与精度之间做可解释的权衡

这里建议统一使用项目内术语：

- `Chunk`: 上游召回的大块文本
- `Passage`: 高分 chunk 内结构化切分后的片段
- `Window`: rerank、筛选、邻域扩展后，最终送入下游回答层的上下文窗口

不建议在正式文档中再引入 `Trunk` 作为并行术语，以免和 `Chunk` / `Window` 混用。

## Intent-Driven Retention Policy

建议把核心路径的动态召回建立在问题意图上，而不是只依赖固定 `top_k`。

当前可采用下面的工作口径：

- `option-enumeration`
  - 用户想了解可执行事项、解决方案、候选路径
  - 应优先保障覆盖度
  - 保留所有语义相关且代表不同方案路径的窗口片段
- `procedure`
  - 用户想获得执行步骤、落地流程、目标实现路径
  - 应优先保障精度与步骤连续性
  - 只保留高相关且包含清晰步骤逻辑的片段
- `generic-info`
  - 用户想做概念解释、事实查询、一般性对比或信息确认
  - 应在完整性与简洁性之间平衡
  - 按语义相关度阈值动态筛选核心片段

如果后续继续保留 `factoid / procedure / policy / comparison` 这套分类，建议做如下映射：

- `factoid` -> `generic-info`
- `procedure` -> `procedure`
- `comparison` -> `option-enumeration` 或 `generic-info`
- `policy` -> 高风险 `generic-info`，默认采用更保守窗口策略

关键点不是名称本身，而是：

- 不同意图类型应有不同的保留预算
- 不能再把所有问题都塞进同一套固定 `top_k_docs / top_k_passages / neighbor_window`

## Reverse Window Validation

完成动态 reranking 与窗口筛选后，必须在线引入大语言模型执行反向验证。

这一步的目标不是让模型重新回答问题，而是判断：

- 过滤后的窗口是否仍足以支撑回答
- 是否遗漏了关键内容
- 冗余是否已经降到合理水平
- 当前窗口是否符合该问题的意图需求

推荐输入：

- 用户原始问题
- 原始 chunk 集合
- 过滤后窗口集合

推荐判断维度：

- answerability
- key evidence preservation
- important missing information
- redundancy level
- intent fit

推荐输出：

```json
{
  "window_is_adequate": "yes|no|partial",
  "key_information_missing": "yes|no",
  "redundancy_level": "low|medium|high",
  "intent_fit": "good|partial|poor",
  "adjustment_needed": "yes|no",
  "reason": "short explanation"
}
```

如果 judge 认为窗口不充分或意图匹配差，应允许进入二次调整，而不是直接把当前窗口视为最终结果。judge 在线失败时，必须触发预定义的 timeout / fallback 策略。

当前第一版默认值：

- `judge_timeout_seconds = 3.0`
- `judge_failure_mode = fail_soft`

`fail_soft` 的含义是：

- judge 超时或失败时，不把当前请求静默视为通过
- 优先进入保守兜底或增强路径
- 如果增强路径也不可用，允许输出核心路径结果
- 但必须在 trace 中留下明确的降级标记

## Layer 1: Structural Gates

这一层不回答“效果好不好”，只回答“是否出现明显坏输出”。

必须检查：

- 输出非空
- `provenance` 可回溯
- passage 顺序稳定
- 无明显重复片段
- token 数相比原始 chunks 有下降
- 邻域扩展后没有破坏文档局部连续性

建议记录：

- 原始 token 数
- 过滤后 token 数
- token reduction
- evidence count
- provenance completeness

如果这一层不通过，不进入后续效果评估。

## Layer 2: Downstream Answer A/B Eval

这是核心路径完成定义中的主评估层。

对同一条样本，构造两套回答输入：

- `Context A`: 原始 large chunks
- `Context B`: 核心路径过滤后的 context

使用同一个下游回答模型，分别基于 `Context A` 和 `Context B` 生成回答：

- `Answer A`
- `Answer B`

如果样本有 gold answer，也一并提供。

这一层的目标不是评估“文本更短”，而是评估：

- 过滤后的上下文是否仍然足以回答问题
- 过滤后的上下文是否让回答更稳定
- 过滤后的上下文是否更少引入噪声和幻觉

建议评估维度：

- correctness
- completeness
- groundedness
- hallucination risk
- constraint preservation

推荐输出字段：

```json
{
  "winner": "a|b|tie",
  "correctness": {
    "a": "better|tie|worse",
    "b": "better|tie|worse"
  },
  "completeness": {
    "a": "better|tie|worse",
    "b": "better|tie|worse"
  },
  "groundedness": {
    "a": "better|tie|worse",
    "b": "better|tie|worse"
  },
  "constraint_preservation": {
    "a": "better|tie|worse",
    "b": "better|tie|worse"
  },
  "reason": "short explanation"
}
```

## Layer 3: LLM Judge Window Eval

这一层不看最终回答，而是直接评估“过滤后的上下文窗口是否更适合作为回答输入”。

输入应包含：

- `query`
- `original_context`
- `filtered_context`

judge 的任务是判断：

- 过滤后窗口是否更适合下游回答层消费
- 关键证据是否被保留
- 限制条件、例外说明、适用范围是否被保留
- 无关噪声是否显著减少
- 当前窗口是否匹配该问题的意图需求

推荐输出字段：

```json
{
  "filtered_is_better_window": "yes|no|tie",
  "key_evidence_preserved": "yes|no",
  "important_constraints_missing": "yes|no",
  "noise_reduced": "yes|no",
  "intent_fit": "good|partial|poor",
  "risk_level": "low|medium|high",
  "reason": "short explanation"
}
```

## LLM Judge Protocol

为了减少 judge 自身带来的偏差，建议固定以下规则：

- 盲评：不要告诉 judge 哪个是原始上下文，哪个是过滤后上下文
- 随机顺序：A/B 顺序随机化
- 结构化输出：强制 JSON 或等价结构化格式
- 回答模型与 judge 模型分离
- `policy`、`procedure`、中文复杂问句样本应加入人工抽检
- 在线调用必须配置 timeout、失败回退与最大重试次数

## Recommended Acceptance Gates

下面是一版已确认的第一版门槛，可作为核心路径的完成定义起点。

### Hard Gates

- `provenance` 完整率达标
- 输出非空率达标
- token reduction 达到最低目标
- 不出现明显重复与空窗口

### Effect Gates

- 过滤后回答质量相对原始上下文不下降
- `constraint preservation` 不下降
- 在高风险样本中不出现系统性漏约束

### LLM Judge Gates

- `filtered better or tie >= 80%`
- `filtered worse <= 10%`
- 在 `policy / procedure` 子集上：
  - `important_constraints_missing <= 5%`

## Suggested Initial Thresholds

第一版默认阈值如下：

- `token reduction >= 25%`
- 回答正确性不低于原始上下文
- 回答完整性不低于原始上下文
- 限制条件保留率不低于原始上下文
- judge 认为 `filtered context` 更好或不差的比例不低于 `80%`
- judge 认为 `filtered context` 更差的比例不高于 `10%`

这些阈值应作为可配置参数实现；当前版本先按此生效，后续再根据真实样本结果修正。

## High-Risk Sample Classes

以下样本应单独统计，并保留人工复核：

- `policy`
- `procedure`
- 权限 / 审批类问题
- 带例外条款的问题
- 中文与中英文混合问题

这些样本不宜只看平均分。

## What Does Not Count As Completion

下面这些结果，单独存在时都不能算“核心路径完成”：

- 只有 unit tests 通过
- 只有 mock 测试通过
- 只有 token 降低
- 只有输出 contract 稳定
- 只有 rerank 服务可调用

核心路径完成必须同时证明：

- 结构可靠
- 回答效果不退化
- 过滤后的窗口更适合作为下游回答输入

## Recommended Next Step

在正式实现新的完成门槛前，建议先补一批用于 A/B 与 judge 评估的高质量样本集，至少覆盖：

- factoid
- procedure
- policy
- comparison
- 中文企业知识库问句

这批样本将成为核心路径完成定义的第一版基准集。
