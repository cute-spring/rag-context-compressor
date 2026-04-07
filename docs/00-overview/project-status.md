# Project Status

## Current Goal Definition

本项目的目标不是替代上游召回系统，也不是单独承担最终回答生成。

本项目的目标是作为一个独立的 `RAG retrieval post-processing / evidence compression layer`，接收初始检索得到的 large `chunks`，完成以下工作：

- 对 chunk 做重排提分
- 在高分 chunk 内进行结构化 passage 切分
- 对 passage 做二次重排
- 做邻域扩展与 evidence block 构造
- 先完成核心路径的稳定提纯
- 在适当条件下用轻量小模型做 query-aware 的抽取式压缩
- 在增强路径中做证据组装
- 输出更高密度、更可信、更适合下游回答层消费的 evidence/context

当前执行顺序是：

1. 先把核心路径做成稳定默认路径
2. 再在需要时启用增强路径

更直接地说，本项目的定位是：

- 不是完整 RAG 框架
- 不是 first-stage retrieval 系统
- 而是一个独立的 `retrieval post-processing / evidence compression engine`

本项目**不负责**：

- embedding 生成
- vector store 管理
- first-stage retrieval / recall
- 独立承担最终答案生成
- 最终回答措辞本身
- 面向终端用户的 response synthesis

可以把目标链路表达为：

```text
Initial Retrieved Large Chunks
  -> Chunk Re-rank
  -> In-Chunk Structured Passage Split
  -> Passage Re-rank
  -> Neighbor Expansion
  -> Downstream Answer Layer

Optional Enhancement Path
  -> Optional Small-LLM Extractive Compression
  -> Evidence Assembly
  -> Compressed Evidence Output
  -> Downstream Answer Layer
```

## Current Progress

### 已完成

#### 1. Python-first 项目骨架

- 项目已作为独立仓库存在于当前工作区根目录：
  - `./`
- Python 包结构、CLI、测试骨架已建立
- 依赖分层策略已明确

#### 2. 评测与公开数据体系

- 统一 evaluation schema 已建立
- dataset loader / registry / metrics / report / runner 已实现
- 公开数据构建器已实现：
  - `HotpotQA`
  - `FinanceBench`
  - `BoolQ`
- 当前已生成：
  - `HotpotQA`: 300
  - `FinanceBench`: 150
  - `BoolQ`: 200
  - mixed regression: 150
  - mixed benchmark: 650
- 数据构建已记录：
  - upstream revision
  - sample strategy
  - content hash

#### 3. 检索后处理 core pipeline

- 已有 core 组件：
  - sentence chunking
  - lexical reranking
  - neighbor expansion
  - extractive compression
  - evidence assembly
- 已能形成从 normalized dataset 到 predictions/report 的可运行闭环
- 但这里的 `extractive compression` 目前仍是规则化 baseline；未来的小模型抽取式压缩应作为按条件触发的增强路径，而不是对所有请求默认必走

#### 4. 真实 rerank 服务接入

- 已接通独立 REST `rerank` 服务
- 已实现：
  - rerank adapter
  - lexical vs rerank 对比 CLI
  - 长文本截断保护
  - rerank service fail-open fallback
  - rerank strict mode
  - rerank health check preflight
- 真实对比结果已证明 evidence 指标提升
- 已形成正式 compressed evidence output contract

#### 5. 输出契约与报告

- compressed evidence output contract 已正式收口
- `trace` 与 `provenance` 已进入输出结构
- 旧的人类阅读报告页与旧评测产物已清理，避免误导当前主线判断
- 当前正式结论应以现行评测策略、现行数据集和重新运行得到的结果为准

#### 6. 验证状态

- 当前自动测试至少包含主线相关的定向通过验证
- 关键模块 `py_compile` 通过
- 历史 rerank 对比和旧口径报告已清理
- 后续需要按当前主线重新生成正式 benchmark 结果

### 未完成

#### 1. 参考接入层仍可补充

当前已有可运行的 retrieval post-processing pipeline，也已经补上了最小 reference 接入层，但更贴近真实系统的 upstream integration 仍可继续增强：

- embedding reference adapter
- vector store reference adapter
- upstream retrieval adapter

这部分的定位是参考接入件、测试配套件和 integration demo，而不是本项目核心价值本体。最小实现已经可用于本地验证，但真实生产系统的对接仍然可以继续补充。

#### 2. 主生产压缩链路尚未完成

当前能工作的还是 core path baseline，但这不是最终目标方案。

还缺：

- 面向生产、按条件触发的小模型抽取式压缩
- 小模型压缩与 core path baseline 的稳定路由和 fallback
- 更稳定的多跳 evidence stitching
- 更严格的 evidence quality optimization

#### 3. 业务数据覆盖还不足

公开集已经足够做技术验证，但还缺：

- 中文企业知识库样本
- 更贴近目标业务的内部 query / evidence 数据

这部分不补，项目会停留在“公开 benchmark 上成立”，但还不能完全说明业务适配性。

#### 4. 生产化与门禁仍可增强

还缺：

- CI
- 服务级错误处理策略
- 更系统化的 benchmark release / artifact 管理
- 更完整的可观测性和发布流程

## Completion Estimate

按当前重新确认后的目标边界：

- **目标包含**：chunk 重排、chunk 内结构化切分、passage 重排、邻域扩展、按条件触发的小模型抽取式压缩、证据输出
- **目标不包含**：上游 first-stage retrieval 本身、独立承担最终答案生成

在这个前提下，当前项目完成度明显高于之前的估计。

### 我的评估

- 文档与目标定义：`85%`
- 评测与公开数据体系：`90%`
- core 提纯链路：`85%`
- 真实 rerank 集成：`90%`
- retrieval 后处理 reference implementation：`80%`
- 项目边界清晰度：`80%`
- 生产化与业务就绪度：`45%`

### 综合完成度

**当前整体完成度约为 `70%`。**

这是一个“主干 baseline 已完成，但最终方案中的按条件触发的小模型抽取式压缩尚未落地”的阶段。

## Recommended Next Steps

1. 把最终主链路统一收口为 `Chunk Re-rank -> 结构化切分 -> Passage Re-rank -> 邻域扩展 -> 条件触发的小模型抽取式压缩 -> Evidence Assembly`
2. 将当前 heuristic compressor 明确定位为 Phase 1 主路径 / baseline / fallback
3. 实现轻量小模型抽取式压缩，并与路由条件打通
4. 增加中文企业场景和生产样本评测
5. 增加围绕真实效果的门禁、CI 与可观测性

## One-line Summary

本项目已经完成了一个 **可运行、可评测、已接真实 rerank 服务的证据提纯 core pipeline**，但最终目标中的 **按条件触发的小模型抽取式压缩增强路径** 尚未完成；按当前重新确认后的目标计算，整体完成度约为 **70%**。
