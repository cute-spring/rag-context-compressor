# Reports

`reports/` 用来保存每次评测运行的输出结果。

推荐至少保存：

- `report.json`
- 本次 run 使用的数据集名称
- 运行说明和备注

## Minimal CLI Workflow

```bash
./.venv/bin/rag-predict-mock \
  --samples eval_data/curated/regression/mixed-regression.jsonl \
  --output predictions.jsonl

./.venv/bin/rag-eval \
  --samples eval_data/curated/regression/mixed-regression.jsonl \
  --predictions predictions.jsonl \
  --output eval_data/reports/mixed-regression-report.json \
  --run-name mixed-regression-smoke \
  --dataset-name mixed-regression
```

`predictions.jsonl` 每行格式：

```json
{
  "sample_id": "sample-001",
  "retrieved_ids": ["doc-1"],
  "predicted_evidence_ids": ["doc-1:doc-1:p1"],
  "predicted_answer": "answer text"
}
```

这条链路当前可以作为最小 baseline：

- `rag-predict-mock` 负责生成启发式 baseline 预测
- `rag-eval` 负责基于回归集计算 report

## Current Baseline Workflow

当前 `rag-predict-mock` 只生成 lexical baseline。

```bash
./.venv/bin/python -m rag_context_compressor.cli.predict_mock \
  --samples eval_data/curated/regression/mixed-regression.jsonl \
  --output eval_data/reports/mixed-regression-lexical-predictions.jsonl \

./.venv/bin/python -m rag_context_compressor.cli.evaluate \
  --samples eval_data/curated/regression/mixed-regression.jsonl \
  --predictions eval_data/reports/mixed-regression-lexical-predictions.jsonl \
  --output eval_data/reports/mixed-regression-lexical-report.json \
  --run-name mixed-regression-lexical \
  --dataset-name mixed-regression
```

旧的 Ollama prompt-based rerank 对比流程已删除，后续将替换为独立 rerank REST 服务。

## Recommended Daily Workflow

日常不要只看最小 regression 集。当前更推荐：

```bash
./.venv/bin/python -m rag_context_compressor.cli.predict_mock \
  --samples eval_data/curated/regression/mixed-regression-expanded-150.jsonl \
  --output eval_data/reports/mixed-regression-expanded-150-predictions.jsonl

./.venv/bin/python -m rag_context_compressor.cli.evaluate \
  --samples eval_data/curated/regression/mixed-regression-expanded-150.jsonl \
  --predictions eval_data/reports/mixed-regression-expanded-150-predictions.jsonl \
  --output eval_data/reports/mixed-regression-expanded-150-report.json \
  --run-name mixed-regression-expanded-150 \
  --dataset-name mixed-regression-expanded-150
```

版本间对比时再加跑：

```bash
./.venv/bin/python -m rag_context_compressor.cli.predict_mock \
  --samples eval_data/curated/benchmark/mixed-benchmark-650.jsonl \
  --output eval_data/reports/mixed-benchmark-650-predictions.jsonl

./.venv/bin/python -m rag_context_compressor.cli.evaluate \
  --samples eval_data/curated/benchmark/mixed-benchmark-650.jsonl \
  --predictions eval_data/reports/mixed-benchmark-650-predictions.jsonl \
  --output eval_data/reports/mixed-benchmark-650-report.json \
  --run-name mixed-benchmark-650 \
  --dataset-name mixed-benchmark-650
```
