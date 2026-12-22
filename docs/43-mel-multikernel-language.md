# 43 · 衡证据驱动多内核研究语言（MEL-0 设计稿）

> 状态：**v0.1 设计稿（2026-12-22）** ｜ 数据面：`registry/kernels.json`（内核注册表，机器可读）
> 前身：本设计名（"衡证据驱动多内核研究语言"）此前仅存在于构想，全账户代码检索 0 命中（2026-12-22 复核）。本文是它的**第一份正式定义**——不是考古，是立约。
> 姊妹文档：docs/42（单内核派生谱系）· docs/22（RIA 总纲）· docs/40/41（PKI/SID）· CHALLENGE.md

## 0. 一句话

**研究主张写成一个声明式文件，由分派器路由到多个判定内核（结构/数值/统计/混合/过程/有界），各内核独立出回执，"衡规则"把多份回执融合成一个有天花板的判据——语言本身在语法层禁止越过 `machine_checked`，越级不是违规而是不可表达。**

## 1. 为什么是"衡"而不是"证"

单内核的判据是二值的（证出/没证出）。多内核的现实是：同一个主张，Lean 说结构成立、区间算术说数值在容差内、统计内核说数据不支持——**这三个"说"不在同一个刻度上**。"衡"就是把这些不同刻度的判定放到同一杆秤上：

1. 每份内核回执带**自己的**公理集、commit、容差、预算（docs/42 的 kernelCitation 形状，推广到任意内核）；
2. 融合规则是**格（lattice）上的结合**，不是投票：`PROVED ⊓ PROP ⊓ COUNTEREXAMPLE` 的合取语义预先定义（§4），冲突不取多数而落 `Suspended`——断点台账的多内核版；
3. 天花板是类型：任何回执序列的融合结果封顶 `machine_checked`。外部锚点（`externally_validated`）不是"更多内核"能逼近的极限，而是**另一类证据**（他者、独立、可追责）——这是 T-D/tb_aggregation 给语言的宪法级约束：**内核再多，聚合不转正**。

外部印证（写进本设计的信心，不是依据）：TUM 2026《From Zonotopes to Proof Certificates》正是"数值后端算、演绎内核验紧凑见证"的双内核管线；KeYmaera X 官方生态 2025-2026 持续产出（SEFM'26 自动驾驶验证、dARL 微分代数精化）。"衡证据"不是孤例发明，是正在收敛的行业形状。

## 2. 语言形状（v0 语法草图，声明式，非图灵完备）

```yaml
# claim.mel
claim:
  id: CL-2026-114
  sort: hybrid-safety          # 主张分派类型（§3 分类器）
  statement_ref: specs/braking.dl      # 内核可读的形式陈述
  informal_ref: papers/xxx.md#thm3     # 原文锚点（可空）
dispatch:
  - kernel: keymaerax          # 演绎核（混合系统）
    budget: {timeout_s: 300, mode: tactic-auto}
  - kernel: interval-num       # 数值核（区间/Flocq）
    tolerance: 1e-6
  - kernel: smt-bounded        # 有界核（Z3）
    bound: 24
evidence:                       # 运行后由分派器回填，人不可手改（append-only）
  - receipt: rc-88a1...         # 每内核一份，形状=kernelCitation 超集
verdict:                        # 衡规则输出（§4），带公理集回显
  balance: PROP                 # 一核未闭合但无反例
  ceiling: machine_checked
  debt: [rc-88a1 branch 3 unfinished]   # 未闭合分支进 judgment debt
```

设计约束（全部可检验）：
- **声明式**：`verdict` 由 `evidence` 计算得出，文件里没有证明脚本、只有被验证对象——与 M1 证书风格同构；
- **每内核缺席即声明**：不可用的内核产出 `NOT_VERIFIED` 回执行，禁止静默跳过（intake 教训、proxy 教训）；
- **预算显式**：timeout/容差/bound 是主张的一部分，不是运行细节——可复现性从"能跑"升级为"带资源语义地能跑"；
- **append-only**：证据与判据行只增不改，勘误另立行（recognition-registry 纪律）。

## 3. 主张分类器 → 内核路由（v0 六类）

| sort | 判定问题 | 首选内核 | 备选 |
|---|---|---|---|
| `algebraic` / `combinatorial` | 恒等式、计数、图结构 | Lean（结构核，已有 120 定理基座） | Isabelle |
| `numeric-fp` | 浮点算法正确性、误差界 | **FloatSpec**（Lean4，Flocq 移植，无 sorry）| Rocq Flocq+Gappa+CoqInterval |
| `hybrid-safety` | ODE/混合程序安全、控制包络 | KeYmaera X（dL；有 agent 用 REST 封装） | Isabelle（完备实闭 QE） |
| `stochastic` | CTMC/MDP 概率有界时序性质 | Storm / PRISM（概率模型检查） | RIA 统计核（数据侧） |
| `concurrent-process` | 协议/调度/无死锁 | TLA+（TLC/Apalache） | UPPAAL（时限自动机） |
| `code` | 仿真代码本体正确性 | Dafny（可执行即验证） | CBMC（有界）、Why3 |
| （任意 sort 的预筛） | 反例搜索、小情形 | Z3/cvc5 有界核 | 自研预筛器（已有） |

**注意分类器本身就是"衡"的第一道闸**：一个 sort 错配内核（比如拿 Lean 去判 CTMC 性质），产出的 PROVED 也是无效证据。路由表进 `registry/kernels.json`，改路由=改注册表=留痕。

## 4. 衡规则（verdict 融合代数，v0）

对同一主张的回执集 R，定义：

- 若任一内核出 `COUNTEREXAMPLE`（且见证被第二内核复核）→ `REFUTED`；
- 否则若存在 sort 所需的**必需核集合**全部 `PROVED`（公理集已回显、AXIOM-DEPENDENT 已声明）→ `PROVED`；
- 否则若有核 `PROP`（未闭合无反例）→ `PROP`，未闭合分支计入 `debt`；
- 否则 → `SUSPENDED`（含"核间冲突"：结构核 PROVED 而数值核给出矛盾见证——**冲突不投票，直接挂账**，这是 tb_aggregation 的工程转译：附和的多数不是锚点）。

`PROVED` 的级别仍封顶 `machine_checked`。语言里不存在"把三个内核的 PROVED 加起来变成 externally_validated"的运算——**这不是约束，这就是该语言与 LLM 生成式研究的分水岭**。

## 5. 与现有资产的关系（谁被吸收，谁退役）

| 现有 | MEL 中的角色 |
|---|---|
| proof-kernel-m0 | 结构核 + 证书/预筛/裁决模式（全生态模板） |
| RIA 六层 | 统计核的判据库（四硬规则=统计核的衡规则特例） |
| intake_frontier | 分派器的前置：文献主张→sort 的自动分类训练集 |
| derivation-map | 内核→schema 规则边，推广为内核→路由规则边 |
| evidence-schema 五级 | 语言的类型系统（不可越级） |
| CHALLENGE.md | 全语言的对抗语义：每个内核都是攻击面 |

无退役项；MEL 是把这些接口的**共同语法化**，不是替代品。

## 6. 实现路线（诚实分期）

- **M0（本档）**：语法纸面 + 路由/衡规则定义 + `kernels.json` 注册表 schema。零新代码。
- **M1**：`mel.py` 分派器原型——先接三个已就绪核：Lean（本地）、Z3（pip）、RIA 统计核（现有脚本）；产出第一份真 `claim.mel` 运行回执（候选：把 M2.5 森林证书改写成 MEL 主张，双核复核）。
- **M2**：KeYmaera X（Docker REST）+ Storm 接入；`hybrid-safety`/`stochastic` 两类 sort 的端到端标杆各一。
- **M3**：把分派器输出接进 `ai-capsule`，胶囊成为 MEL 主张的标准交付物。
- **不做**：图灵完备 DSL、自动定理翻译（Dedukti 观望）、任何"AI 生成内核判定"的路径——生成归生成，判定内核必须是确定性程序，这是宪章。

## 7. 本设计的可证伪点

写在这里，供 CHALLENGE 延伸：若有人证明 §4 的格上融合在某 sort 下**必然**把真主张判为 SUSPENDED（不完备到不可用），或证明 §2 的预算语义无法随回执可复算（预算成了黑箱），MEL-0 需要重设计。两条都在现有工具射程内——这是"华而不实"的反义词测试。
