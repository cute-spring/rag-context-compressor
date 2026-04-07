# Eval Data Layout

评测数据统一放在 `eval_data/` 下，按用途分层：

```text
eval_data/
  raw/
  normalized/
  curated/
  reports/
```

## `raw/`

- 保存原始下载文件或下载脚本输出
- 不直接供评测逻辑消费

## `normalized/`

- 保存已经转换成统一 schema 的 JSONL 文件
- 推荐一个样本一行
- 当前仓库内置了一个最小示例文件：`normalized/demo-smoke.jsonl`
- 参考接入 demo 也提供了一个最小候选集合：`normalized/candidates-smoke.jsonl`

## `curated/`

- 保存从标准化数据中抽出来的 smoke / regression / manual-review 子集
- 也包括 `benchmark/`，用于中等规模到较大规模的公开评测集

## `reports/`

- 保存每轮评测的 metrics、trace 摘要和人工备注

## Recommended First Workflow

1. 先用 `normalized/demo-smoke.jsonl` 验证 loader 与 metrics
2. 再接入公开数据集的下载与标准化逻辑
3. 从标准化数据切出 `curated/regression/`、`curated/benchmark/` 与 `curated/manual-review/`
4. 最后把每轮结果输出到 `reports/`

## Current Public Dataset Entry Points

- `HotpotQA`:
  - 原始数据建议放到 `raw/hotpotqa/`
  - 标准化后输出到 `normalized/`
  - 最小 smoke 子集可放到 `curated/smoke/hotpotqa-smoke.jsonl`

## Current Regression Entry Points

- `curated/regression/hotpotqa-regression.jsonl`
- `curated/regression/financebench-regression.jsonl`
- `curated/regression/mixed-regression.jsonl`
- `curated/regression/hotpotqa-regression-expanded-50.jsonl`
- `curated/regression/financebench-regression-expanded-50.jsonl`
- `curated/regression/boolq-regression-expanded-50.jsonl`
- `curated/regression/mixed-regression-expanded-150.jsonl`

## Current Benchmark Entry Points

- `curated/benchmark/hotpotqa-benchmark-300.jsonl`
- `curated/benchmark/financebench-benchmark-150.jsonl`
- `curated/benchmark/boolq-benchmark-200.jsonl`
- `curated/benchmark/mixed-benchmark-650.jsonl`

## Recommended Default Suites

1. `curated/smoke/`：验证链路没坏
2. `curated/regression/mixed-regression-expanded-150.jsonl`：日常功能回归
3. `curated/benchmark/mixed-benchmark-650.jsonl`：版本间收益与稳定性评估

## Normalized JSONL Schema

每行推荐结构如下：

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
      "passages": [
        {
          "passage_id": "p1",
          "text": "passage text",
          "metadata": {}
        }
      ],
      "metadata": {}
    }
  ],
  "gold_answer": "answer",
  "gold_answers": ["answer", "alias"],
  "gold_evidence": [
    {
      "doc_id": "doc-1",
      "passage_id": "p1",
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
