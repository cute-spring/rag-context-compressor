# Evaluation Quickstart

这一页只回答一件事：当前主线下，如何快速验证核心路径和在线 judge 是否正常工作。

## 先决条件

- 已激活项目虚拟环境
- 已安装测试和构建依赖
- `eval_data/normalized/demo-smoke.jsonl` 已存在
- rerank 服务已启动：`http://127.0.0.1:8009`
- 在线 judge 所依赖的 OpenRouter / DeepSeek 凭据已设置

## 1. 日常开发自检

先跑单元测试：

```bash
./.venv/bin/pytest -q
```

再跑核心路径窗口生成：

```bash
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence.jsonl \
  --route-policy fast
```

再跑基础评测 helper：

```bash
./.venv/bin/python -m rag_context_compressor.cli.predict_mock \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/predictions.jsonl \
  --route-policy quality
```

## 2. 发布前验收

先确认构建成功：

```bash
./.venv/bin/python -m build
```

再确认 strict rerank、健康检查和在线 judge 链路正常：

```bash
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence.jsonl \
  --route-policy quality \
  --rerank-base-url http://127.0.0.1:8009 \
  --require-rerank-healthy
```

然后生成评测报告：

```bash
./.venv/bin/python -m rag_context_compressor.cli.evaluate \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --predictions /tmp/predictions.jsonl \
  --output /tmp/evaluation-report.json \
  --run-name smoke-cli \
  --dataset-name demo
```

## 3. 对比评测

如果要比较 lexical baseline、rerank 路径和当前核心路径，跑：

```bash
./.venv/bin/python -m rag_context_compressor.cli.evaluate_rerank \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output-dir /tmp/rerank-eval \
  --rerank-base-url http://127.0.0.1:8009 \
  --dataset-name demo \
  --run-prefix smoke-rerank
```

## 4. 链路级 LLM Judge

如果要在每个样本跑完后，把整条链路输入给 OpenRouter judge 评估并打分，建议加上 judge 参数：

```bash
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence-llm.jsonl \
  --route-policy quality \
  --rerank-base-url http://127.0.0.1:8009 \
  --require-rerank-healthy \
  --llm-judge-provider openrouter \
  --llm-judge-model qwen/qwen3.6-plus:free \
  --llm-judge-output /tmp/compressed-evidence-llm-judge.jsonl
```

如果要对比 lexical baseline 和 rerank 后窗口，也可以加到对比评测里：

```bash
./.venv/bin/python -m rag_context_compressor.cli.evaluate_rerank \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output-dir /tmp/rerank-eval-llm \
  --rerank-base-url http://127.0.0.1:8009 \
  --dataset-name demo \
  --run-prefix smoke-rerank-llm \
  --llm-judge-provider openrouter \
  --llm-judge-model qwen/qwen3.6-plus:free \
  --llm-judge-output /tmp/rerank-eval-llm/smoke-rerank-llm-judge.jsonl
```

如果要启用 two-pass judge，第一轮用 OpenRouter，第二轮用 DeepSeek 复核：

```bash
OPENROUTER_API_KEY="$OPENROUTER_API_KEY" \
DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" \
./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence-two-pass.jsonl \
  --route-policy quality \
  --rerank-base-url http://127.0.0.1:8009 \
  --require-rerank-healthy \
  --llm-judge-mode two-pass \
  --llm-judge-provider openrouter \
  --llm-judge-model qwen/qwen3.6-plus:free \
  --llm-judge-critic-provider deepseek \
  --llm-judge-critic-model deepseek-chat \
  --llm-judge-output /tmp/compressed-evidence-two-pass-judge.jsonl
```

推荐的 two-pass 标准模板是先跑 `process_evidence`，再跑 `evaluate_rerank`。这样可以同时拿到单样本链路评分和 baseline vs rerank 的对比评分：

```bash
export OPENROUTER_API_KEY="<your-openrouter-api-key>"
export DEEPSEEK_API_KEY="<your-deepseek-api-key>"

./.venv/bin/python -m rag_context_compressor.cli.process_evidence \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output /tmp/compressed-evidence-two-pass.jsonl \
  --route-policy quality \
  --rerank-base-url http://127.0.0.1:8009 \
  --require-rerank-healthy \
  --llm-judge-mode two-pass \
  --llm-judge-provider openrouter \
  --llm-judge-model qwen/qwen3.6-plus:free \
  --llm-judge-critic-provider deepseek \
  --llm-judge-critic-model deepseek-chat \
  --llm-judge-output /tmp/compressed-evidence-two-pass-judge.jsonl

./.venv/bin/python -m rag_context_compressor.cli.evaluate_rerank \
  --samples eval_data/normalized/demo-smoke.jsonl \
  --output-dir /tmp/rerank-eval-two-pass \
  --rerank-base-url http://127.0.0.1:8009 \
  --dataset-name demo \
  --run-prefix smoke-two-pass \
  --llm-judge-mode two-pass \
  --llm-judge-provider openrouter \
  --llm-judge-model qwen/qwen3.6-plus:free \
  --llm-judge-critic-provider deepseek \
  --llm-judge-critic-model deepseek-chat \
  --llm-judge-output /tmp/rerank-eval-two-pass/smoke-two-pass-judge.jsonl
```

two-pass 的标准输出建议看这几项：

```json
{
  "is_good_enough": true,
  "needs_adjustment": false,
  "decision": "keep",
  "adjustment_summary": "overall output is already good enough",
  "dimension_recommendations": [
    {
      "dimension": "coverage",
      "status": "ok",
      "issue": "",
      "suggested_adjustment": "keep current threshold",
      "target_parameters": [],
      "expected_effect": "no change needed",
      "priority": "low",
      "confidence": 0.95
    }
  ],
  "parameter_adjustments": [
    {
      "parameter": "relevance_threshold",
      "direction": "keep",
      "suggestion": "no change",
      "rationale": "coverage is already sufficient",
      "expected_effect": "stable output",
      "priority": "low",
      "confidence": 0.95
    }
  ]
}
```

建议按这几个维度去判断是否需要调参：

- `coverage`：重要信息有没有漏掉，若漏掉优先降低 `relevance_threshold` 或增大 `neighbor_window`
- `noise_reduction`：无关内容是否过多，若噪声偏多优先提高 `relevance_threshold` 或减小 `window_cap`
- `faithfulness`：压缩后的窗口是否忠实原文，若有漂移优先减少改写式压缩，保留更直接的原文证据
- `compression_quality`：整体是否“够短且够全”，若过长优先收紧 `window_cap`，若过短优先放宽 `neighbor_window`
- `stability`：同类样本是否表现一致，若波动大优先固定阈值并减少激进调整

如果某个维度已经很好，标准输出里就直接标 `ok`，不需要硬塞建议。

如果要把 two-pass 的建议批量导出成便于分析的 JSONL / CSV，可以跑：

```bash
./.venv/bin/python -m rag_context_compressor.cli.export_judge_recommendations \
  --input /tmp/rerank-eval-two-pass/smoke-two-pass-judge.jsonl \
  --output-jsonl /tmp/rerank-eval-two-pass/smoke-two-pass-recommendations.jsonl \
  --output-csv /tmp/rerank-eval-two-pass/smoke-two-pass-recommendations.csv \
  --summary-json /tmp/rerank-eval-two-pass/smoke-two-pass-recommendations-summary.json \
  --summary-md /tmp/rerank-eval-two-pass/smoke-two-pass-recommendations-summary.md
```

如果你只想要一条最短命令，直接生成可看的报表，可以用项目脚本：

```bash
./scripts/report
```

默认它会：

- 读取 `eval_data/normalized/demo-smoke.jsonl`
- 使用 `http://127.0.0.1:8009` 的 rerank 服务
- 用 OpenRouter 做初评，用 DeepSeek 做复核
- 默认输出到 `eval_data/reports/latest`
- 自动生成完整报表：
  - `report.md`
  - `recommendations-summary.json`
  - `recommendations.csv`
  - `recommendations.jsonl`

如果要换样本集或输出目录，也可以直接使用 `./scripts/two_pass_report.py <output-dir>`，但不再需要手写整条长命令。

如果想要“测试跑完后自动出报表”，就用这个一体化入口：

```bash
./scripts/test-and-report
```

它会先启动本地 mock rerank 服务，再跑全量测试；测试成功后，如果 `OPENROUTER_API_KEY` 和 `DEEPSEEK_API_KEY` 都已设置，就会自动生成报表。

## 5. 完整测试后的自动报表

完整测试跑完后，标准收尾动作就是直接生成对应报表。推荐把报表输出到一个独立目录，比如 `eval_data/reports/<run-name>` 或 `/tmp/two-pass-report`。

```bash
./scripts/report
```

这一步会自动完成：

- 跑完整的 two-pass judge 流程
- 导出标准化建议
- 生成可直接阅读的 `report.md`
- 同步落盘 JSONL、CSV 和 summary JSON 供后续分析
- 这一整套流程也可以由 `./scripts/test-and-report` 或 `make test-report` 自动触发

如果需要更正式的回归留档，建议把输出目录换成带日期或 run name 的路径，例如：

```bash
./scripts/two_pass_report.py eval_data/reports/2026-04-06-smoke
```

## 6. 评测集刷新

```bash
./.venv/bin/python -m rag_context_compressor.cli.build_public_eval \
  --output-root eval_data \
  --hotpotqa-limit 300 \
  --financebench-limit 150 \
  --boolq-limit 200 \
  --regression-per-dataset 50
```

## 怎么判断结果对不对

- `process_evidence` 输出里，`mode`、`provenance`、`trace` 正常出现
- 核心路径输出可直接作为下游回答窗口使用
- rerank `strict` 模式遇到不健康服务时明确失败
- 在线 judge 超时或失败时，按 `fail_soft` 规则降级，而不是静默通过
- `evaluate` 报告没有明显回退
- 对比评测能看出 lexical、rerank 和当前核心路径的差异
- LLM judge 报告能给出结构化评分、缺失信息和噪声点评
- 完整测试结束后，`./scripts/two_pass_report.py <output-dir>` 能稳定产出 `report.md` 和汇总文件

## 进一步阅读

- [`Testing Strategy`](./testing-strategy.md)
- [`Core Path Completion Definition`](./core-path-completion-definition.md)
- [`Evaluation And Datasets Plan`](./evaluation-and-datasets-plan.md)
