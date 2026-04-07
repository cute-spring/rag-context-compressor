# Data And Evaluation Usage Plan

## Goal

这一页回答一个具体问题：

- 现有 `eval_data/` 里的数据，在**新方案**下各自该怎么用
- 哪些数据用于开发冒烟，哪些用于回归，哪些用于版本级验收
- 哪些历史报告还能参考，哪些不应再作为新主线的结论依据

当前默认的新主线是：

```text
Query
-> Chunk Re-rank
-> In-Chunk Structured Passage Split
-> Passage Re-rank
-> Neighbor Expansion
-> Core Window
-> Online LLM Judge
-> Final Window
-> Downstream Answer Layer
```

增强路径仍然存在，但不作为当前核心路径完成的前提。

## Usage Principles

### 1. 先分层使用，不混用

现有数据按用途分成四层：

- `normalized/`：统一 schema 的原始可运行样本
- `curated/smoke/`：开发冒烟
- `curated/regression/`：固定回归
- `curated/benchmark/`：版本级评测

### 2. 旧报告可参考，不可直接当新主线结论

`eval_data/reports/` 里很多报告是基于旧的 `compressed-evidence` / `predict_mock` / lexical-vs-rerank 口径产出的。

这些结果：

- 可以作为历史对照材料
- 不能直接作为当前 `core window + online judge` 主线的最终验收依据

### 3. 数据先复用，再补专项集

当前数据足够支撑：

- loader 验证
- rerank 与窗口构建初步回归
- benchmark 级离线对比

但还不足以完整支撑：

- 意图分类精度验证
- 动态窗口预算验证
- 在线 judge 放行/降级验证

因此现有数据要先复用，同时后续补专项数据集。

## Current Data Inventory Mapping

### A. `eval_data/normalized/`

这些文件是统一 schema 输入层，不是最终验收集，但它们是所有下游子集的来源。

#### `demo-smoke.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/demo-smoke.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/demo-smoke.jsonl)

用途：

- 开发期最小冒烟样本
- 验证 loader、pipeline、contract、CLI 是否跑通
- 验证 `answer-window.v2` 是否可生成

不适合：

- 判断策略好坏
- 判断动态预算是否合理
- 判断在线 judge 效果

结论：

- **保留**
- **仅用于开发冒烟**

#### `candidates-smoke.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/candidates-smoke.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/candidates-smoke.jsonl)

用途：

- 参考检索候选集结构验证
- adapter / retrieval demo 辅助数据

不适合：

- 主链路验收

结论：

- **保留**
- **仅作为检索或 adapter 调试数据**

#### `hotpotqa-validation-300.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/hotpotqa-validation-300.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/hotpotqa-validation-300.jsonl)

用途：

- 多跳证据链验证
- neighbor expansion 是否保住上下文链条
- 判断 core window 是否足以支撑多跳回答

推荐在新主线下重点看：

- supporting evidence coverage
- 多跳问题在过滤前后是否退化
- `filtered better or tie`

结论：

- **保留**
- **作为多跳专项评测源数据**

#### `financebench-train-150.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/financebench-train-150.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/financebench-train-150.jsonl)

用途：

- 企业文档问答风格验证
- groundedness、证据密度、限制条件保持

推荐在新主线下重点看：

- 是否漏掉关键限制条件
- 是否更适合作为最终回答窗口
- 在线 judge 对企业文档场景的稳定性

结论：

- **保留**
- **作为高价值企业场景验收源数据**

#### `boolq-train-200.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/boolq-train-200.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/normalized/boolq-train-200.jsonl)

用途：

- 单文档信息判断
- 验证窗口是否被过度裁剪

推荐在新主线下重点看：

- 基础信息查询类问题的窗口紧凑度
- token 降低后是否影响正确判断

结论：

- **保留**
- **作为低复杂度信息类问题专项数据**

### B. `eval_data/curated/smoke/`

#### `hotpotqa-smoke.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/smoke/hotpotqa-smoke.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/smoke/hotpotqa-smoke.jsonl)

用途：

- 快速验证多跳样本不会立刻退化
- 发布前最小 smoke 补充

结论：

- **保留**
- **与 `demo-smoke` 一起作为最小冒烟套件**

### C. `eval_data/curated/regression/`

这些文件应当成为新主线的**固定回归集**。

#### `mixed-regression.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression.jsonl)

用途：

- 最小固定回归集
- 每次主流程逻辑调整后快速回归

结论：

- **保留**
- **作为最小回归套件**

#### `mixed-regression-expanded-100.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression-expanded-100.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression-expanded-100.jsonl)

用途：

- 中等规模日常回归
- 比最小回归更能看出窗口策略漂移

结论：

- **保留**
- **用于日常功能和参数回归**

#### `mixed-regression-expanded-150.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression-expanded-150.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/mixed-regression-expanded-150.jsonl)

用途：

- 当前最推荐的主回归集
- 用来观察：
  - `token reduction >= 25%`
  - `filtered better or tie >= 80%`
  - `filtered worse <= 10%`

结论：

- **保留**
- **作为当前默认主回归集**

#### `hotpotqa-regression*.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/hotpotqa-regression.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/hotpotqa-regression.jsonl)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/hotpotqa-regression-expanded-50.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/hotpotqa-regression-expanded-50.jsonl)

用途：

- 专项验证多跳问题
- 看邻域扩展和窗口裁剪是否破坏证据链

结论：

- **保留**
- **作为多跳专项回归集**

#### `financebench-regression*.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/financebench-regression.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/financebench-regression.jsonl)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/financebench-regression-expanded-50.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/financebench-regression-expanded-50.jsonl)

用途：

- 企业文档场景专项回归
- 看 groundedness、限制条件保持和 window 质量

结论：

- **保留**
- **作为高风险企业场景回归集**

#### `boolq-regression-expanded-50.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/boolq-regression-expanded-50.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/regression/boolq-regression-expanded-50.jsonl)

用途：

- 信息查询类低复杂度问题回归
- 观察窗口收缩是否过头

结论：

- **保留**
- **作为信息类问题专项回归集**

### D. `eval_data/curated/benchmark/`

这些文件应当成为版本级、里程碑级验收集。

#### `mixed-benchmark-450.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/mixed-benchmark-450.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/mixed-benchmark-450.jsonl)

用途：

- 中等规模版本级对比
- 比 `650` 更便宜，适合预发布检查

结论：

- **保留**
- **作为预发布 benchmark**

#### `mixed-benchmark-650.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/mixed-benchmark-650.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/mixed-benchmark-650.jsonl)

用途：

- 当前最推荐的版本级综合 benchmark
- 用于比较不同版本的整体窗口质量和回答表现

结论：

- **保留**
- **作为当前默认主 benchmark**

#### `hotpotqa-benchmark-300.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/hotpotqa-benchmark-300.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/hotpotqa-benchmark-300.jsonl)

用途：

- 多跳能力 benchmark

结论：

- **保留**
- **用于多跳版本级专项评测**

#### `financebench-benchmark-150.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/financebench-benchmark-150.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/financebench-benchmark-150.jsonl)

用途：

- 企业文档高质量 benchmark

结论：

- **保留**
- **作为 groundedness 和高风险场景版本级验收集**

#### `boolq-benchmark-200.jsonl`

文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/boolq-benchmark-200.jsonl`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/curated/benchmark/boolq-benchmark-200.jsonl)

用途：

- 单文档信息类 benchmark

结论：

- **保留**
- **作为信息类专项 benchmark**

### E. `eval_data/reports/`

这些文件是历史产物，不是数据源。

典型文件：

- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/mixed-regression-expanded-150-report.json`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/mixed-regression-expanded-150-report.json)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/mixed-benchmark-650-report.json`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/mixed-benchmark-650-report.json)
- [`/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/token-reduction-summary.json`](/Users/gavinzhang/ws-ai-recharge-2026/rag-context-compressor/eval_data/reports/token-reduction-summary.json)

用途：

- 历史基线对照
- 观察过去 lexical / rerank / strict 配置下的趋势

不应再直接作为：

- 当前新主线最终通过标准

结论：

- **保留**
- **仅作为历史对照材料**

## Recommended Suite Mapping

### 1. Dev Smoke Suite

推荐组成：

- `eval_data/normalized/demo-smoke.jsonl`
- `eval_data/curated/smoke/hotpotqa-smoke.jsonl`

用途：

- 看链路有没有坏
- 看 contract 能不能出
- 看最基本多跳样本有没有明显退化

### 2. Daily Regression Suite

推荐组成：

- `eval_data/curated/regression/mixed-regression-expanded-150.jsonl`
- `eval_data/curated/regression/financebench-regression-expanded-50.jsonl`
- `eval_data/curated/regression/hotpotqa-regression-expanded-50.jsonl`

用途：

- 日常迭代默认回归
- 观察主指标是否破线
- 观察多跳和高风险企业场景是否退化

### 3. Pre-Release Suite

推荐组成：

- `eval_data/curated/benchmark/mixed-benchmark-450.jsonl`
- `eval_data/curated/benchmark/financebench-benchmark-150.jsonl`

用途：

- 预发布综合评估
- 看整体趋势与 groundedness 风险

### 4. Version Benchmark Suite

推荐组成：

- `eval_data/curated/benchmark/mixed-benchmark-650.jsonl`
- `eval_data/curated/benchmark/hotpotqa-benchmark-300.jsonl`
- `eval_data/curated/benchmark/financebench-benchmark-150.jsonl`
- `eval_data/curated/benchmark/boolq-benchmark-200.jsonl`

用途：

- 版本间正式对比
- 里程碑或阶段验收

## What Each Dataset Verifies In The New Mainline

| Dataset | New Mainline Focus | Primary Acceptance Use |
| --- | --- | --- |
| `demo-smoke` | contract, pipeline sanity, `answer-window.v2` | dev smoke |
| `hotpotqa-smoke` | multi-hop sanity | dev smoke |
| `mixed-regression-expanded-150` | overall core-window stability | daily regression |
| `financebench-regression*` | groundedness, constraints, enterprise docs | daily regression |
| `hotpotqa-regression*` | evidence chain, neighbor expansion | daily regression |
| `boolq-regression*` | information queries, over-pruning risk | daily regression |
| `mixed-benchmark-450` | pre-release overall comparison | pre-release |
| `mixed-benchmark-650` | version-level overall benchmark | release benchmark |
| `financebench-benchmark-150` | high-risk enterprise acceptance | release benchmark |
| `hotpotqa-benchmark-300` | multi-hop benchmark | release benchmark |
| `boolq-benchmark-200` | low-complexity information benchmark | release benchmark |

## New Acceptance Workflow

### Step 1. Smoke

先在最小套件上确认：

- 核心路径可跑通
- `answer-window.v2` 输出结构完整
- trace 可解释
- judge 超时和降级不崩

### Step 2. Daily Regression

然后在回归集上确认：

- `token reduction >= 25%`
- `filtered better or tie >= 80%`
- `filtered worse <= 10%`

并特别看：

- FinanceBench 是否丢限制条件
- HotpotQA 是否断证据链

### Step 3. Benchmark

最后在 benchmark 集上做版本比较：

- 当前版本 vs 上一版本
- 当前版本 vs 保守基线
- 当前版本在各专项数据上的表现是否一致

## Current Gaps

现有数据还不能完全覆盖新主线，主要缺三类专项集。

### 1. Intent-Labeled Golden Set

缺口：

- 现在大多数样本没有显式主意图标注

需要补：

- `INTENT_INFORMATION`
- `INTENT_PROCEDURE`
- `INTENT_POLICY`
- `INTENT_ENUMERATION`
- `INTENT_COMPARISON`

### 2. Window Quality Golden Set

缺口：

- 现在没有一套人工标注的“必须保留 / 可以删除 / 是否需要增强路径”数据

需要补：

- must-keep passages
- must-drop noise
- whether enhancement is needed

### 3. Judge Evaluation Set

缺口：

- 现在没有专门为在线 judge 设计的对照集

需要补：

- 原始 chunks
- core window
- final window
- downstream answer A/B result

## Current Decision

当前正式使用方案如下：

- 现有 `eval_data/` **全部保留**
- `normalized/` 作为统一输入源
- `curated/regression/` 作为新主线日常回归主力
- `curated/benchmark/` 作为版本级验收主力
- `reports/` 只作为历史对照，不作为新主线最终证明
- 后续优先补 `intent-labeled`、`window-quality`、`judge-eval` 三类专项数据
