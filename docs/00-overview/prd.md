# PRD

## 项目目标

本项目的目标不是替代上游召回系统，也不是独立承担最终答案生成。

本项目的目标是把初始检索得到的“大 Chunk RAG”上下文，先经过重排、切分、扩展，形成稳定的核心证据提纯路径；再在适当条件下进入抽取式压缩和证据组装的增强路径，最终把结果提纯成“证据级上下文”，作为一个独立的检索后处理层输出给下游回答层。当前规则压缩不作为正式核心路径的一部分。项目的正式实现语言为 Python。

换句话说，本项目的清晰定位是：

- 它不是完整 RAG 框架
- 它不是 first-stage retrieval 系统
- 它是一个独立的 `retrieval post-processing / evidence compression engine`

更具体地说，本项目负责：

- 接收上游召回的初始 large chunks
- 对 chunk 做重排提分
- 在高分 chunk 内做结构化 passage 切分
- 对 passage 做二次重排
- 做邻域扩展，构造 evidence blocks
- 先完成核心路径的稳定提纯
- 在适当条件下做 query-aware 的抽取式压缩
- 在增强路径中做 evidence assembly
- 输出更高密度、更可信、更适合下游模型消费的 compressed evidence/context
- 输出中应支持携带 `id`、`title`、`passage` 文本与可扩展 `metadata`

本项目不负责：

- embedding 生成
- vector store 管理
- first-stage retrieval / recall
- 最终答案生成
- 最终回答措辞
- 面向终端用户的 response synthesis

## 目标用户

- RAG 后端工程师
- 检索和重排算法工程师
- 平台架构师
- 做企业知识库问答的研究人员

## 范围

### 核心范围

- Python reference implementation
- Retrieval post-processing / context compression layer
- Chunk Re-rank
- 高分 Chunk 内结构化 Passage 切分
- Passage Re-rank
- Neighbor Expansion
- Query-aware 抽取式压缩能力（增强路径）
- Evidence assembly（增强路径）
- Fast / Quality 路由
- Compressed evidence output contract
- Trace / Evaluation

### 配套但非核心交付

- 用于集成验证的参考 `EmbeddingProvider`
- 用于集成验证的参考 `VectorStore`
- 用于对接上游召回结果的 `retrieval adapter`

这些能力如果存在，定位也只是：

- 参考接入层
- 测试配套件
- integration demo

而不是项目的核心价值本体。

### 非核心范围

- embedding 生成本身
- vector store 管理本身
- first-stage retrieval / recall
- 最终答案生成
- Answer synthesis / response wording
- UI
- 权限系统
- 文档导入系统
- 企业账号系统

## 成功标准

- 相比直接把初始 chunks 传给下游模型，token 显著下降
- 证据密度更高、噪声更低
- evidence precision / recall / F1 有稳定提升
- 对制度、流程、权限类问题，下游回答层消费这些 evidence 时更稳定
- 高分 chunk 内的结构化切分、passage 重排和邻域扩展能稳定保留关键约束与例外说明
- 在适当条件下触发的小模型抽取式压缩，相比核心路径能更稳定地保留关键证据并减少噪声
- 上游检索系统可以替换，而不改变本项目核心证据提纯逻辑
- Python 工程可直接集成进现有 RAG 后端、retrieval pipeline 或离线评测流程
- compressed evidence output contract 明确、稳定、可追溯
- 验收和验证路径与 [`Testing Strategy`](../02-evaluation/testing-strategy.md) 保持一致，重点看结构、行为和结果是否符合预期

## MVP

1. 一个 Python 版 `Chunk Reranker`
2. 一个 Python 版高分 chunk 结构化 `Chunker`
3. 一个 Python 版 `Passage Reranker`
4. 一个 Python 版 `Neighbor Expansion`
5. 一个 Python 版可路由触发的小模型抽取式 `Compressor`
6. 一个 Python 版 `EvidenceAssembler`
7. 一个明确的 evidence/context 输出 contract
8. 一个可运行的 Python demo / CLI
9. 一套可复用的 evaluation / benchmark workflow

注意：MVP 不要求把 embedding、vector store、first-stage retrieval 做成完整产品能力，但要求主链路方向与最终方案一致，并保留“小模型抽取式压缩按条件触发”的演进路径。
MVP 阶段优先完成核心路径，再在后续迭代中补齐增强路径。

## 输出契约

当前正式的 compressed evidence output contract 见：

- [`Compressed Evidence Contract`](../01-architecture/compressed-evidence-contract.md)

该 contract 是本项目的主要下游集成面。
