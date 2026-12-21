# Intake 红旗复核协议（v1.0，2026-12-21）

> 适用：`tools/intake_frontier.py` 产出的 `layer_a_ledger.jsonl` 中 `status=FLAG`
> 的行，以及 `layer_b_backlog.jsonl` 的挂账行。本协议是 RIA 总纲（docs/22）
> 内核在分诊环节的执行化：红旗是**待收讫的核查请求**，不是指控。

## 0. 配额（deed-quota 对齐）

- 每批复核预算上限：**50 条/周**（人工带宽是硬上限，超预算按 §2 排序进入积压队列，
  不丢弃、不插队）。
- 每条复核目标时长 ≤10 分钟；超过即说明该红旗属于 RIA 专案而非分诊。

## 1. 四问终审模板（对齐 RIA 核心四硬规则）

对每条 FLAG 依次回答，任一问无法作答 → 判 `INSUFFICIENT`（挂账，不升级）：

| # | 问题 | 记录字段 |
|---|---|---|
| Q1 | **基线**：被检数字的原始上下文是什么（哪个指标、哪个分母、原文如何定义）？ | `baseline` |
| Q2 | **零假设**：若作者无错，什么合理解释能同时解释该偏差（精确 CI、四舍五入、加权、截断）？ | `null_explained` |
| Q3 | **分层**：该解释能否用原文其他数字交叉验证（同表同行、方法段声明）？ | `stratified` |
| Q4 | **KILL**：偏差量级是否超出一切上述解释的容差？是 → 进入 RIA 专案队列；否 → 判 `TOOL_ARTIFACT` 或 `WITHDRAWN` | `kill` |

## 2. 处置路由

- `TOOL_ARTIFACT`（工具伪因）：**必须**把该原始数值对写入 selftest 回归夹具
  （首批 3 条即此路径：v0.2→v0.3，`15.3 (4.7–26.0)` 与 `0.04 (0.01–0.24)`）。
- `INSUFFICIENT` / `WITHDRAWN`：回写 `registry/incompleteness-breakpoints.json`
  一行（judgment debt，含 record_sha256 可追）。
- `KILL` 成立：移交对应 RIA 层（生物医学统计类 → SFRA 专案；涉临床/器械宣称 → MCIA），
  分诊层到此为止——**level 永不自行升级**，`machine_checked → externally_validated`
  必须由 RIA 层的独立锚点完成。
- 排序：检查类型置信度（rowsum > grim > pct > point-in-CI > ratio-ci）× 期刊层级，
  高者优先入队。

## 3. Layer B 挂账的消费规则

`layer_b_backlog.jsonl` 是 RIA 专案的**候选清单**（不可判定但已计数的统计主张密度表）。
开新专案时按 `b_claims` 降序 SELECT，而不是从全量文献人肉起步。挂账行同样带
record_sha256，超预算的挂账计入 judgment debt 总量，季度回顾时如实报数。

## 4. 不变式

- 红旗复核结论不回填、不改写原始 ledger 行（勘误另立行，指向原 record_sha256）。
- 任何对外输出（论文、报告、Zenodo）引用红旗时必须携带 `r4_disclaimer` 原文。
- 本工具的失败史（伪因清单）是发布物的一部分，不隐藏。
