---
title: "更正：TOE-SYLVA 的 marker 数字此前不可复现，现按 commit 重算"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "被更正的表述"
  - "错在哪"
  - "重算结果"
  - "结论如何改变"
---
# 更正：TOE-SYLVA 的 marker 数字此前不可复现，现按 commit 重算

发布日期：2026-12-10　执行人：本审计自身（对象是**我们自己的产出**，不是被审方）

## 1. 被更正的表述

以下文字目前存在于 SID v1.1 全部四版（v1.1 / v1.1a / v1.1b / v1.1c）、
`evidence-schema/docs/33-sid-doctrine-v1.1.md`、TOE-SYLVA 仓库 `README.md`、
以及 RP-SW-LEAN-2026 的对照句：

> 全库标记统计：**41,947 `sorry` / 223 `admit` / 263 `axiom`（opaque）/ 43 `native_decide`**

## 2. 错在哪

这些数字来自对**本地杂树** `C:\mwtmp\gh\slim` 等的目录遍历，而该树：

- **不是** TOE-SYLVA 仓库在某个 commit 的快照（顶层含 `academic/ papers/ archive/ releases/
  sagemath_verification/ consumer/ _api_test/` 等）；
- 含 **vendored Mathlib**（实测三棵树 `.lean` 文件数为 142,316 / 142,203 / 150,004，
  其中存在 `.lake/packages/mathlib_backup_wrong/` 这类目录）；
- 同一指标在**三棵本地树上给出三组不同值**：`sorry` 41,482 / 41,947 / 41,966，
  `axiom_or_opaque` 263 / 263 / 539。

⇒ 该组数字既不绑定 commit、也不绑定范围，**不可复现，不可引用**。

## 3. 重算结果（绑定 commit，从 GitHub 仓库 tarball 直接计算）

- 对象：`yimeng2026/TOE-SYLVA` @ **`dfc8b037475d0487c2966b3afd03f0c473cb9f10`**（main HEAD）
- 取法：`GET /repos/.../tarball/<sha>`，**116,373,879 字节**，
  `sha256 = ec75fd8dd5a56c270bb25d715a3f12a17463ba2b9b23ffffa5aff9fd7424b23c`
- 范围：tarball 内全部 `.lean` = **22,453** 个（与语法普查的 22,177 一致，差额为 >2MB 跳过与后续提交）
- 规模与密度（同一 tarball 实测）：`.lean` **22,453** 个、总行数 **3,173,765**、行首声明（theorem/lemma/example/def/structure/… 且非注释行）**648,670** 条 —— 此前宣称的 `142,037 文件` 与 `26,892,120 声明` 均含 vendored Mathlib，后者**虚高约 41 倍**
- 仪器：逐词 `\b<marker>\b` 统计（WORD），以及**剥离 `--` 行注释、`/- -/` 块注释与字符串体之后**
  的代码区统计（CODE-REGION）。抽样验尸确认分类正确：代码区命中确为
  `sorry` / `all_goals try { sorry }`，被排除者确为
  `HISTORICAL ARCHIVE - requires refactoring to comply with zero-sorry policy` 等散文。

| 标记 | WORD | **CODE-REGION** | 旧宣称 |
|---|---|---|---|
| `sorry` | 5,749 | **571** | 41,947 |
| `admit` | 223 | **200** | 223 |
| `axiom` 声明 | 411 | **260**（83 文件 / 200 唯一名） | 263（数量级基本正确，见附录 A） |
| `opaque` 声明 | **0** | **0** | （并入 263） |
| `native_decide` | 43 | **35** | 43 |

代码区 `sorry` 的目录分布：`sylva_complete` 249、`SylvaFormalization` 174、`src` 66、
`archive` 8，其余为零星；**且仓库内存在重复副本**：22,453 个 `.lean` 中 **66 个基名重复、多出 94 份**（实测 `NavierStokes.lean` ×5、`NumericalZeros.lean` ×3、`BSD.lean` ×3、`Complexity.lean` ×2 分别位于 `archive/sylva_complete/` 与 `releases/src/`），因此"全库文件数/声明数"类总量指标本身带有重复计数。

## 4. 结论如何改变

- **量级**：真实证明债约 **571 处 `sorry` + 200 处 `admit`**（而非 41,947）；
  对"从未构建成功"的核心指控**不受影响**（CI 实测 `pass=0 fail=7`、`lake build` 失败），
  但"规模"必须改写。
- **性质**：`axiom`/`opaque` 声明数实为 **0** ⇒ 此前把 263 当作"未验证假设"的说法**不成立**，
  那 263 个来自 Mathlib 依赖树。TOE-SYLVA 的问题**不是**"塞假公理"（那是 SID-F6），
  而是"占位与未构建"（SID-F7 及语法损坏）。
- 571 仍**偏高**：已观测到语法损坏把注释文本漏进代码（如
  `archive/sylva_complete/Complexity.lean:31`），修好 A 类缺陷后此数会下降。
- 对 RP-SYLVA↔SW 对照句的影响：应写"该仓库 22,453 个 `.lean` 中有 571 处代码区 `sorry`、
  200 处 `admit`，且 `lake build` 从未成功"，而非 41,947。

## 5. 采纳的规定（本次失误的制度化）

依据同日采纳的 `math-commons/formalization-assurance` 之
"counts are kernel facts — do not hand-author them"：

1. 任何进入文档/registry/发布物的计数，必须附 **provenance 四元组**：
   `{commit sha, artifact sha256, 取数方法, 范围定义}`；
2. 缺 provenance 的数字标记为 `hand-authored`，**不得出现在判决依据里**；
3. 计数必须由仓库内脚本生成（本报告对应产物
   `reports/toe-sylva-markers-dfc8b03747.json`），禁止从工作副本/临时目录顺手得出；
4. 一旦发现不可复现，按 RIA 自身的 **recompute-on-refutation** 规则：更正 + 全量重算 +
   保留错误记录，不做静默替换。

## 6. 尚待处理（需授权）

Zenodo 上已发布的 RIA 版本（v1.6–v1.8，含 DOI）正文带有 §1 的错误数字。
Zenodo 记录不可删除，标准做法是**发布带勘误说明的新版本**并保留旧版本，
concept DOI 不变。发布新版本属对外的不可逆动作，**待你明确同意后执行**。

---

## 附录 A（2026-12-10 二次更正）：`axiom` 数被我自己算成了 0

本文 §3 表格原写 `axiom` 声明 **0**，据此宣称"263 个未验证假设"的旧指控不成立。
**该结论错误，现予更正**：

- 根因：首轮复算里 `^\s*(?:private\s+|protected\s+)?axiom\s+…` 这类**行首锚定**正则
  **编译时漏了 `re.M`**，于是 `^` 只匹配整段文本的偏移 0，计数恒为 0。
- 更正后（同一 pinned commit、同一份归档、仅修正正则）：
  **`axiom` 声明 260 条，分布在 83 个文件，200 个唯一名字；`opaque` 仍为 0。**
- 具名样本（逐字来自源码）：`axiom CookLevin`、`axiom CircuitSAT_is_NPComplete`、
  `axiom yang_mills_mass_gap_axiom`、`axiom hodge_conjecture_axiom`、
  `axiom BSD_known_rank_0`、`axiom FirstFourZerosRH`、`axiom beale_kato_majda_criterion`、
  `axiom majorana_anticommutation`、`axiom ER_EPR`、`axiom BerryPhase_GaugeInvariance`。

### 因此哪些结论成立、哪些不成立

| 结论 | 状态 |
|---|---|
| `41,947 sorry`、`142,037 文件`、`26,892,120 声明` 属 Mathlib 污染，撤回 | **成立**（复算 571 / 22,453 / 648,670） |
| `axiom = 0`，故"263 未验证假设"指控撤销 | **不成立**，撤销本条；真值 260，旧数 263 在数量级上基本正确 |
| TOE-SYLVA 的核心问题是 SID-F7（占位 + 从未构建） | 成立 |
| SID-F6（无归属公理发明）**重新列入**：把 Cook-Levin、NP 完全性、Yang–Mills 质量间隙、Hodge 猜想、BSD 已知秩、RH 前四个零点等**未证或归属存疑的命题直接写成 `axiom`** | **成立，且是本次最实质的发现** |

### 制度性收获

这条错误是**由我们自己新建的 CI 复算闸门抓出来的**：`--recount` 在 runner 上失败后查日志，
发现 `axiom_decl committed=0 recomputed=260`。可见：
1. 计数结论必须**枚举样本逐字核对**，不能只信一个总数；
2. 锚定行首的正则一律显式 `re.M`，并在测试里放一个"第二行也能命中"的用例；
3. 复算与既有产物不一致时，先假设**仪器错了**，而不是先怀疑对方。

另记：GitHub 对同一 commit 生成的归档**字节随端点不同**（api `116,373,879 B / ec75fd8d…`，
codeload `116,366,940 B / 3e2e7bee…`），故可复现性锚点改为
**manifest root**（对 sorted(path, sha256(file)) 求哈希，两端一致：`d4a594af…`，26,223 个文件），
归档 digest 降级为参考信息。
