---
title: "与既有外部约定集 formalization-assurance 的对齐（以及它如何收窄 RIA 的新颖性宣称）"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "结论先行"
  - "该约定集的模型"
  - "符号冲突"
  - "采纳清单"
---
# 与既有外部约定集 formalization-assurance 的对齐（以及它如何收窄 RIA 的新颖性宣称）

核实日期：2026-12-10（所有事实均由我们直接经 GitHub API 一手读取，非引用他人转述）

## 0. 结论先行

`math-commons/formalization-assurance` **存在、成体系、且正在被使用**。它是针对
**Lean 4 形式化项目**的「保障性（assurance）」约定集：24 个文件，含 8 份规范文档、
7 份模板（`templates/`）、1 个可复用 CI（`.github/workflows/assure.yml` +
`templates/assurance.caller.yml`），仓库描述为
"Formalization assurance conventions: verification, validation/faithfulness, axiom vetting, formalization.yaml"。

**因此：** RIA/SID 在「形式化产物的保障」这一层的词汇与做法**不是我们发明的**，
而是与该约定集高度同构。任何声称「首创形式化审计分层」的表述都必须撤回。

RIA 的差异化因此**收窄并明确为三点**（见 §4），其余部分改为**引用并遵循**该 hub。

## 1. 该约定集的模型（原文要点，非我们的转译）

README 的开篇论证：

> A proof assistant's kernel certifies that **proofs** are valid. It does **not** certify
> that a *definition means what its name claims*, that a stated theorem is *non-vacuous*,
> or that an assumed `axiom` is *true*. A development can be `sorry`-free, axiom-clean, and
> green in CI while still formalizing the **wrong object** or resting on a **false axiom**.

三层保障：

| 层 | 问题 | 手段 |
|---|---|---|
| Verification | 证明相对于显式假设是否有效 | `lake build` + `#print axioms`，CI pin 住 |
| Assumption review | 被假设的公理是否为真 | 文献引用 + 跨模型 vetting + 自审，落为逐公理持久记录 |
| Validation | 是否形式化了**正确的对象** | (a) informal↔formal 忠实度；(b) acceptance ladder（含「该规格恰有一个模型」证书） |

关键论断（`VERIFICATION_VALIDATION.md`）：

> In formal mathematics, **verification is nearly free; the residual is all validation.**
> A fully *verified* development can still be *invalid* —— 关于错对象的定理、真但空虚的命题、
> 或**假公理**（假公理能通过类型检查，只有 assumption review 能抓到，kernel 抓不到）。

其失败码：**FA-F1 = wrong object（错对象）**、**FA-F2 = vacuous / mis-stated（空虚/错述）**。

两种模式决定「保障脊柱」是哪份文档：
- **forward-chaining**（自底向上形式化一部外部经典 corpus）：主要风险 = 不忠实陈述 + 覆盖不全
  → 脊柱是 `CORRESPONDENCE_INDEX` + `FIDELITY_REVIEW`；
- **backward-chaining**（面对一个目标规格的挑战）：主要风险 = 不 sound 的公理
  → 脊柱是 axiom audit。

硬性约定（`AXIOM_AUDIT_FORMAT.md`，逐条值得采纳）：
1. `AXIOM_AUDIT.md` 必须放在**仓库顶层**，与 `README.md` 并列，"primary-visibility document"，
   不得塞进 `docs/`；
2. 它是 (i) 仍活跃的公理 (ii) 每条的 vetting 结论 (iii) 每条的 discharge 计划
   (iv) 下游消费者 的 canonical source of truth；
3. **添加/删除/改写任何公理的同一个 commit 里必须刷新审计** —— "never let the audit drift behind the code"；
4. **公理清单与计数是 kernel facts，禁止手写** —— 必须从生成的 `#print axioms` 报告派生；
5. 结论证据（模型 + 版本 + 逐字 prompt + 回复）存放于 `audit/vetting/` 的逐公理记录，
   审计表的 `Vetting` 列链接过去；出处码 `DT / GR / CX / LP / SA / PR`。

## 2. 符号冲突（必须处理，否则读者误读）

我方 SID §4 的失败模式同样占用 F 前缀，且**语义完全不同**：

| 码 | SID §4（我方） | formalization-assurance（该 hub） |
|---|---|---|
| F1 | 虚构（fabrication） | wrong object（错对象） |
| F2 | 前提偷渡（premise smuggling） | vacuous / mis-stated |
| F3 | 静默改写 | —— |
| F4 | 局部安全但全局缺陷 | —— |
| F5 | 数值充账 | —— |
| F6 | 无归属公理发明 | —— |
| F7 | 自证失败 | —— |
| F8 | 基率平原陷阱 | —— |

**新规定（即日起生效）**：跨文档引用我方失败码一律写 `SID-F1` … `SID-F8`；
引用该 hub 一律写 `FA-F1`、`FA-F2`。裸 `F1`/`F2` 视为不合格引用。
本仓库 `registry/reference-positive-cases.json` 的 RP-SW-LEAN-2026 已按此改写。

注意二者的**部分重叠**：SID-F3（静默改写）与 FA-F1/FA-F2 同属「validation 类失败」，
但 SID-F3 关注「被审对象声称证明了另一个命题」，FA-F1/F2 关注「定义/命题本身跑偏」；
SID-F6（无归属公理发明）与 hub 的 assumption review 关注点一致，
但 SID-F6 特指**把新造的假设包装成既有文献结论**，比 hub 的「假公理」更强（含署名欺诈）。

## 3. 采纳清单（改我们的做法，不只是记录）

| 采纳项 | 落到 RIA 的哪里 | 状态 |
|---|---|---|
| generate-don't-author：计数只能由机器产物派生 | VCIA / PDIA 的指标报告必须引用生成物路径（如 `audit/axiom-report.txt` 式的 golden file），禁止手填数字 | 待落地为强制字段 |
| 顶层审计文档 | 被审项目须在仓库根放 `AXIOM_AUDIT.md`（或 RIA 等价物），而非藏在 `docs/` | 已写入本文件，需进 SID 检查表 |
| 同 commit 刷新，防漂移 | RIA 的 recompute-on-refutation 规则已同向；补一条「审计落后于代码 = 独立扣分项」 | 待写入 |
| 逐假设 vetting 记录（模型+版本+逐字 prompt+回复） | 直接对齐我们「LLM 辅助审计须留原始 prompt」的既有要求；采纳其目录约定 `audit/vetting/` | 已对齐 |
| `sorry-allowlist.txt`：把未证债务显式列成清单 | TOE-SYLVA 的 571 处代码区 `sorry`（词级 5,749）至今**没有**任何 allowlist；原先引用的 41,947 已按 evidence-schema PR #55 撤回——那是含 vendored Mathlib 的本地杂树统计；这本身就是 F7 类证据 | 已作为审计发现保留 |
| 前向/后向链区分脊柱文档 | RIA 判据应随被审对象类型切换主证据文档，而非一律要求 axiom audit | 待写入 PDIA v2 说明 |

## 4. RIA 剩下的、确实不属于该 hub 的部分

该 hub 是**自我保障约定**（作者自己遵循、读者据此自查）。RIA 保留的差异：

1. **第三方对抗审计**：由审计方独立复算并给出 PASS/KILL 判决，而非提供作者自查模板；
2. **跨域**：hub 仅覆盖 Lean 4。我们的 Pinal 案例（湿实验 + 机制反证 + 主动标注局限）
   与证据图谱/临床类对象不在其射程内；
3. **判决与可推翻机制**：预注册判据（PDIA）、断点登记（breakpoints）、门控（gate）、
   反证即全量重算 —— hub 无对应物；
4. **对「作者自我审计本身是否可信」的检验**：本次 SW 案例中，我们不是相信它的 README，
   而是自己重算代码区 `sorry`/`axiom` 计数、读它的驱动脚本，才发现 golden trace
   只覆盖 8 条公理中的 6 条（证书非穷尽）。这类「审计其自我审计」的层，是 hub 结构上不会做的。

## 5. 由此修正的既有表述

- 撤回任何「RIA 首次提出形式化信任基分层审计」的说法；改为
  「与 `math-commons/formalization-assurance` 的分层一致，并扩展至跨域与第三方判决」。
- 正面锚点 RP-SW-LEAN-2026 的价值**不降低**：它恰恰是该 hub 的一个真实落地实例
  （`AXIOM_AUDIT.md` 里显式引用 hub 并声明遵循其格式），因此比 Pinal 更接近
  「我方主张的既有同构实践」——是 **homologous** 而非 merely analogous 的正例。
