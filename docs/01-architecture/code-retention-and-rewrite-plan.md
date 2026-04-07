# Code Retention And Rewrite Plan

## Goal

这一页回答一个很实际的问题：

- 当前代码哪些值得保留
- 哪些应该重写
- 哪些应该降级、归档或后续删除

结论先说：

- **不建议全删重写**
- 当前仓库里有一批已经有明确复用价值的基础设施层代码
- 真正需要重做的是**核心决策层和主链路组织方式**

## Why Not Full Rewrite

全删重写看起来干净，但对当前项目不是更快的方案。

原因有三点：

1. 我们已经有可复用的数据模型、外部服务接入、评测骨架和文档体系
2. 当前主要偏差在“策略与主路径定义”，不是底层完全失效
3. 全删会把已有测试数据组织、CLI、报告和接口约定一起清空，重建成本高

因此推荐策略是：

- **保留基础设施层**
- **重写核心决策层**
- **逐步淘汰旧主线**

## Keep

这一部分建议保留，作为后续实现的稳定底座。

### 1. Dataset Schema And Loaders

建议保留：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/schema.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/schema.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/loader.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/loader.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/serialization.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/serialization.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/regression.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/datasets/regression.py)

原因：

- 这些文件已经把 `Document / Passage / Evidence / Sample` 的基本模型沉淀下来了
- 现有 `eval_data/` 也是围绕这套结构组织的
- 新方案不需要推翻这层，只需要在输出 contract 上升级

### 2. Rerank Service Adapter

建议保留：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/adapters/rerank.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/adapters/rerank.py)

原因：

- rerank 是当前真实生产链路中最明确需要保留的外部能力
- 健康检查、strict / fail-open 经验已经沉淀在这里
- 后续只需要把它和新的 core path、judge 逻辑更好地整合

### 3. Passage Split And Neighbor Expansion Basics

建议保留：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/chunking.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/chunking.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/neighbor_expansion.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/neighbor_expansion.py)

原因：

- 新主线明确需要 `In-Chunk Structured Passage Split` 和 `Neighbor Expansion`
- 当前实现虽然简单，但方向和职责是对的
- 更适合在此基础上增强，而不是推倒重来

### 4. Evaluation And Report Skeleton

建议保留：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/metrics.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/metrics.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/runner.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/runner.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/report.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/report.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/compare.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/eval/compare.py)

原因：

- 这些文件承载了离线评测、报告输出、版本对比的基础设施
- 需要改的是指标和流程，不是完全换掉整套评测层

### 5. New Answer Window v2 Skeleton

建议保留并继续扩展：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/answer_window.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/answer_window.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/interfaces.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/interfaces.py)

原因：

- 这部分已经在向新主线靠拢
- 尤其是 `answer-window.v2`、增强决策 callback、结构化 metadata 透传，这些都应该成为后续主线基础

## Rewrite

这一部分不是“没价值”，而是**方向仍可参考，但当前实现不能继续作为正式主路径**。

### 1. Retrieval Postprocess Mainline

需要重写：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/retrieval_postprocess.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/retrieval_postprocess.py)

原因：

- 当前它仍以 `compressed-evidence.v1` 和规则压缩为主
- 固定 `top_k_docs/top_k_passages/neighbor_window`
- 尚未落入我们现在确认的 `core path + online judge + optional enhancement` 结构

重写目标：

- 核心路径不再依赖规则压缩
- 支持动态预算
- 支持单标签意图分类
- 支持在线必跑 judge
- 支持 `fail_soft`
- 统一输出 `answer-window.v2`

### 2. Routing Logic

需要重写：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/routing.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/routing.py)

原因：

- 当前路由仍是英文启发式、偏 `fast / quality / auto`
- 不符合新的 `intent + dynamic budget + judge-driven adjustment` 主线

重写方向：

- 用单标签意图分类代替简单英文问句启发式
- 把预算、阈值、增强路径准入统一纳入策略层

### 3. CLI Mainline Semantics

需要重写或至少重构语义：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/process_evidence.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/process_evidence.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/evaluate.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/evaluate.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/evaluate_rerank.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/evaluate_rerank.py)

原因：

- 当前 CLI 语义仍大量围绕旧的 `compressed-evidence` 主路径
- 需要转到 `window generation + judge verification + A/B evaluation`

### 4. Legacy Rule-Based Core Assumptions

需要降级出主线：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/compression.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/compression.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/evidence_assembly.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/evidence_assembly.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/answer_synthesis.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/strategies/answer_synthesis.py)

原因：

- 这些实现可以保留为 baseline、fallback 或对照实验
- 但不应继续被视为核心路径完成的必要组成部分

## Archive Or Deprecate Candidates

这一部分建议逐步归档，不再作为当前主线继续投入。

### 1. Legacy TypeScript Prototype Line

这些旧文件已经删除，不再保留为活跃噪音：

- `src/cli.ts`
- `src/index.ts`
- `src/pipeline.ts`
- `src/core/interfaces.ts`
- `src/core/types.ts`
- `src/demo/mockAdapters.ts`

原因：

- 当前主实现和文档重心都已经转到 Python
- 这条 TypeScript 线目前更像早期原型，不是活跃主线
- 在没有明确恢复需求前，不建议继续双线推进

处理建议：

- 已删除，不再回到主线
- 若未来需要保留历史记录，可在仓库外部归档，而不是继续留在当前主目录

### 2. Mock-First Demo Helpers

建议降级为辅助工具：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/mock.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/pipeline/mock.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/predict_mock.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/predict_mock.py)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/reference_retrieval_demo.py`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/src/rag_context_compressor/cli/reference_retrieval_demo.py)

原因：

- 这些工具可以继续用于演示、冒烟或离线调试
- 但不应再主导“生产效果是否成立”的结论

## Delete Criteria

下面这些条件满足后，再考虑真正删除旧实现，而不是现在就全删。

### Can Delete Legacy Rule Mainline When

满足以下条件后，可考虑删除旧规则主线：

1. 新 core path 已能稳定生成 `answer-window.v2`
2. 在线 judge 已正式接入，并验证 `timeout=3.0s` + `fail_soft`
3. 动态预算和意图分类已替代旧 `fast / quality / auto`
4. 关键 CLI 已切换到新主线
5. 回归集和 benchmark 已迁移到新验收口径

### Can Delete TypeScript Prototype When

满足以下条件后，可考虑删除 `src/*.ts` 原型线：

1. Python 主线的接口和 CLI 已完全覆盖当前使用场景
2. 仓库说明中不再把 TypeScript 原型作为 active path
3. 没有依赖它的 demo、脚本或文档入口

## Recommended Execution Order

建议按下面顺序推进，避免一边删一边失去落脚点。

1. 保留 dataset、adapter、eval 基础设施层
2. 重写 `retrieval_postprocess.py` 主链路
3. 重写 `routing.py` 为意图和动态预算驱动
4. 接入在线 judge 与 `fail_soft`
5. 把 CLI 迁到 `answer-window.v2`
6. 把规则压缩降级为 baseline / fallback
7. 清理其他无关旧实现和生成物
8. 新主线稳定后，再做少量必要补强

## Current Decision

当前正式决策如下：

- **不进行全量删除重写**
- **保留基础设施层**
- **重写核心决策层**
- **逐步淘汰旧主线**
- **TypeScript 原型线与 Node 构建链路已删除**
