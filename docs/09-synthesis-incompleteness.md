---
title: "09 · 合成不完备规范（SID）— evidence-schema 第 8 号规范"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "它解决什么"
  - "三条可执行约束"
  - "怀疑证书"
  - "判断债"
---
# 09 · 合成不完备规范（SID）— evidence-schema 第 8 号规范

> 状态：**Provisional / Under Suspicion**。本规范只放**约束与校验**，不放业务代码。
> 依据：《Who, What, Where, When, Why》九章 + 本主页 `Synthesis.lean` 内核。

## 1. 它解决什么

`evidence-schema` 已用五级量表回答"这条结论有多少证据"。但它**不**回答两个 SID 问题：

1. 一条**跨域断言**是否犯了"错误粒度的连接"（把 Indicator/Normative 当成 Metric 桥）；
2. 一个合成系统能否**自称完备**（SID 命题一/二/四：不能——除非向外部收讫交接）。

本规范把这两类判定写成 JSON Schema 可执行约束，与五级量表**同构映射**。

## 2. `judgmentState ↔ 五级量表` 映射

| `judgmentState`（七步流水线归宿） | 允许的最高 `evidenceLevel` | 升级前置 |
|---|---|---|
| `reject` / `stop_loss` | ≤ `generated` | 记录"未反驳却被取消"的谓词（反偷换） |
| `suspended`（**默认态**） | ≤ `executed` | 补齐必然失败句 / 残差后方可重判 |
| `pass_with_addendum` | ≤ `machine_checked` | 强制附 `certificate.residues` 与 `lossStatement` |
| `pass` | ≤ `numerically_reproduced` | 桥良构 + 反抹除通过 |
| （仅外部独立验证者出具） | `externally_validated` | **必须** `certificate.receiptConfirmed = true` |

**硬边界（不可自动升级）**：任何工具/CI **永不**把 `machine_checked` 自动跳到 `externally_validated`。语义上升链只能由系统外的收讫动作闭合——这是 SID 命题四的形式面，也与本生态既有"不可自动升级"口径一致。

## 3. 三条可执行约束（Schema `allOf` 已实现）

- **C1 反 master framework（SID 命题二）**：`claimsMasterFramework = true` ⟹ `judgmentState ∈ {suspended, reject}`。自称"统一/穷尽/万能框架"者不可能 pass。
- **C2 反比较规范层（原文 §1.4/§6）**：桥 `kind = compare` 且目标 `normative` ⟹ `judgmentState ∈ {reject, stop_loss}`。Normative 只许并置。
- **C3 反抹除（原文 §2.3.2）**：`aggregate.distributionKnown = false` ⟹ `judgmentState ∈ {suspended, reject, stop_loss}`。分布未知时禁止由总量推个体。

## 4. 怀疑证书（对应 Lean `SuspicionCertificate`）

一条被采纳的统一桥，其交付物**不是**单条结论，而是三元组：

1. `residues`（**非空**）：命名出的、该系统无法自闭的残差（该合成的"哥德尔句位"）——**无法把系统判为完备**；
2. `authorHandoff` / `recipientHandoff`：收讫人必须 ≠ 作者（SID 命题一：不能自证）；
3. `receiptConfirmed`：无确认收讫即未完成交接（原文 §3.7/§9.9），未确认者默认停留在 `suspended`。

## 5. 判断债（可测，仅作 L1 档案完备度）

`JudgmentDebtRatio = 未裁决流通断言数 / 全部流通断言数`。

- 由 `tools/synthesis_check.py --debt` 计算；
- **Loss Statement 强制**：它衡量的是**档案是否附了裁决记录**（archive completeness），**不是**裁决质量；至多 L1（同域时间序列趋势可比），**绝不**跨机构作 L2，也**绝不受**赋货币/数值分（沿用原文 §8.8/§9.2 对"判断债"隐喻的自缚）。

## 6. metaphor-tax（本规范对自身隐喻的诚实清算）

- **"证书/收讫"** 隐喻仍依赖 `receiptConfirmed` 由**第三方**填写；若由作者自填即退化为 §9.1 的自我认证复发。校验器只检查"填了"，不担保"独立"。
- **"残差=哥德尔句"** 是**结构类比**，非对任何具体科学对象证明了不完备性；凡缺 §1 假设纪律（可有效公理化、可编码算术、自指谓词存在）的外推即为 Misplacement，本规范不背书。
- 本规范本身依原文规矩进入流通时，状态应为 **suspended（待独立验证者确认）**。

## 7. 与 Lean 内核的对应

| Lean（`Synthesis.lean`） | 本规范字段 | 定理/约束 |
|---|---|---|
| `Contradiction4`（含 `failing`、`outsideHome`） | `contradictionUnit` | 无必然失败句则类型不可构造 = 采纳判据 |
| `bridgeWf compare normative = false` | C2 | `no_compare_over_normative` |
| `aggregate.distributionKnown` | C3 | `erased_blocks_inference` |
| `externallySealed`（authorId ≠ handoffId） | C1 前提 + `certificate` | `no_self_certification` |
| `SuspicionCertificate.residues` 非空 | `certificate.residues.minItems=1` | 反"完备宣称" |
