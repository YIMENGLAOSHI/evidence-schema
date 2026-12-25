---
title: "八要素策略块注释规范"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "目的"
  - "八要素"
  - "JSON 形式"
  - "注释块语法"
---
# 八要素策略块注释规范

规范版本：1.0.0　·　Schema：[`schemas/policy-block.schema.json`](../schemas/policy-block.schema.json)　·　模板：[`templates/policy-block.template.json`](../templates/policy-block.template.json)

## 1. 目的

策略块把「一个待证命题的证明计划」写成**八个必填要素**，让审阅者不必读完整段证明也能判断：要证什么、打算怎么证、需要哪些引理与策略、把握多大、数值上是否验过、文献里有什么、归哪条验证流水线。

它记录的是**计划**，不是**证明**。策略块不能替代机器回执，也不能把未执行的策略写成已验证。

## 2. 八要素

| # | 中文名 | 字段名 | 类型 | 说明 |
|---|---|---|---|---|
| 1 | 问题 | `problem` | string | 具体的数学或科学断言；不是课题名称。 |
| 2 | 策略 | `strategy` | string | 证明或验证的整体思路。 |
| 3 | 引理需求 | `lemmas` | string[] | 需要的库引理、前置定理或定义。确实没有时写 `[]`。 |
| 4 | 策略需求 | `tactics` | string[] | 需要的 tactic、求解器或命令。确实没有时写 `[]`。 |
| 5 | 置信度 | `confidence` | number | 0..1 的校准置信度；必须写换算依据。 |
| 6 | 数值验证 | `numericalVerification` | string | MPMath/Arb 等数值检查结果；未执行必须显式写 `未执行`。 |
| 7 | 已知结果 | `knownResults` | string[] | 文献或既有结果；没有时写 `[]`。 |
| 8 | PFE PIPELINE | `pipelineTarget` | string | 归属的验证目标或流水线阶段。 |

元数据：`blockId`（`PB-...`）、`theorem`、`file`、`line` 为定位信息；`notes` 可选。

## 3. JSON 形式

```json
{
  "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/policy-block.schema.json",
  "schemaVersion": "1.0.0",
  "blockId": "PB-example-theorem",
  "theorem": "example_theorem",
  "file": "src/Example.lean",
  "line": 42,
  "problem": "要证明的具体数学断言。",
  "strategy": "证明或验证的整体思路。",
  "lemmas": ["Mathlib 引理名"],
  "tactics": ["norm_num", "simp"],
  "confidence": 0.5,
  "confidenceScale": "0..1",
  "numericalVerification": "未执行",
  "knownResults": ["相关文献或既有结果"],
  "pipelineTarget": "unit-check"
}
```

`additionalProperties: false`：不允许增删要素。需要补充说明时写入 `notes`，不要新增第九个字段。

## 4. 注释块语法

### 4.1 Lean（`--`）

```lean
-- ╔══════════════════════════════════════════════════════════════════════╗
-- ║ 千界花园策略块 — one_add_one_eq_two
-- ║ 问题：证明 1 + 1 = 2。
-- ║ 策略：先用 norm_num 归一化，再关闭目标。
-- ║ 引理需求：Nat.add_comm
-- ║ 策略需求：norm_num, simp
-- ║ 置信度：★★★★☆ (0.8)
-- ║ 数值验证：decide true
-- ║ 已知结果：Peano arithmetic
-- ║ PFE PIPELINE：unit-check
-- ╚══════════════════════════════════════════════════════════════════════╝
```

### 4.2 Python（`#`）

```python
# ╔══════════════════════════════════════════════════════════════════════╗
# ║ 千界花园策略块 — check_invariant
# ║ 问题：验证不变量在所有输入下成立。
# ║ 策略：枚举边界值后用 hypothesis 收缩。
# ║ 引理需求：无
# ║ 策略需求：hypothesis, pytest
# ║ 置信度：3/5
# ║ 数值验证：未执行
# ║ 已知结果：无
# ║ PFE PIPELINE：property-test
# ╚══════════════════════════════════════════════════════════════════════╝
```

解析规则：

1. 块以包含 `千界花园策略块` 的行开始，以 `╚` 行结束；
2. 字段行格式为 `问题：...`、`策略：...` 等，冒号可以是 `:` 或 `：`；
3. 同一字段多次出现时，**最后一次**生效，并在校验时给出警告；
4. 八个字段缺一不可；
5. `置信度` 必须能解析为 0..1。

## 5. 置信度换算

| 原始写法 | 换算 | 结果 |
|---|---|---|
| `0.45` | 直接采用 | 0.45 |
| `4/10` | 分子 ÷ 分母 | 0.4 |
| `★★★☆☆` | 星数 ÷ 5 | 0.6 |
| `★★★★☆ (0.8)` | 括号内优先 | 0.8 |
| `7`（1–10 制） | ÷ 10 | 0.7 |

规范值是 `0..1`；不要在同一仓库混用多种尺度而不注明。`confidenceScale` 固定为 `0..1`，用于声明换算后的口径。

## 6. 校验

```bash
python3 tools/evidence_check.py policy-block src/Example.lean
```

校验内容：

- 是否找到策略块；
- 八要素是否齐全；
- 置信度是否可解析且在 0..1；
- JSON 形式是否符合 `policy-block.schema.json`；
- 列表字段是否可解析（`、`、`,`、`；`、`|` 分隔）。

## 7. 示例：完整 JSON

```json
{
  "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/policy-block.schema.json",
  "schemaVersion": "1.0.0",
  "blockId": "PB-hodge-betti",
  "theorem": "betti_number_eq_sum_hodge_numbers",
  "file": "sylva_complete/Hodge.lean",
  "line": 17,
  "problem": "Betti 数等于 Hodge 数之和。",
  "strategy": "用线性等价把 Betti 数写成 Hodge 分解的直和，再逐项求 finrank。",
  "lemmas": ["LinearEquiv.finrank_eq", "DirectSum.finrank_sum", "hodgeNumber"],
  "tactics": ["rw", "simp", "ring"],
  "confidence": 0.9,
  "confidenceScale": "0..1",
  "numericalVerification": "未执行",
  "knownResults": ["Griffiths & Harris, Principles of Algebraic Geometry, Chap. 0"],
  "pipelineTarget": "unit-check"
}
```

## 8. 禁止事项

- 用策略块冒充证明：块里写「已证明」不等于 `machine_checked`。
- 省略 `numericalVerification`：未执行也要写 `未执行`。
- 置信度无依据：不要写 `0.99` 而不说明校准方式。
- 把策略块当成证据记录：策略块是计划，证据记录是结果；两者通过 `pipelineTarget` 关联，不互相替代。

## 9. 与 PFE 的关系

PFE 的 `docs/qianjie-garden-pattern.md` 1.2 节定义了八要素注释格式，`scripts/internal_strategy_engine.py` 的 `StrategyResult` 实现了对应字段。本规范采用其字段名与注释语法，统一置信度到 0..1，并把「策略块不是证明」写成 schema 之外的语义约束。映射细节见 `06-format-mapping.md`。
