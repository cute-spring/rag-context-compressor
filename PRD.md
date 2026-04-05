# PRD

## 项目目标

把“大 Chunk RAG”中的上下文，压缩成“证据级上下文”，并通过可插拔 adapter 适配主流 LLM、rerank 和 embedding 接口。项目的正式实现语言为 Python。

## 目标用户

- RAG 后端工程师
- 检索和重排算法工程师
- 平台架构师
- 做企业知识库问答的研究人员

## 范围

### 核心范围

- Python reference implementation
- Chunk / Passage 切分
- Chunk / Passage Re-rank
- Query-aware 抽取式压缩
- Evidence assembly
- Fast / Quality 路由
- Trace / Evaluation

### 非核心范围

- UI
- 权限系统
- 文档导入系统
- 企业账号系统

## 成功标准

- 相比直接把 Chunk 喂给大模型，token 显著下降
- 回答 groundedness 更高
- 对制度、流程、权限类问题更稳定
- 能替换不同供应商实现而不改 core
- Python 工程可直接集成进现有 RAG 后端或离线评测流程

## MVP

1. 一个 Python 版 `Chunker`
2. 一个 Python 版 `Reranker`
3. 一个 Python 版 `Compressor`
4. 一个 Python 版 `EvidenceAssembler`
5. 一个 Python 版 `LLMClient`
6. 一个可运行的 Python demo / CLI
