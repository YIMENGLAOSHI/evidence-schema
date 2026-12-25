---
title: "覆盖矩阵：7/7 业务仓的证据格式映射"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "矩阵"
  - "等级含义"
  - "低保真格式的硬边界"
  - "要把「低」升到「中高」，各仓需要补什么"
---
# 覆盖矩阵：7/7 业务仓的证据格式映射

规范版本：2.0.0　·　机器可读：[`mappings/formats.json`](../mappings/formats.json)　·　逐字段说明：[`docs/06-format-mapping.md`](06-format-mapping.md)

本文件回答一个问题：**`yimeng2026` 生态的 7 个业务仓，各自的证据格式有没有被本规范映射，映射到什么程度，不能据此声称什么。** 它只描述映射覆盖，不描述采用程度——截至 2026-11-27，7 个业务仓的 README 都还没有引用本仓库（见「边界」）。

## 1. 矩阵

| # | 业务仓 | 映射 `id` | 固定提交 | 读取的真实证据产物 | 映射行数 / 保真度 | 等级 | 能声称什么 | 不能声称什么（硬边界摘要） |
|---|---|---|---|---|---|---|---|---|
| 1 | `garden-ecosystem` | `garden-ecosystem-five-level` | `80aa4389c6f9ec0cf1eb8ad405dd168481baf7b0` | README 五级量表；`VerificationLevel` / `VerificationReceipt` | 6 / 5 exact、1 approximate | 高 | 五级枚举与顺序可直接采用 | `mock` 回执不得支撑真实结论 |
| 2 | `frontier-breakthrough` | `frontier-breakthrough-evidence-tier` | `c1b466efef8ef49abcd832d506606337c9237899` | `projects.json` 的 `evidenceTier` / `evidenceClass` / `status`；证据契约 | 9 / 4 exact、4 approximate、1 partial | 中高 | 来源层级与证据类别两个维度 | `evidenceTier`、`verified` 不是 `externally_validated` |
| 3 | `observer-method-gardener` | `observer-method-gardener-six-dimension` | `08c9c83007cb189459a3598a68fa2069de22e803` | README 审计索引；六维分评表 | 10 / 8 exact、2 partial | 中高 | 六维名称与 strengths / gaps 结构 | 没有分数，不得凭空补分 |
| 4 | `garden-widgets` | `garden-widgets-sha256-snapshot` | `a90b162f9ac351e25f904a693c640f009fd4684f` | law-package / validation-records 快照；law-package schema | 8 / 6 exact、2 partial | 中高 | 快照字段语义 | `payloadSha256` 必须按 JCS 重算；`validations[].level` 不是等级 |
| 5 | `PFE` | `pfe-eight-element-policy-block` | `eea60642e75a030326d67ecb93364b59907a8af5` | 八要素注释格式；`InternalStrategyEngine` | 8 / 7 exact、1 approximate | 高 | 策略块字段名与语法 | 策略块是计划，不是证明；`confidence` 不是等级 |
| 6 | `bloombloomgarden` | `bloombloomgarden-law-package` | `49c1551fd75836146631497eb61e619e448b86e1` | 8 个 law package（24 条 validations）；8 条 ProtocolEvidence；ValidationResult 表结构 | 11 / 1 exact、5 approximate、1 partial、**4 orthogonal** | **低** | `status` 可粗粒度对齐等级（最高 `numerically_reproduced`）；自评 PASS = `self_computed_example` | `DOMAIN_VALIDATED` ≠ `externally_validated`；`validations[].level` 归一化前不可映射；`verification`、`kind`、`sourceType` 规范无对应维度 |
| 7 | `TOE-SYLVA` | `toe-sylva-proof-status` | `423836ba6f0c82dfa32dc4dc3f3fb094fbd70a26` | 四级人工标签；252 个核心模块健康度；448 条公理登记；五类证据制度（0 条 `claim_id` 实例） | 15 / 4 approximate、7 partial、**4 orthogonal** | **低** | 人工标签可对齐等级但需附构建回执；公理定位可进 `sources[].locator` | `THEOREM` 是标签不是机器检查；`clean` ≠ 编译通过；`status.json` 不可按 commit 复现；只能逐模块、不能逐主张；批量模块不在读取范围 |

**覆盖度：7/7 业务仓有映射条目；其中 5 个为高/中高保真，2 个（`bloombloomgarden`、`TOE-SYLVA`）为低保真并带 `hardBoundaries` + `metadataGaps`。**

## 2. 等级含义

| 等级 | 定义 | 对矩阵中仓库的含义 |
|---|---|---|
| 高 | 字段名与语义一一对应，`exact` 占多数 | 可以直接按映射迁移字段 |
| 中高 | 维度对应，但若干字段需补哈希 / 分数 / 替代链 | 迁移时按 `note` 补字段，不得复制旧值 |
| 低 | 主要是人工标签、自由字符串或启发式分类；多条原生术语在规范里没有对应维度（`unmapped`） | **只能做粗粒度对齐**；每条等级映射都附带「需补什么」，并把「不得升为什么」写成硬边界 |

## 3. 低保真格式的硬边界（全文见 `mappings/formats.json` 的 `hardBoundaries`）

**bloombloomgarden**

1. `DOMAIN_VALIDATED` 不等于 `externally_validated`：前者只是域内验证，本仓当前没有任何第三方回执。
2. `validations[].status = PASS` 不等于 `external_attestation`：24 条全部是自评。
3. `ProtocolEvidence.level` 是来源阅读深度，不是证据强度。
4. `independentWetExperiment = false` 时（当前 8/8），任何「外部验证」表述都不成立。
5. `evidenceHistory` 没有哈希链，不是证据快照。
6. `validations[].level` 在归一化为受控词表之前不得映射到五级量表的任何一级。

**TOE-SYLVA**

1. `THEOREM` 是人工标签，不是机器检查：没有 `lake build` 回执与 `#print axioms` 输出时最高只能算 `generated`。
2. `THEOREM*` 的依赖未在框架内验证，最多算 partial。
3. `health = clean` 只说明源码里没有 `axiom` / `sorry` 字样，不说明能编译。
4. `axiom_registry.json` 的分类是启发式，`placeholder` / `definitional` 不能当作已证明。
5. `status.json` 的 `meta.repo` 是 Windows 本地路径，不是可复现的 commit 引用。
6. 全仓 0 条 `claim_id` 实例：只能逐模块映射，不能逐主张映射。
7. 批量模块（119,864 个 `SYLVA_Proven*`、21,066 个 `SYLVA_<域><编号>`）的「定理」不得经由本映射进入任何等级。

其中第 1、3、6（花园）与第 1、3（TOE）条已写成校验器规则：违反即 `validate_mapping` 失败（见 `tools/evidence_check.py` 的 `FORBIDDEN_LEVEL_UPGRADES` / `NEVER_LEVEL_SOURCES`）。

## 4. 要把「低」升到「中高」，各仓需要补什么（`metadataGaps`）

| 仓库 | 必须先补的元数据 |
|---|---|
| `bloombloomgarden` | `validations[].level` 受控词表；每条 validation 的执行者 / 时间 / 可重放命令；`human_verified` 一类的核验记录；承载 `kind` 的 `claim_kind` 维度；law package 内容哈希 |
| `TOE-SYLVA` | 实例化 `claim_id` 记录；每个核心模块落盘 `lake build` 记录与 `#print axioms` 输出；把四级标签与 F / N / C / E / P 关联；`status.json` 的 `repo` 改为 40 位 commit SHA；为 C（理论兼容）类证据定义维度 |
| 本仓库 | 为 `human_verified`、`claim_kind`、`parameter_source_type`、`static_analysis`、`axiom_classification`、`theoretical_compatibility` 决定是新增维度还是保持 `unmapped`；每次新增都要升 schema 并补负例 |

## 5. 校验方式

```bash
python3 tools/evidence_check.py map bloombloomgarden   # 列出 11 行映射 + 6 条硬边界 + 5 条缺口
python3 tools/evidence_check.py map toe-sylva          # 列出 15 行映射 + 7 条硬边界 + 5 条缺口
python3 tools/evidence_check.py selftest               # 第 10 项：7 formats covered (7/7 business repos) …
python3 -m unittest discover -s tests -v               # MappingTests：11 个用例，含 6 个负例
```

## 6. 边界

- **映射覆盖 ≠ 采用。** 7/7 指的是「每个业务仓的真实证据产物都有一条逐字段映射」；它不表示任何业务仓已经按本规范出具回执。截至 2026-11-27，7 个业务仓 README 中 `evidence-schema` 出现次数为 0。
- **映射不认证结论。** 即便高保真格式，迁移后仍受 `scope.validWithin` 与五级门槛约束。
- **固定提交会过期。** 两个低保真条目分别钉在 `bloombloomgarden@49c1551f` 与 `TOE-SYLVA@423836ba`；源仓结构变化后应刷新 `commit` 与 `readScope`，而不是沿用旧映射。
