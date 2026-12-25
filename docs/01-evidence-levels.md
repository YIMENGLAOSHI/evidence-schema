---
title: "五级科学证据量表"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "目的与适用范围"
  - "量表"
  - "1 `generated`"
  - "2 `executed`"
---
# 五级科学证据量表

规范版本：1.0.0　·　机器可读实例：[`mappings/levels.json`](../mappings/levels.json)　·　Schema：[`schemas/evidence-level.schema.json`](../schemas/evidence-level.schema.json)

## 1. 目的与适用范围

本量表给全生态提供一套**有序、可机器校验**的证据等级。它回答的问题是：**在给定记录下，最多允许声称什么**。它不回答「这个结论是否正确」，也不替代同行评议、实验复现或物理判断。

适用对象：

- 研究记录、验证回执、审计条目、组件快照；
- 任何需要声明「这条结论有多少证据」的仓库；
- 跨仓库迁移时的等级对齐。

不适用对象：

- 给理论整体打分（用六维分评，见 `05-six-dimension-review.md`）；
- 给单个证明策略打分（用八要素策略块，见 `04-policy-block.md`）；
- 描述来源类型（用 `sources[].tier`，它与证据等级正交）。

## 2. 量表

### 2.1 `generated`（第 1 级）

**定义**：产生候选。文本、公式、代码、假设、数据草案或模型输出已经形成并可以被定位，但没有任何工具真实运行。

**必须提供**：可定位产物（路径、提交号、片段哈希或稳定标识）；作者或生成方与时间；候选所针对的命题。

**允许声称**：提出了一个候选；生成了可检验的产物；该产物已登记并可供复核。

**禁止推断**：已验证；正确或物理真实；把生成物本身当作支持结论的证据。

**降级触发**：产物丢失或不可定位；无法区分人工与模型生成；命题对象缺失。

### 2.2 `executed`（第 2 级）

**定义**：工具真实运行。命令、脚本、编译器、求解器或实验流程在特定环境中执行，并留下可复查的输出或日志。

**必须提供**：可复现的命令或调用；工具名称与精确版本；执行环境与依赖版本；输出、日志或退出码；执行时间。

**允许声称**：工具运行过并产生了该输出；该输出在所述环境下可复查；失败或负结果真实发生。

**禁止推断**：输出正确；结果可推广到未运行的条件；运行成功等于验证通过；单次运行等于可复现。

**降级触发**：只有截图没有日志；命令或版本缺失；输出不可复查或已被覆盖；环境无法重建且未声明。

### 2.3 `machine_checked`（第 3 级）

**定义**：机器检查接受。Lean、测试、类型检查器、SMT 求解器或确定性校验器在固定输入上接受该断言，并留下机器可读回执。

**必须提供**：工具与版本；精确命令与工作目录；被检查对象哈希；机器回执（输出、退出码或证书）；外部 attestation 或显式 mock 标记；公理、假设与依赖版本披露。

**允许声称**：该断言在该工具、该版本与该输入下被机器接受；形式化对象与所提交源码的对应关系已检查；引用机器回执作为该狭窄命题的证据。

**禁止推断**：自然语言命题与形式化命题完全等价；物理真实；项目级证明完成；用 mock 回执支撑真实结论。

**降级触发**：使用 mock 回执却未标 `mock=true`；源码或依赖未固定；回执哈希与实际输出不匹配；公理列表未披露或含未声明公理。

### 2.4 `numerically_reproduced`（第 4 级）

**定义**：数值复现。在固定版本、固定输入与固定环境下，独立重算得到约定容差或判据内的结果。

**必须提供**：输入数据哈希；输出数据哈希；环境与依赖版本；容差、判据或比较规则；确定性声明或随机种子；复现命令。

**允许声称**：在所述输入、环境与容差下数值结果被复现；复现范围有限并已写明边界；负结果或外推失败被复现。

**禁止推断**：全域普遍成立；外推区域成立；单点复现等于理论确认；事后调整容差或样本选择。

**降级触发**：输入或输出未哈希；容差在看到结果后调整；只在训练点或校准点复现；环境不可重建；缺少独立于原实现的第二次运行。

### 2.5 `externally_validated`（第 5 级）

**定义**：外部验证。存在独立于原主张方的实验复现、独立复现、同行评议或外部审计来源，且覆盖该主张的范围。

**必须提供**：独立方名称与独立性声明；验证类型（独立实验、独立复现、同行评议或外部审计）；可定位的外部来源（DOI、URL 或报告标识）；验证时间；验证范围与原主张的对应关系。

**允许声称**：有独立来源支持该范围内的结论；该结论已经过外部复核；引用外部来源作为该范围的支持。

**禁止推断**：永久不可推翻；超出该来源覆盖范围的主张；同行评议等于结果正确；独立方复述原主张等于独立验证。

**降级触发**：来源不独立或与主张方存在利益关系；来源只重复原主张而未独立检验；来源无法定位或已撤稿；验证范围与主张范围不一致。

## 3. 不变量

1. **单调性**：`generated < executed < machine_checked < numerically_reproduced < externally_validated`。高等级必须满足低等级的全部必要条件，除非记录中显式写出例外与理由。
2. **最高满足原则**：记录只能取**当前证据实际满足的最高级别**。不能因为「快要做到了」而预先升级。
3. **范围不随级别扩大**：级别提升只增加「可声称的强度」，不自动扩大主张范围。范围由 `scope.validWithin` 单独约束。
4. **mock 不可越级**：`attestation.kind = self_computed_example` 或 `mock = true` 的记录，最高只能到 `executed`。
5. **来源层级正交**：`sources[].tier`（`official_artifact` / `peer_reviewed` / `preprint` / `watch` / `self_reported` / `unknown`）描述来源类型，不改变证据等级。
6. **撤销优先**：`retraction.retracted = true` 的记录，无论级别多高，都不得作为有效基线。

## 4. 与 Schema 的关系

| 层次 | 文件 | 作用 |
|---|---|---|
| 量表定义 | `schemas/evidence-level.schema.json` | 约束五级名称、顺序、必填说明字段。 |
| 量表实例 | `mappings/levels.json` | 唯一权威的五级说明文本。 |
| 记录校验 | `schemas/evidence-record.schema.json` | 把每级门槛写成 `if/then`，并在语义层校验哈希与引用。 |

`evidence-record.schema.json` 中的关键门槛：

- `executed`：必须至少有 `machineCheck` 或 `reproduction` 之一。
- `machine_checked`：必须有 `machineCheck`，且 `sourceSha256`、`receiptSha256`、`receiptPayload`、`attested` 齐全；`attestation.kind` 只能是 `external_attestation`、`machine_receipt` 或 `self_computed_example`。
- `numerically_reproduced`：必须有 `reproduction`，且 `inputSha256`、`outputSha256`、`deterministic=true`、`environment`、`command`、`tolerance` 齐全。
- `externally_validated`：必须有 `externalValidation`，且 `independent=true`、`kind`、`party`、`reference`、`at` 齐全。
- `synthetic=true`：`attestation.kind` 必须是 `self_computed_example`。
- `retraction.retracted=true`：必须给出 `reason`，且至少一条 claim 为 `refuted`。

## 5. 常见误用

| 误用 | 为什么错 | 正确做法 |
|---|---|---|
| 「Lean 编译通过，所以理论正确」 | 机器检查只覆盖形式化命题 | 写 `machine_checked`，并把物理主张留在 `untested` |
| 「数据库查到了，所以已验证」 | 查询成功是 `executed` | 固定数据库版本与查询哈希后才可谈 `numerically_reproduced` |
| 「同行评议过，所以不可推翻」 | 评议是来源层级，不是永久真理 | `externally_validated` 仍受范围约束 |
| 「用 mock 跑通了」 | mock 不是执行 | 最高 `executed`，并标 `mock=true` |
| 「先写 externally_validated，以后补证据」 | 违反最高满足原则 | 从 `generated` 起步，逐级升 |

## 6. 迁移检查清单

- [ ] 每条记录只有一个 `level`，且与实际证据匹配。
- [ ] `levelClaim.permits` 与 `levelClaim.forbids` 都非空。
- [ ] `scope.validWithin` 足够窄，能被证伪。
- [ ] 高级别记录的字段齐全，哈希可重算。
- [ ] 撤销记录有 `retraction`，且不再被引用为基线。
