# Query Adaptive Rerank Strategy Report

## 1. 报告目的

这份报告的目标不是重复测试结果，而是把测试后的结论进一步抽象成一套可落地的策略：

- 如何区分“召回敏感型” query 和“噪声敏感型” query
- 如何基于 query 特征和检索信号做自适应参数路由
- 如何把当前默认主线保留住，同时给少数场景做定向优化
- 如何让这套方案从“可用”升级到“可解释、可迭代、可产品化”

本报告基于以下真实评测结果整理：

- 100 条真实样本
- OpenRouter rerank
- DeepSeek 两阶段 judge
- 真实 rerank 与真实 LLM，不使用 mock

相关产物：

- [测试报告](./report.md)
- [汇总 JSON](./recommendations-summary.json)
- [明细 CSV](./recommendations.csv)
- [压缩证据](./compressed-evidence.jsonl)

## 2. 先说结论

当前方案的主线应该是：

- **默认值保持不变**
- 对少数**召回敏感型** query 做轻微放宽
- 对少数**噪声敏感型** query 做轻微收紧
- 如果要长期产品化，不要用全局死值，要做成 query profile 自适应

从 100 条真实样本的结果看，方案已经有明确收益：

- `92/100` 的样本 rerank 后更好
- `78/100` 已经达到 good enough
- 平均最终分 `8.18`
- 平均提升 `+3.18`

这说明当前链路的核心价值是成立的，后续优化重点不在“是否值得用”，而在“如何按 query 类型更聪明地用”。

## 3. 这套方案给用户带来的收益

从用户视角看，收益主要有四类。

### 3.1 更少漏关键证据

这是最核心的收益。

如果 query 是事实性、约束性、否定性或依赖局部关键证据的问题，那么最危险的问题不是噪声，而是漏掉关键句。

例如：

- 法律问题
- 医疗问题
- 数值问题
- 时间问题
- 是否类问题
- 唯一事实问题

这类问题一旦漏证据，后续生成答案就容易偏。

### 3.2 更少无关噪声

当 query 比较宽泛，或者检索候选很多时，用户更怕上下文里塞太多无关内容。

噪声减少带来的直接收益是：

- 阅读成本更低
- 后续答案更稳定
- prompt 更短
- token 成本更可控

### 3.3 更高的答案可信度

报告里 `faithfulness` 维度表现最好，说明压缩结果整体保持了对源文的忠实度。

这意味着：

- 不会因为压缩链路本身把原意改歪
- 用户更容易信任系统输出
- 也更适合做后续自动化回答链路

### 3.4 更好的产品化基础

真正能落产品的不是单次分数，而是“对不同 query 能做不同策略”的能力。

这份报告说明：

- 不是所有 query 都应该用同一个阈值
- 不是所有 query 都应该同样强调召回或降噪
- 需要把策略从“全局参数”升级为“按类型路由”

## 4. 核心判断框架

判断一个 query 是“召回敏感”还是“噪声敏感”，不要只看直觉，应该同时看两类信号：

1. Query 本身的语义形状
2. 检索和 judge 的反馈信号

这两层一起用，才能做到可解释且稳定。

### 4.1 Query 形状信号

这些特征可以直接从 query 文本里拿到。

#### 更像召回敏感型的 query

- 事实性强
- 答案往往唯一
- 依赖某一句或某个局部证据
- 有明显约束条件
- 对“漏掉关键证据”很敏感

典型词或结构：

- `who / what / when / where / which`
- `how many / how much / exactly`
- `is / are / does / do / did / has / have`
- `not / never / unless / except / only`
- `legal / medical / financial / policy / regulation`
- 包含时间、数字、地点、人名、机构名

#### 更像噪声敏感型的 query

- 问题较宽泛
- 解释性、概述性、比较性较强
- 允许有较多背景，但不希望塞太多无关内容
- 结果常常不依赖某一句唯一证据

典型词或结构：

- `why / how / overview / explain / compare / difference`
- `best / pros and cons / summary / overview`
- 长问句但没有明确唯一事实目标
- 多实体、多背景、多层上下文

### 4.2 检索信号

query 形状只是第一层。更可靠的是看检索时的分布和 judge 结果。

#### 更像召回敏感的信号

- top1 分数并不高
- top1 和 top2 分差很小
- 关键证据分散在多个 passage
- `coverage` 维度经常被判为 `needs_adjustment`
- `threshold_tuning` 频繁需要降低阈值
- `neighbor_window` 经常建议增加

#### 更像噪声敏感的信号

- 候选很多，但大部分都不重要
- 低分 passage 也被带进来不少
- 输出中有明显冗余、重复、碎片化内容
- `noise_reduction` 和 `compression_quality` 经常是问题
- `relevance_threshold` 经常建议提高

## 5. 三类 query profile

为了易落地，建议不要把 query 细分得太碎，而是先做三档。

### 5.1 `profile_recall`

适用场景：

- 法律、医疗、政策、金融、时效性事实
- 否定类 query
- 唯一事实 query
- 依赖局部关键证据的问题

目标：

- 尽量别漏关键证据
- 宁可稍微多一点上下文，也不要丢掉决定性信息

推荐参数方向：

- `relevance_threshold`: 默认值略降
- `neighbor_window`: 默认值略增
- `keep_neighbor_bias`: 更偏 aggressive
- `window_cap`: 通常不主动加大，先保持稳态

### 5.2 `profile_precision`

适用场景：

- 噪声很多的宽泛 query
- 需要高压缩比的问法
- 上下文冗余明显的任务

目标：

- 控制噪声
- 提高压缩质量
- 保留核心证据即可

推荐参数方向：

- `relevance_threshold`: 默认值略升
- `neighbor_window`: 默认值略降
- `window_cap`: 更保守
- `keep_neighbor_bias`: 偏 balanced 或 conservative

### 5.3 `profile_balanced`

适用场景：

- 大多数普通 query
- 无明显召回压力，也无明显噪声压力

目标：

- 保持默认值
- 让系统稳定工作

推荐参数方向：

- 基本不动

## 6. 具体判断规则

下面给一套更具体的规则，目标是“可以写进代码”。

### 6.1 规则一：先看 query 语义标签

给 query 打一个简单的语义标签：

- `fact_check`
- `definition`
- `comparison`
- `how_to`
- `policy_or_legal`
- `medical_or_financial`
- `broad_explainer`
- `yes_no`

然后按标签初步路由。

#### 偏召回敏感的标签

- `yes_no`
- `fact_check`
- `policy_or_legal`
- `medical_or_financial`
- 含明确实体、数字、日期的 query

#### 偏噪声敏感的标签

- `broad_explainer`
- `comparison`
- `how_to`
- 一般性概述问题

### 6.2 规则二：再看 query 的结构特征

建议给 query 统计一些轻量特征：

- 字数
- 是否包含否定词
- 是否包含数字
- 是否包含日期表达
- 是否包含专有名词
- 是否有多个问号或多子句
- 是否包含比较词

可以做一个简单打分：

#### Recall score 加分项

- 含否定词
- 含数字或日期
- 含唯一事实关键词
- 含法律、医疗、金融类词汇
- 句子短且目标明确

#### Noise score 加分项

- query 很长
- 子句多
- 比较/概述/解释型
- 目标不唯一
- 背景信息需求大

### 6.3 规则三：跑一次轻 probe，看检索信号

在真实策略前，建议先跑一个轻量 probe：

- 只看 top5 或 top8 候选
- 计算 top1 分、top2 分、分差、分布熵
- 观察是否有明显冗余或明显漏召回

可用的诊断信号：

- `top1_score`
- `top2_score`
- `top1_minus_top2`
- `top_k_score_entropy`
- `high_score_count`
- `low_score_count`

#### 判断经验

- `top1_minus_top2` 小，且 query 是事实性问题，通常更需要召回
- `high_score_count` 很多，且 query 本身宽泛，通常更需要控噪

### 6.4 规则四：看 judge 反馈

这一步最关键，因为它是你们自己的真实业务信号。

如果某类 query 频繁在 judge 里出现以下问题，就说明应当做成一个独立 profile：

- `coverage` 常出问题 -> 召回敏感
- `threshold_tuning` 常出问题 -> 召回敏感
- `neighbor_expansion` 常出问题 -> 召回敏感
- `noise_reduction` 常出问题 -> 噪声敏感
- `compression_quality` 常出问题 -> 噪声敏感或参数过宽

## 7. 自适应路由方案

建议做成“三层路由”。

### 7.1 第一层：静态规则路由

先用一组容易解释的规则做初筛。

#### 召回敏感规则

满足任一条即可优先进入召回敏感：

- query 含否定词
- query 含明显唯一事实词
- query 是法律/医疗/金融/政策类
- query 含时间、数字、日期
- query 很短且目标明确
- 历史上同类 query 经常 coverage 不足

#### 噪声敏感规则

满足任一条即可优先进入噪声敏感：

- query 是概述、比较、解释型
- query 很长，子句很多
- 历史上同类 query 经常 noise_reduction 不佳
- 候选检索总是很多，且相似度分布很平

#### 默认规则

其他情况走 `profile_balanced`

### 7.2 第二层：检索反馈修正

如果静态规则判断不够确定，就用检索信号修正。

例如：

- 召回敏感候选里，如果 `top1_minus_top2` 很小，进一步放宽阈值
- 噪声敏感候选里，如果 `high_score_count` 很多，进一步收紧阈值

### 7.3 第三层：基于历史数据的统计路由

当积累足够多的真实报告后，可以训练一个简单分类器。

输入特征：

- query 文本特征
- 检索分布特征
- 历史 judge 结果
- 历史参数推荐方向

输出：

- `profile_recall`
- `profile_balanced`
- `profile_precision`

这一层的好处是：

- 比纯规则更稳
- 能吸收历史评测知识
- 适合后续规模化

## 8. 参数调节建议

这里给一份比较实用的默认建议。

### 8.1 Recall profile

- `relevance_threshold`: `-0.05 ~ -0.15`
- `neighbor_window`: `+1 ~ +2`
- `keep_neighbor_bias`: 更 aggressive
- `window_cap`: 先不大改

### 8.2 Precision profile

- `relevance_threshold`: `+0.05 ~ +0.15`
- `neighbor_window`: `-1`
- `keep_neighbor_bias`: balanced 或 conservative
- `window_cap`: 保守一些

### 8.3 Balanced profile

- 默认值保持

### 8.4 不建议的做法

- 不建议全局大幅调小阈值
- 不建议全局大幅调大 neighbor_window
- 不建议每次都手工改参数后立刻全量上线

## 9. 如何验证自适应是否有效

不要只看 judge 总分，建议同时看这些指标：

- `coverage` 通过率
- `noise_reduction` 通过率
- `faithfulness` 通过率
- `decision keep/tune` 比例
- `rerank 后提升样本占比`
- `回退样本占比`
- `不同 profile 下的平均分`

最好再加两个产品指标：

- 用户最终答案满意度
- 人工纠错率 / 重试率

## 10. 推荐的落地顺序

### 第一步：先保留默认主线

原因很简单：

- 当前默认值已经能跑通
- 大多数样本已经 good enough
- 不要为了少数样本打乱整体稳定性

### 第二步：加 query profile

建议先上三个 profile：

- `recall`
- `balanced`
- `precision`

### 第三步：接历史报告反馈

把每次报告里的：

- `coverage`
- `noise_reduction`
- `threshold_tuning`
- `neighbor_expansion`

沉淀成路由规则和统计特征。

### 第四步：做自动化评估闭环

建议形成固定流程：

1. 跑小样本
2. 生成报告
3. 看 profile 分布
4. 看参数推荐方向
5. 更新规则
6. 再跑一轮

## 11. 一个可直接执行的策略模板

下面给一版最容易落地的模板。

### 11.1 默认配置

- `relevance_threshold = 0.6`
- `neighbor_window = 1`
- `window_cap = 8`
- `keep_neighbor_bias = balanced`

### 11.2 召回敏感配置

触发条件满足任一条：

- `yes/no` 且 query 很具体
- 含否定词
- 法律 / 医疗 / 金融 / 政策类
- 历史上 coverage 不足

执行策略：

- `relevance_threshold = 0.45 ~ 0.55`
- `neighbor_window = 2 ~ 3`
- `keep_neighbor_bias = aggressive`

### 11.3 噪声敏感配置

触发条件满足任一条：

- query 很宽泛
- 比较 / 概述 / 解释型
- 历史上 noise_reduction 差

执行策略：

- `relevance_threshold = 0.65 ~ 0.75`
- `neighbor_window = 0 ~ 1`
- `keep_neighbor_bias = balanced`

### 11.4 默认保守配置

其他情况：

- 保持默认参数

## 12. 风险和注意事项

### 12.1 不要把规则写得过重

如果规则太多，会导致：

- 难以维护
- 难以解释
- 很快失去稳定性

### 12.2 不要过早追求完全自动化

在数据不够多之前，规则优先于模型。

### 12.3 不要牺牲主线稳定性

主线保留默认值很重要。

大多数 query 都应该走默认主线，只有少数需要偏召回或偏控噪。

### 12.4 不要只看总分

总分很好看，但真正指导调参的是：

- coverage
- noise_reduction
- threshold_tuning
- neighbor_expansion

## 13. 最终建议

结合当前 100 条真实报告，我建议的最终策略是：

1. **默认值保持不变**
2. **把 query 分成 recall / balanced / precision 三档**
3. **先用规则路由，再逐步引入统计路由**
4. **召回敏感场景略放宽，噪声敏感场景略收紧**
5. **以 coverage 和 threshold_tuning 作为最优先优化指标**
6. **把历史 judge 反馈沉淀成配置路由，而不是每次手调**

这是一套适合当前阶段的、可解释、可执行、可继续演进的方案。

---

如果后续要进入产品化，我建议把这份报告对应成三层实现：

- `query classifier`
- `profile router`
- `eval feedback loop`

这样就能把“经验判断”变成“自动策略”。
