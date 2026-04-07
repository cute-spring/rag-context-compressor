# Judge Recommendation Summary

## Executive Summary

- Total cases: 100
- Good enough: 78
- Needs adjustment: 22
- Improved after rerank: 92
- Unchanged after rerank: 2
- Regressed after rerank: 6
- Average final score: 8.18
- Average score delta: 3.18

## What Changed

- Overall, the second pass improved the final score.
- More cases improved than regressed.

## Recommended Focus

- coverage: 25 cases need adjustment; top issue is `none`; suggested adjustment is `none`.
- threshold_tuning: 14 cases need adjustment; top issue is `none`; suggested adjustment is `none`.
- compression_quality: 10 cases need adjustment; top issue is `none`; suggested adjustment is `none`.
- noise_reduction: 10 cases need adjustment; top issue is `none`; suggested adjustment is `none`.
- neighbor_expansion: 4 cases need adjustment; top issue is `none`; suggested adjustment is `none`.

## Decision Counts

| Decision | Count |
| --- | ---: |
| keep | 78 |
| tune | 22 |

## Dimension Findings

| Dimension | Cases | Needs Adjustment | Avg Score | Top Issue | Suggested Adjustment | Priority |
| --- | ---: | ---: | ---: | --- | --- | --- |
| coverage | 100 | 25 | 8.18 | none | none | low |
| threshold_tuning | 24 | 14 | 6.71 | none | none | high |
| compression_quality | 87 | 10 | 8.33 | none | none | low |
| noise_reduction | 84 | 10 | 8.58 | none | none | low |
| neighbor_expansion | 13 | 4 | 7.38 | none | none | low |
| faithfulness | 81 | 0 | 8.67 | none | none | low |

## Parameter Adjustments

| Parameter | Cases | Increase | Decrease | Keep | Top Suggestion | Priority |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| relevance_threshold | 88 | 8 | 23 | 57 | maintain at 0.6 | low |
| neighbor_window | 26 | 18 | 1 | 7 | Expand neighbor context around high-scoring passages | medium |
| window_cap | 7 | 3 | 0 | 4 | Maintain current window_cap of 8 | low |
| keep_neighbor_bias | 1 | 1 | 0 | 0 | Adjust from 'balanced' to 'aggressive' for neighbor expansion. | medium |

## Next Actions

- Tune `coverage` first: none.
- Tune `threshold_tuning` first: none.
- Tune `compression_quality` first: none.
