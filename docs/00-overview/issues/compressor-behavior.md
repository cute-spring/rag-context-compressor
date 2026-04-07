# Compressor Behavior Gaps

## Summary

extractive compressor 的现有测试覆盖了主路径，但对 fallback、去重、边界值和语言混合的覆盖还不够。

## Why This Matters

- fallback 不稳会让无匹配输入输出不可预测
- 去重不稳会导致上下文膨胀或重复证据
- 边界值不稳会让压缩结果在小改动下波动
- 中英文混合行为如果不明确，后续改 tokenizer 时容易引入回归

## Scope

- query overlap 选择逻辑
- constraint bonus 逻辑
- fallback 去重逻辑
- `max_sentences` 截断
- 空输入处理
- 中英文混合输入

## Planned Checks

- 无词重叠时回退到去重后的原始顺序
- 重复句不会重复进入输出
- `max_sentences` 截断稳定
- 空输入不崩溃
- 中英文混合行为有明确预期

## Acceptance Criteria

- 每个关键分支都有对应测试
- 输出顺序和内容在边界条件下稳定
- 语言混合场景行为明确且可回归

