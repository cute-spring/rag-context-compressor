# Evaluation And Open Dataset Plan

## Goal

把“我们怎么验证这个项目是否足够好”这件事完整定义清楚，包括：

- 如何判断某个开源数据集是否适合我们
- 现阶段可直接使用的公开测试数据有哪些
- 测试如何分层设计
- 数据如何准备
- 什么结果可以算达到预期

本方案默认当前技术栈为：

- 本地 `Ollama` REST LLM
- 独立 REST rerank 服务
- 本地 `Ollama` REST embedding
- 本地 `LanceDB`

云端 API 评测放到后续阶段。

## 1. What Exactly We Need To Validate

`rag-context-compressor` 不是一个单纯的 QA 模型，也不是单纯的检索器。

我们要验证的是下面四件事是否同时成立：

1. 能否从大 Chunk 中找到更准确的局部证据
2. 能否在不明显损失关键信息的情况下压缩上下文
3. 能否让最终答案更 grounded、更稳定
4. 能否在 token、延迟、可解释性上优于 baseline

因此，评测不能只看“答案对不对”，必须同时看：

- retrieval quality
- evidence quality
- compression quality
- answer quality
- cost / latency

## 2. How We Verify Whether An Open Dataset Is Suitable

当我们评估一个开源数据集是否可用于本项目时，按以下标准筛选。

### A. License Is Clear

必须先确认：

- 是否公开可下载
- 是否允许研究 / 开发使用
- 是否能在仓库中引用下载方式或脚本

如果 license 不清楚，就只记录来源，不进入默认测试集。

### B. It Matches At Least One Core Capability

我们优先选择至少覆盖下面一项的数据：

- passage retrieval
- evidence attribution
- multi-hop reasoning
- long-context understanding
- document-grounded QA

### C. It Has Actionable Ground Truth

最理想的数据应至少具备其中之一：

- relevance labels / qrels
- supporting facts
- evidence spans
- gold answer

如果只有答案、没有证据标注，就不适合评估“证据压缩”本身，只能做辅助测试。

### D. It Is Operationally Usable

需要考虑：

- 数据能否用 Python 稳定下载
- 文本是否容易转成我们统一的 `Document / Passage / Query / Evidence` 格式
- 数据规模是否适合本地 MacBook 跑首轮实验

### E. It Covers Our Real Risks

我们项目真正担心的失败模式包括：

- 命中主段落但漏掉例外条件
- 命中结论但漏掉限制范围
- 检到了相关 Chunk，但证据不够密
- 压缩后 token 降了，但答案更不稳

因此优先选择带 supporting evidence 或多跳推理标注的数据集。

## 3. Open Datasets We Can Use Now

下面是当前最适合我们、并且公开可获取的数据。

### Tier 1: First-Class Datasets For This Project

这些数据最适合直接验证我们的核心目标。

#### HotpotQA

用途：

- 多跳问答
- supporting facts 评测
- 检验是否真的找到了正确证据链

为什么适合：

- 有问题、答案、支持句标注
- 非常适合验证 `passage rerank -> evidence assembly -> answer`
- 能测试“命中段落但漏邻域”的问题

推荐用途：

- evidence recall / precision
- answer exact match / F1
- multi-hop evidence assembly 验证

来源：

- [HotpotQA 官网](https://hotpotqa.github.io/)
- [Hugging Face 数据集](https://huggingface.co/datasets/hotpotqa/hotpot_qa)

#### FinanceBench

用途：

- 文档问答
- 企业风格 grounded QA
- answer + evidence 验证

为什么适合：

- 有人工标注答案与 evidence strings
- 问题直接贴近企业文档问答场景
- 很适合验证“证据密度”和“引用正确性”

局限：

- 开源部分只有 150 条样本
- 更偏金融文档，不代表所有企业知识库

推荐用途：

- 小规模高质量验收集
- regression set
- final acceptance benchmark

来源：

- [FinanceBench GitHub](https://github.com/patronus-ai/financebench)
- [Patronus 文档说明](https://docs.patronus.ai/docs/research_and_differentiators/financebench)
- [Hugging Face 数据集](https://huggingface.co/datasets/PatronusAI/financebench)

#### SciFact

用途：

- claim-evidence 验证
- 支持 / 反驳 / 无信息判断

为什么适合：

- 有 evidence rationale
- 很适合验证证据是否真的支撑结论
- 能帮助评估 hallucination 和 unsupported claim

推荐用途：

- evidence attribution
- groundedness
- contradiction sensitivity

来源：

- [SciFact 数据集卡](https://huggingface.co/datasets/bigbio/scifact)

#### QASPER

用途：

- 长文档 QA
- full-paper evidence 定位

为什么适合：

- 问题来自论文标题与摘要，答案在论文全文
- 包含 supporting evidence
- 很适合测试长文档内的局部证据提纯

推荐用途：

- 单文档长上下文 QA
- extractive compression 评测

来源：

- [QASPER 数据集卡](https://huggingface.co/datasets/ddlKillMe/qasper)

### Tier 2: Strong Retrieval / Long-Context Support Datasets

这些更适合做 retrieval 和长上下文能力对照。

#### BEIR

用途：

- 标准 IR 检索评测
- 多领域 zero-shot retrieval

为什么适合：

- 是成熟的 retrieval benchmark
- 里面包含 `HotpotQA`、`NQ`、`FiQA`、`SciFact` 等多种任务
- 能快速验证 embedding / rerank / topK 检索质量

局限：

- 对“压缩质量”不是直接标注
- 更适合作为 retrieval baseline，而非完整 RAG benchmark

推荐用途：

- recall@k、nDCG@k、MRR
- reranker ablation

来源：

- [BEIR 数据集主页](https://huggingface.co/datasets/BeIR/beir)
- [BEIR 数据说明](https://github.com/beir-cellar/beir/wiki/Datasets-available)

#### LoTTE

用途：

- 长尾主题检索
- out-of-domain retrieval

为什么适合：

- 更接近真实世界长尾问题
- 可以验证 reranker 和 embedding 是否在非热门主题下仍稳定

局限：

- 更偏 retrieval
- 对证据压缩本身的监督较弱

推荐用途：

- 长尾 query 检索压力测试
- embedding / rerank 泛化能力验证

来源：

- [LoTTE 数据集卡](https://huggingface.co/datasets/mteb/LoTTE)
- [ColBERT / LoTTE 说明](https://github.com/stanford-futuredata/ColBERT/blob/main/LoTTE.md)

#### LongBench

用途：

- 长上下文能力对照
- 多任务长文输入测试

为什么适合：

- 包含 HotpotQA、QASPER、GovReport 等多种长文本任务
- 可以帮助我们看“压缩后是否比直接塞长上下文更合理”

局限：

- 它更像 long-context benchmark，不是专门为 evidence compression 设计
- 自动评分任务较多，解释性弱于带证据标注的数据

推荐用途：

- baseline 对比
- 长输入长度分桶评测

来源：

- [LongBench 数据集](https://huggingface.co/datasets/THUDM/LongBench)
- [LongBench GitHub](https://github.com/THUDM/LongBench)

### Tier 3: Optional Expansion Datasets

这些不是当前第一优先，但后续值得考虑。

#### Natural Questions

用途：

- 更真实的 open-domain QA 检索

来源：

- [TensorFlow Datasets: Natural Questions](https://www.tensorflow.org/datasets/catalog/natural_questions)
- [ir_datasets: Natural Questions](https://ir-datasets.com/natural-questions.html)

#### GovReport

用途：

- 长文档摘要与关键信息提取压力测试

来源：

- [GovReport 数据集卡](https://huggingface.co/datasets/launch/gov_report)

## 4. Our Recommended Dataset Mix

如果目标是“尽快验证方向是否对”，我建议先不要铺太多，而是分三层准备。

### Layer A: Core Regression Set

规模：

- 30 到 80 条

来源建议：

- FinanceBench 开源集
- HotpotQA 小样本
- SciFact 小样本

作用：

- 每次改压缩逻辑后快速回归
- 做人工 review
- 做可解释性检查

### Layer B: Structured Evaluation Set

规模：

- 200 到 500 条

来源建议：

- HotpotQA
- QASPER
- SciFact

作用：

- 正式比较 baseline / rerank path / compression path
- 产出可汇报指标

### Layer C: Retrieval Stress Set

规模：

- 1k+ queries

来源建议：

- BEIR 子集
- LoTTE 子集

作用：

- 单独压测 embedding / rerank / topK
- 看泛化能力与长尾表现

## 5. Complete Test Plan

### Stage 0: Data Qualification

目标：

- 确认哪些公开数据真正可用

执行步骤：

1. 检查 license 与下载方式
2. 检查字段：query、doc、answer、evidence、qrels 是否齐全
3. 写一个最小 loader，把数据统一转换为内部 schema
4. 先抽样 20 条人工浏览，确认字段含义没有理解错

通过标准：

- 能稳定下载
- 能统一映射到内部结构
- 没有明显 license 风险

### Stage 1: Unit And Contract Tests

目标：

- 保证算法逻辑正确

数据来源：

- 自造小样本

必须覆盖：

- chunk split
- passage rerank
- neighbor expansion
- extractive compression
- evidence assembly
- adapter contract

通过标准：

- 所有 deterministic 测试稳定通过
- 输出结构不随实现细节随机波动

### Stage 2: Retrieval Evaluation

目标：

- 单独确认 retrieval / rerank 没有拖后腿

数据来源：

- BEIR 子集
- LoTTE 子集
- HotpotQA retrieval view

指标：

- Recall@5 / @10 / @20
- MRR@10
- nDCG@10

通过标准建议：

- rerank path 相比 embedding-only baseline，在主要子集上应有稳定提升
- 至少不能出现 recall 明显下降而 token 也没有明显收益

### Stage 3: Evidence Evaluation

目标：

- 验证压缩后保留下来的证据是否正确、是否完整

数据来源：

- HotpotQA
- SciFact
- QASPER
- FinanceBench

指标：

- evidence recall
- evidence precision
- supporting-fact hit rate
- citation correctness

通过标准建议：

- evidence recall 不能因压缩显著下滑
- evidence precision 应高于直接 top-chunk baseline
- 对带 supporting facts 的样本，压缩后命中率应高于未压缩链路

### Stage 4: Evidence Evaluation

目标：

- 验证证据级输出是否比 baseline 更好

数据来源：

- HotpotQA
- FinanceBench
- QASPER

指标：

- evidence precision / recall / F1
- token reduction ratio
- unsupported-claim count

通过标准建议：

- evidence quality 至少不低于 baseline
- groundedness 有可见提升
- unsupported claims 明显减少

### Stage 5: Cost And Latency Evaluation

目标：

- 验证压缩不是“质量没涨，复杂度先涨”

指标：

- input token
- output token
- compression ratio
- end-to-end latency
- rerank latency
- compression latency

通过标准建议：

- 输入 token 相比 baseline 有显著下降
- 即使答案质量相当，若 token 明显下降，也可视为阶段性收益
- 若 token 降幅很小，但 latency 大幅恶化，则方案不算通过

### Stage 6: Human Acceptance Review

目标：

- 防止自动指标误导

每轮抽样检查：

- 20 到 50 条样本

人工重点看：

- 是否漏掉限制条件
- 是否漏掉例外说明
- 是否错引来源
- 是否过度压缩导致答案不完整
- 是否把“相关背景”误当“直接证据”

通过标准建议：

- 关键问题类型上，人工主观体验要优于 baseline
- 不允许出现“答案更短了，但更危险了”的情况

## 6. How To Know It Is Good Enough

我们不应该只定义“最好”，还要定义“够好可以进入下一阶段”。

建议设置三档门槛。

### Gate A: Technical Readiness

满足以下条件，说明技术链路成立：

- loader 稳定
- unit / contract tests 通过
- retrieval metrics 可稳定复现
- trace / token stats 可导出

### Gate B: Product Readiness For Internal Demo

满足以下条件，说明可以内部展示：

- 相比 baseline，token 有明显下降
- answer 质量不下降
- supporting-fact 命中更稳定
- 人工抽查没有明显更危险的错误模式

### Gate C: Production Candidate

满足以下条件，说明值得进入更真实的数据验证：

- 在 FinanceBench / HotpotQA / QASPER 小中规模集上都有一致收益
- 在长尾 retrieval 集合上没有明显崩溃
- 回归集稳定，不因小改动频繁退化
- 错误模式清楚且可解释

## 7. How We Prepare The Data

建议把数据准备拆成四类目录。

```text
eval_data/
  raw/
  normalized/
  curated/
  reports/
```

### `raw/`

保存原始下载数据或下载脚本，不直接供评测逻辑使用。

### `normalized/`

把不同来源数据统一转换成内部 schema，例如：

- `query_id`
- `query`
- `documents`
- `gold_answer`
- `gold_evidence`
- `qrels`
- `metadata`

### `curated/`

在标准化数据之上再生成：

- regression set
- smoke set
- long-context set
- manual-review set

### `reports/`

保存每次跑出来的：

- metrics
- trace summary
- sample errors
- qualitative notes

## 8. Recommended Internal Unified Schema

建议为所有评测数据统一成类似结构：

```json
{
  "id": "sample-001",
  "dataset": "hotpotqa",
  "query": "question text",
  "documents": [
    {
      "doc_id": "doc-1",
      "title": "title",
      "text": "full text",
      "passages": []
    }
  ],
  "gold_answer": "answer",
  "gold_answers": ["answer", "alias"],
  "gold_evidence": [
    {
      "doc_id": "doc-1",
      "passage_id": "p3",
      "text": "supporting text"
    }
  ],
  "qrels": [
    {
      "doc_id": "doc-1",
      "score": 1
    }
  ],
  "metadata": {
    "task_type": "multi_hop_qa"
  }
}
```

## 9. Concrete First Batch Recommendation

为了兼顾可行性和质量，我建议第一批就准备这些：

### First Batch A: Smoke + Regression

- FinanceBench: 30
- HotpotQA: 30
- SciFact: 20

总计：

- 80 条

### First Batch B: Structured Eval

- HotpotQA: 150
- QASPER: 100
- SciFact: 100

总计：

- 350 条

### First Batch C: Retrieval Stress

- BEIR 子集：300 到 500 queries
- LoTTE 子集：300 到 500 queries

## 10. What We Should Build Next For Evaluation

下一步最值得实现的不是更多模型，而是这些基础设施：

1. dataset loader 接口
2. unified normalized schema
3. regression set builder
4. retrieval metrics runner
5. evidence metrics runner
6. answer + trace report generator

没有这六样东西，即使模型跑起来了，我们也很难知道是不是“真的变好了”。

## 11. Current Implementation Progress

当前仓库已经具备：

- normalized schema
- JSONL loader
- dataset registry
- report writer
- retrieval / evidence / answer 基础 metrics
- `HotpotQA` 原始格式 loader 第一版
- `HotpotQA` -> normalized JSONL 转换函数
- `HotpotQA` curated smoke set 第一版
- `FinanceBench` loader 第一版
- regression subset builder
- mixed regression set 第一版
- evaluation report runner 第一版
- evaluation CLI 第一版

接下来优先顺序建议为：

1. 补 `FinanceBench` curated smoke / review set
2. 用真实 pipeline 输出 predictions.jsonl，并跑第一份 report
3. 接更多公开数据集或真实内部脱敏样本
