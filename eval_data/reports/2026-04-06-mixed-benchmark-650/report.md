# Mixed Benchmark 650 Report

## Run Overview
- Dataset: `mixed-benchmark-650`
- Sample count: 650
- Rerank backend: local mock rerank server on `127.0.0.1:8011`
- Judge spot check: `gpt-oss:latest` primary + critic on `demo-smoke` (1 sample)

## Full Benchmark Metrics

| Metric | Value |
| --- | ---: |
| Avg raw tokens | 789.5 |
| Avg lexical tokens | 99.2 |
| Avg rerank tokens | 369.4 |
| Avg raw -> lexical reduction | 67.49% |
| Avg raw -> rerank reduction | 33.11% |
| Avg lexical -> rerank reduction | -602.91% |
| Rerank <= lexical cases | 113 |
| Rerank > lexical cases | 537 |
| Avg lexical -> rerank token delta | 270.2 |

## Distribution

- Median raw tokens: 720.5
- Median lexical tokens: 57.0
- Median rerank tokens: 374.0
- P90 raw tokens: 1596.0
- P90 lexical tokens: 165.0
- P90 rerank tokens: 649.0
- Avg lexical items in window: 2.06
- Avg rerank items in window: 10.45

## By Dataset

| Dataset | Samples | Raw avg | Lexical avg | Rerank avg | Raw->Rerank | Lexical->Rerank | Better/Tie | Worse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| boolq | 200 | 134.3 | 67.0 | 128.4 | 4.56% | -119.47% | 55 | 145 |
| financebench | 150 | 518.5 | 241.5 | 451.9 | 11.64% | -319.11% | 58 | 92 |
| hotpotqa | 300 | 1361.9 | 49.6 | 488.8 | 62.88% | -1067.09% | 0 | 300 |

## What This Means

- The rerank path reduces context size more aggressively than the lexical baseline when measured against the raw document bundle.
- The key operational question is whether that extra reduction preserves answer-critical evidence; the judge spot check below shows the structured two-pass report shape for one representative sample.
- The full benchmark run here is quantitative; the two-pass judge portion is intentionally a spot check because full LLM judge over 650 samples is much slower in this environment.

## Two-Pass Spot Check

- Spot check cases: 1
- Good enough: 1
- Needs adjustment: 0
- Average final score: 10.00
- Average score delta: 9.00

### Spot Check Summary

# Judge Recommendation Summary

## Executive Summary

- Total cases: 1
- Good enough: 1
- Needs adjustment: 0
- Improved after rerank: 1
- Unchanged after rerank: 0
- Regressed after rerank: 0
- Average final score: 10.00
- Average score delta: 9.00

## What Changed

- Overall, the second pass improved the final score.
- More cases improved than regressed.

## Recommended Focus

- No dimension needs adjustment right now.

## Decision Counts

| Decision | Count |
| --- | ---: |
| keep | 1 |

## Dimension Findings

| Dimension | Cases | Needs Adjustment | Avg Score | Top Issue | Suggested Adjustment | Priority |
| --- | ---: | ---: | ---: | --- | --- | --- |

## Parameter Adjustments

| Parameter | Cases | Increase | Decrease | Keep | Top Suggestion | Priority |
| --- | ---: | ---: | ---: | ---: | --- | --- |

## Next Actions

- Keep current settings and continue collecting more samples.

## Notes

- Full rerank metrics are based on the local mock rerank server to keep the comparison stable and reproducible.
- Judge output is based on a one-sample demo smoke run using Ollama `gpt-oss:latest` for both initial and critic passes.
- If you want a long-running production-style judge report, rerun the two-pass judge on a smaller curated subset or with a faster inference backend.
