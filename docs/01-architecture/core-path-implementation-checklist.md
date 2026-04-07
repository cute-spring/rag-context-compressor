# Core Path Implementation Checklist

## Goal

这份清单只覆盖核心路径的落地工作：

```text
Chunk Re-rank -> In-Chunk Structured Passage Split -> Passage Re-rank -> Neighbor Expansion -> Downstream Answer Layer
```

增强路径中的小模型抽取式压缩与 evidence assembly 不属于本清单的必做项。当前规则压缩也不属于正式核心路径。

## Execution Checklist

- 明确核心路径的正式输入输出 contract
- 实现稳定的 chunk rerank 输入与分数输出
- 实现高分 chunk 内结构化 passage 切分
- 实现 passage rerank，并保留可解释分数
- 实现 neighbor expansion，并保证局部连续性
- 将 `Chunk / Passage / Window` 术语落实到代码与输出结构
- 将固定 `top_k` 逻辑替换为“意图 + 相关性 + 安全上限”的动态窗口预算
- 引入最小可用的意图分类结果，并进入 window 构建逻辑
- 明确 `INTENT_POLICY` 的保守保留策略
- 保证核心路径输出可直接送入下游回答层
- 核心路径输出应包含下游生成最终答案所需的必要结构化信息：`id`、`title`、`passage`、`metadata`
- 支持用户为每个原始 chunk 注入自定义 metadata，并在过滤后的 passage / window 中继续携带
- 保留 trace，记录意图、预算、筛选原因和窗口结果
- 在线接入 LLM 反向验证

## Done Definition

核心路径完成至少应满足：

- 可以稳定生成非空 window
- provenance 可追溯
- token 相比原始 chunks 有下降
- 不出现明显重复与空窗口
- 高风险样本上不系统性丢失关键约束
- 在 A/B 回答评估中不劣于原始上下文
- 在 LLM judge 窗口评估中达到当前完成门槛

## Not In Scope

当前不属于核心路径完成条件：

- 小模型抽取式压缩
- 当前规则压缩
- evidence assembly 的增强版能力
- 自动二次调整闭环
- 增强路径的复杂重召回
