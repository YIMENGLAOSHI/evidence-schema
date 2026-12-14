# TOE-SYLVA 公理审计：260 条 `axiom` 里有什么

对象：`yimeng2026/TOE-SYLVA @ dfc8b037475d0487c2966b3afd03f0c473cb9f10`
可复现性锚点：manifest root `d4a594af43daf66128764f2b37407be3e176a9882c8ae7046cf103b454210db9`
（26,223 个文件；同一 commit 的归档字节随 GitHub 端点不同，故不用 digest 作锚）
产物：`reports/toe-sylva-axiom-audit-dfc8b03747.json`（sha256 `a3fb0dc933d0dbd1`）

## 1. 计数（单一脚本、单一正则集，自洽）

| 项 | 值 |
|---|---|
| 扫描 `.lean`（≤2MB） | 22,452（另有 1 个 >2MB 跳过） |
| `axiom` 声明（代码区） | **260** |
| 含 `axiom` 的文件 | **83** |
| 唯一公理名 | **200**（出现次数之和恰为 260，口径自洽） |
| 名字指向著名命题/结果的公理 | **43**（如 `CookLevin`、`P_neq_NP`×2、`SAT_is_NPComplete`、`hodge_conjecture_axiom`、`yang_mills_mass_gap_axiom`、`beale_kato_majda_criterion`×6、`FirstFourZerosRH`×2、`planar_3sat_np_complete`×2） |
| **同一标识符既作 `axiom` 又作 `theorem`/`lemma`** | **51 个** |

仪器与限制：全部匹配在**剥离行注释/块注释/字符串体之后**进行；行首锚定统一带 `re.M`
（上一轮 `axiom=0` 就是漏了它）。**这是文本层结论**——该包从未编译成功，
所以拿不到 Lean kernel 的真实依赖事实（`#print axioms` 不可用），
下文"被引用"指证明体文本引用，不等同于 kernel 依赖。

## 2. 最硬的一条：把 P≠NP 写成公理，再"证明" SAT 不在 P

`archive/v5_4x/SAT_CookLevin_v5_42.lean` L707–715 逐字：

```lean
axiom P_neq_NP :
  ¬ (∀ {α : Type} [Inhabited α] (L : DecisionProblem α), InNP L → InP L)

theorem SAT_not_in_P :
  ¬ InP (fun (φ : CNFFormula) => IsSatisfiable φ) := by
  by_contra h
  have hP_eq_NP := SAT_in_P_implies_P_eq_NP h
  exact P_neq_NP hP_eq_NP
```

**读法**：结论所需的 Millennium 级命题已完整出现在假设清单里 ⇒ 这不是"形式化证明了
SAT∉P"，而是**以公理形态把答案写进前提**。对应 **SID-F2（前提偷渡）** 与 **SID-F6（无归属公理发明）**。
同文件 L372–383 更进一步：`axiom CookLevin : IsNPComplete (satisfiable CNF)` 之后
`theorem CookLevin_split` 只是把它 `⟨h.1, h.2⟩` 拆开——**Cook–Levin 本是 1971 年已证的定理，
这里既不证也不引 Mathlib，而是直接公理化**。

同类：`releases/src/Complexity.lean` 的 `axiom yang_mills_mass_gap_axiom`、
`releases/src/Hodge.lean` 的 `axiom hodge_conjecture_axiom`、
`Computability/CookLevin.lean` 的 `axiom CookLevinReduction`（归约本身被假设）。

## 3. 51 个"既是公理又是定理"

同一标识符在不同文件里身份互斥，且无一致性约束（部分清单）：
`CircuitSAT_is_NPComplete`、`ThreeSAT_is_NPComplete`、`SAT_is_NPComplete`、`SAT_in_NP`、
`SAT_in_P_implies_P_eq_NP`、`SAT_CircuitSAT_equivalent`、`RH_statement`、`P_subset_NP`、
`BerryPhase_GaugeInvariance`、`BerryConnection_GaugeTransformationLaw`、`ChernNumberInteger`、
`InstantonModuliDimension`、`KLDivergenceNonNegative`、`TKNN_Formula`、`CNFEncoding_soundness` …

含义：语料对"什么被假设、什么被证明"**没有单一事实源**；同一命题在一份副本里是公理、
在另一份里是定理（常是 `archive/`、`releases/src/`、`v5_4x/` 之间的重复副本），
因此任何"已形式化证明"的宣称都必须指明**具体文件**才可能为真。

## 4. 与既有结论的关系

- 本文**恢复**了此前被我错误撤销的指控：TOE-SYLVA 确有大规模"未证命题公理化"问题
  （旧数 263 数量级正确，真值 260 + 0 `opaque`）。
- 仍成立的撤回项：`41,947 sorry`、`142,037 文件`、`26,892,120 声明`（Mathlib 污染）。
- 核心结论不变：该包**从未构建成功**（真编译门 `pass=0 fail=7`）。
- 对照正面锚点 RP-SW-LEAN-2026：那边把物理输入写成**具名谓词 H0–H7 进入定理类型**、
  公理仅 8 条且全部具名为经典数学、并有 `#print axioms` 证书；这边 260 条公理、
  51 个身份冲突、无任何 kernel 证书。**差别不是风格，而是可否审计。**

## 6. 逐条分类（按陈述文本，不按标识符）

| 类别 | 条数 |
|---|---|
| 著名未解问题/ Millennium 相关 | **10** |
| 已知定理被当作公理（Cook–Levin、NP 完全性、Beale–Kato–Majda、Leray–Hopf、P⊆NP…） | **24** |
| 物理假设（Berry/Chern/TKNN/instanton/EPR/规范场…） | **37** |
| 数学存在性/上界类辅助假设 | **62** |
| 未归类（抽查为技术辅助公理，如 `partialTraceB_PosSemidef`：可靠但未证） | **127** |

分桶依据是对**陈述正文**做模式匹配，避免"名字像"就归类。

## 7. 263 与 260 的差额已彻底解释

同一 commit 的归档里：
- **未剥注释**的行首匹配 = **263**
- **剥注释后**代码区 = **260**
- 差异恰为 3 行，且都在块注释内（`NumberTheory/Entanglement* L19`、`StandardModel/Lagrangian* L41`、
  `archive/v5_4x/SYLVA* L5`，内容如 `axiom postulate {α : Sort _} : α` 这类说明文字）

⇒ 历史上流传的"263"并非乱填，而是**口径不同**（含注释）。本审计两个数都记，并注明口径。

## 8. 四条逐字案例

1. **P≠NP 入公理再推出 SAT∉P**（`archive/v5_4x/SAT_CookLevin_v5_42.lean` L707–715）——见 §2。
2. **Hodge 猜想的空虚前提**（`releases/src/Hodge.lean` L483）：
   `(h_arises : ∃ (X : Scheme), True)` —— 经典猜想要求类来自代数闭链；此处前提体就是 `True`，
   不携带任何内容，于是公理直接宣称"任意 `(2p,p)` 纯 Hodge 结构都满足 Hodge 猜想"。
3. **Navier–Stokes 全局正则性**：`def GlobalRegularity : Prop := ∀ u0, …` 之后
   `axiom sylva_ns_regularity : GlobalRegularity`，同名公理出现在 **7 个文件**（含 `archive/`、
   `releases/src/`、`MillenniumProblems/`）。
4. **Yang–Mills 质量间隙**：`axiom yang_mills_mass_gap_axiom : ∃ (Delta : ℝ), Delta > 0 ∧ MassGap ≥ Delta`，
   其后 `theorem mass_gap_numerical : MassGap ≥ 1.5` 以 `sorry` 收尾，且注释自陈
   "Unprovable from current definitions … 置信度：0.02"。
   **公平起见**：债务是**公开承认**的，问题不在该文件，而在任何对外"已完成"的表述。

## 9. 自报健康度审计（含我一个被证伪的猜测）

`archive/v5_4x/SYLVA_ProjectMeta_v5_44.lean` 有 13 条 `zeroSorry := true`。
我最初怀疑这是伪造的绿灯，**逐条解析 `filePath` 并统计代码区 sorry 后被推翻：13/13 属实**
（那些文件确实 0 sorry）。错猜保留在此，不作静默删除。

真正的缺口是**指标层次**：该仪表只测"有没有 sorry"（verification），
不测"假设是什么"（assumption review）。例如 `Module04_InformationGeometry_v5_42.lean`
报 `ZERO SORRY ✓ / health 95`，同时声明 **6 条公理**
（`partialTraceA/B` 及其正性、保迹性质）——这些是可靠但未证的教科书事实，
**在健康分里完全不可见**。这正是 `formalization-assurance` 三层模型要分开处理的对象。

## 10. 待办（更新）


1. ~~逐条判定 260 条公理~~ **已完成**（见 §6 分类与 §8 逐字案例）；余下是把 10 + 24 两类整理成可提交清单；
2. 若能修复语法/构建，用 kernel 的 `#print axioms` 复核真实依赖（文本引用 ≠ kernel 依赖）；
3. 把 51 个身份冲突整理成可提交的 issue 清单（对外需授权）。

## 11. 对象来源分析（对照被钉住的 Mathlib）

对照基准：`lakefile.lean` 中 `require mathlib ... @ 8a178386ffc0f5fef0b77738bb5449d50efeea95`，
本地 `.lake/packages/mathlib` 的 `git rev-parse HEAD` 与该 rev **一致**，`git describe` 为 `v4.29.0`，
工具链 `leanprover/lean4:v4.29.0`。扫描 7,871 个 `Mathlib/*.lean`，得 167,964 个声明标签。

| 指标 | 值 |
|---|---|
| 公理陈述中至少出现一个「仅语料定义」的概念 | **186 / 260** |
| 公理陈述里**没有任何**标识符见于 Mathlib | **115 / 260** |

被检查的关键概念在 Mathlib 中的出现次数（字符串级）：

| 概念名 | Mathlib | 结论 |
|---|---|---|
| `MassGap` / `massGap` | 0 / 0 | 语料自造 |
| `HodgeConjecture` / `PureHodgeStructure` | 0 / 0 | 语料自造 |
| `GlobalRegularity` | 0 | 语料自造 |
| `PClass` / `NPClass` / `IsNPComplete` / `CNFFormula` | 0 | 语料自造 |
| `ShortWeierstrassCurve` | 0 | 语料自造（Mathlib 有 `WeierstrassCurve`） |
| `IsNontrivialZero` / `nontrivialZero` | 0 | 语料自造 |
| `DensityMatrix` / `partialTrace` / `vonNeumannEntropy` | 0 | 语料自造 |
| `npComplete`/`NPComplete`/`npHard`/`PolynomialTime`/`Cook`/`"P = NP"` | 0 | **Mathlib 无 NP 完全性形式化** |
| `riemannZeta` | 175（15 文件） | Mathlib 有；**语料又自定义同名对象（遮蔽）** |
| `EllipticCurve` | 45（16 文件） | Mathlib 有 |
| `entropy` | 121（7 文件） | Mathlib 有（Shannon/二进制熵） |
| `BSD`/`Birch`/`Navier`/`Beale`/`Majda`/`Leray` | 0 | Mathlib 无此理论 |

### 公平表述

自造定义**本身不是错**：Mathlib v4.29.0 里根本没有 NP 完全性、Navier–Stokes、Yang–Mills
质量间隙、BSD 的形式化，语料若要做这些题目，必须自建词汇。
问题在于**自建词汇之后把该领域的核心命题写成 `axiom`**：

- `CNFFormula` / `IsNPComplete` 是自造的，但 Cook–Levin（1971）是**已证明的定理**；
  把它写成 `axiom CookLevin` 而非证明，就不是"形式化"而是"假设"。
- `riemannZeta` 在 Mathlib 已有权威定义（含函数方程、零点相关结果），
  语料另立同名定义并据其宣称 RH 相关结论 ⇒ 结论只关于**替身对象**（FA-F1）。

### 可执行的更正建议（按性价比）

1. 删除语料自定义的 `riemannZeta`，改 `import Mathlib.NumberTheory.LSeries.RiemannZeta`；
2. 用 Mathlib 的 `WeierstrassCurve` 替换 `ShortWeierstrassCurve`；
3. 若要谈 NP 完全性，先向 Mathlib 提交 `PolynomialTime`/`NPComplete` 的**基础定义与 Cook–Levin 证明**
   （或引用已形式化他的库），而不是 `axiom`；
4. 对 186 条含自造谓词的公理逐条标注"是否等价于某已知定理"，形成可审查清单。

### 方法边界

名称级比对是**必要非充分**：不同名也可能数学等价（需人工/编译核验）；
且由于该包**从未编译成功**，以上均非 kernel 事实。明细 CSV：
`reports/toe-sylva-axioms-mathlib-provenance-dfc8b03747.csv`（260 行）。

## 12. 判据固化（跨域）
本审计的"替身对象"教训（§11 的 `riemannZeta` 遮蔽、结论只关于替身）已固化为确定性判据 **`RIA-J-SHADOWDEF`**（`tools/model_claims_check.py` + `registry/model-claims.json`，selftest/pytest 覆盖），本 TOE-SYLVA 案例即其 **anchor_case**。同一判据经材料线复用并验证：LK-99 的"超导"证据实为 Cu₂S 杂质替身（见 `github.com/yimeng2026/materials-ria-audit`，`experiments/lk99/`）——一条判据同时覆盖形式化数学与凝聚态实验，落实 §4.3 的跨域闭环审计链。姊妹判据 **`RIA-J-METRICFLIP`**（替身指标，Matbench ROC-AUC=阈值BA，真实提交 9 模型 70 行验证）同源。
