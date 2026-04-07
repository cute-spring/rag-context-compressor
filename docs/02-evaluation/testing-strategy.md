# Testing Strategy

## Goal

为 Python 版 `rag-context-compressor` 提供一套和当前主线目标一致的测试方案。

当前测试主线聚焦：

- 核心路径是否稳定产出高质量 `window`
- 在线 `LLM judge` 是否按规则参与放行
- two-pass judge 是否能在完整测试后自动生成可读报表
- 动态预算、意图分类与窗口构建是否符合预期
- 下游回答效果是否不退化

## Current Baseline

当前测试口径以以下链路为中心：

```text
Query
-> Chunk Re-rank
-> In-Chunk Passage Split
-> Passage Re-rank
-> Neighbor Expansion
-> Core Window
-> Online LLM Judge
-> Final Window
-> Downstream Answer Layer
```

增强路径是后续能力，不作为当前核心路径完成的前提。

## Testing Principles

- 先测 deterministic logic，再测真实服务集成
- 单元测试不依赖网络
- 集成测试允许依赖真实 rerank / judge / retrieval 相关服务
- 在线 `LLM judge` 必须进入测试与验收口径
- 测试结果必须可解释，能回看 `trace`
- 核心路径完成不以规则压缩是否存在为前提

## What We Verify

判断结果是否符合预期，重点看四件事：

- 结构对：`window`、`provenance`、`trace`、contract 字段齐全且可追溯
- 行为对：意图分类、动态预算、neighbor expansion、judge 放行/降级逻辑正确
- 结果对：限制条件和例外说明不丢，噪声明显减少，token 有下降
- 效果对：过滤后的窗口在 A/B 回答评估与 judge 评估中不劣于原始上下文

## Daily Dev Checklist

- 单元测试已覆盖并通过，至少包括 `routing.py`、`chunking.py`、`neighbor_expansion.py` 和核心 pipeline
- 核心路径可独立跑通，不依赖规则压缩
- `trace` 能解释意图、预算、路由、judge 和降级行为
- `provenance` 可回指原始证据
- 在线 judge 的 `timeout=3.0s` 与 `fail_soft` 策略已验证
- 修改接口或输出字段后，contract 文档与测试同步更新
- 完整测试结束后，自动生成的报表可直接用于回顾和留档

## Release Acceptance Checklist

- `pytest` 全量通过，且没有新增不稳定测试
- `build` 成功
- `compressed-evidence.v1` 或 `answer-window.v2` 的 contract 稳定可用
- rerank `strict` / `fail-open` 行为已验证
- judge 在线必跑逻辑已验证
- judge 超时和 `fail_soft` 降级已验证
- golden dataset、A/B 回答评估和 judge 指标没有明显回退
- 人工抽查样本中，限制条件、例外说明和来源信息都被保住
- 完整测试 run 结束后，`report.md` 和汇总文件已生成并可直接查看

## Command Runbook

### 1. 日常开发自检

```bash
./.venv/bin/pytest -q
```

```bash
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence.jsonl \
  --route-policy fast
```

### 2. 发布前验收

```bash
./.venv/bin/python -m build
```

```bash
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence.jsonl \
  --route-policy quality \
  --rerank-base-url http://127.0.0.1:8009 \
  --require-rerank-healthy
```

```bash
./.venv/bin/python -m rag_context_compressor.cli.evaluate \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --predictions /tmp/predictions.jsonl \
  --output /tmp/evaluation-report.json \
  --run-name smoke-cli \
  --dataset-name demo
```

### 3. 对比评测

```bash
./.venv/bin/python -m rag_context_compressor.cli.evaluate_rerank \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output-dir /tmp/rerank-eval \
  --rerank-base-url http://127.0.0.1:8009 \
  --dataset-name demo \
  --run-prefix smoke-rerank
```

### 4. 完整测试后的自动报表

完整测试跑完后，标准收尾动作是直接生成报表。推荐使用项目脚本，一条命令完成 two-pass judge、建议导出和 Markdown 报告生成：

```bash
./scripts/test-and-report
```

这条命令会自动产出：

- `report.md`
- `recommendations-summary.json`
- `recommendations.csv`
- `recommendations.jsonl`

如果要保留一份正式回归记录，建议直接使用 `./scripts/two_pass_report.py eval_data/reports/2026-04-06-smoke` 这类带日期或 run name 的路径。

在 CI 中，这一动作由 `.github/workflows/ci.yml` 统一编排，先跑测试，再在测试成功后自动生成并上传报表产物。

## Current Test Environment Decision

当前阶段先不依赖云端 API。

本地测试技术栈：

- `LLM judge`：OpenRouter + DeepSeek two-pass
- 本地 `Reranker`：独立 REST rerank 服务
- 本地 `Embedding`：via Ollama
- 本地 `Vector Store`：`LanceDB`

## Test Layers

### 1. Unit Tests

目标：验证纯本地逻辑。

覆盖范围：

- `chunking.py`
- `reranking.py`
- `neighbor_expansion.py`
- `routing.py`
- 动态窗口预算与意图逻辑
- pipeline 在 mock adapter 下的控制流

### 2. Contract Tests

目标：验证 core、adapter 和输出契约的一致性。

覆盖范围：

- `interfaces.py`
- `compressed-evidence.v1`
- `answer-window.v2`
- metadata 透传

### 3. Integration Tests

目标：验证真实服务下整条核心链路可跑通。

首批建议覆盖：

- query -> core window
- core window -> online judge -> final window
- rerank API 超时 / 降级
- judge API 超时 / `fail_soft`
- metadata 缺失与空结果场景

### 4. Golden Dataset Tests

目标：验证窗口是否保住关键证据。

建议样本至少覆盖：

- `INTENT_INFORMATION`
- `INTENT_PROCEDURE`
- `INTENT_POLICY`
- `INTENT_ENUMERATION`
- `INTENT_COMPARISON`
- 中文与中英文混合问题

### 5. A/B And Judge Evaluation

目标：验证核心路径过滤后的窗口是否比原始 chunks 更适合作为下游回答输入。

必须评估：

- token reduction
- answer correctness
- completeness
- constraint preservation
- `filtered better or tie >= 80%`
- `filtered worse <= 10%`

### 6. Manual Acceptance

目标：做人类可读的最终验收。

建议人工检查：

- 来源是否清楚
- 是否丢了限制条件和例外说明
- judge 降级时输出是否仍可接受
- 重复运行是否稳定

## Current Acceptance Thresholds

当前第一版门槛：

- `token reduction >= 25%`
- `filtered better or tie >= 80%`
- `filtered worse <= 10%`

这些值先按默认值生效，后续再基于真实样本修正。
