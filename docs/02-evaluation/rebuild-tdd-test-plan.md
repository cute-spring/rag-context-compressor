# Rebuild TDD Test Plan

## Goal

这份文档用于当前阶段的重建策略：

- 不兼容旧实现
- 不继承旧测试口径
- 先写新主线测试
- 再按测试重建主代码

当前默认主线：

```text
Query
-> Chunk Re-rank
-> In-Chunk Structured Passage Split
-> Passage Re-rank
-> Neighbor Expansion
-> Core Window
-> Online Judge
-> Final Window
-> Downstream Answer Layer
```

增强路径不属于当前第一阶段必做项。

## TDD Rule

第一阶段严格采用：

- 先写失败测试
- 再写最小实现
- 再清理重构

当前阶段不再保留旧实现兼容层，不再为旧 CLI、旧 contract、旧 mock baseline 编写适配测试。

## Test Scope

### 1. Unit

目标：验证核心路径中的确定性逻辑。

必须覆盖：

- 意图分类输出单标签结果
- 动态预算解析
- chunk 内 passage 结构化切分
- passage 排序
- neighbor expansion
- trace 中的关键字段生成

### 2. Contract

目标：锁住当前第一阶段的正式接口。

必须覆盖：

- `answer-window.v2`
- metadata 边界：`chunk_metadata` / `passage_metadata` / `user_metadata`
- judge 输入输出 schema
- enhancement callback 输入输出 schema

### 3. Integration

目标：验证核心路径端到端行为。

必须覆盖：

- `query + documents -> answer-window.v2`
- online judge 正常放行
- online judge 超时后 `fail_soft`
- callback 开关关闭时不触发用户策略
- callback 开关开启时由用户策略接管增强决策

### 4. Eval

目标：在实现完成后做验收门禁。

必须覆盖：

- `token reduction >= 25%`
- `filtered better or tie >= 80%`
- `filtered worse <= 10%`
- 高风险 `INTENT_POLICY` 样本不系统性丢约束

## First Test Batch

第一批测试只锁住核心路径骨架，不提前把增强路径做重。

### Unit

- `tests/unit/test_intent_classifier.py`
- `tests/unit/test_window_budget.py`
- `tests/unit/test_passage_splitter.py`
- `tests/unit/test_neighbor_expander.py`

### Contract

- `tests/contract/test_answer_window_contract.py`
- `tests/contract/test_judge_contract.py`
- `tests/contract/test_enhancement_callback_contract.py`

### Integration

- `tests/integration/test_core_pipeline_runtime.py`
- `tests/integration/test_judge_fail_soft.py`
- `tests/integration/test_callback_switch.py`

### Eval

- `tests/eval/test_acceptance_gates.py`

## Red Phase Expectation

在当前阶段，这批测试应该先失败。

允许的失败类型：

- module not found
- attribute not found
- contract mismatch
- behavior mismatch

只要失败能明确指向“下一步该实现什么”，就是合格的 RED 阶段。

## Build Order

按下面顺序实现，避免一次拉太大：

1. `core.types`
2. `core.intent`
3. `core.budget`
4. `core.splitter`
5. `core.rerank`
6. `core.expand`
7. `core.contracts`
8. `judge.protocol`
9. `runtime.core_pipeline`
10. `runtime.fail_soft`

## Acceptance For The Rebuild Stage

当前这轮“重建前测试先行”的完成标准是：

- 旧主线代码和旧测试已清理
- 新测试方案文档已建立
- 第一批新测试文件已落地
- 新测试运行后出现预期失败

只有完成以上步骤，才进入新主代码实现阶段
