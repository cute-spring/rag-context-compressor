# Route Auto Language Bias

## Summary

`auto` 路由当前明显偏向英文 factoid query，对中文和中英文混合问句覆盖不足。

## Why This Matters

- 中文 query 可能无法命中 factoid 规则
- 路由结果更容易退回 `quality`
- 这会让行为看起来“稳定”，但实际上是语言偏置导致的保守回退

## Scope

- `fast / quality / auto` 路由决策
- query tokenization
- factoid prefix 判断
- complexity marker 判断

## Planned Checks

- 中文问句不会被错误地当成英文 factoid
- `auto -> quality` 分支可显式覆盖
- 路由边界值和复杂度词触发稳定
- 中英文混合 query 的行为有明确预期

## Acceptance Criteria

- 路由测试覆盖中文、英文、混合输入
- `auto` 的 fast/quality 两个分支都被显式测试
- 边界值用例可重复稳定通过

