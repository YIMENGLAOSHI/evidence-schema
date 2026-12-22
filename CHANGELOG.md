## [Unreleased] — 「衡」v0.1 主设计入库 + 实现起点（docs/45）

### Added

- `docs/45-heng-language-v0.1.md`：设计者原文逐字收录（v0.1 评审草案，2026-11-27——此为该设计首次入库，此前全账户 0 命中）+ 评审注记（与 docs/43 的主从关系、两维证据↔五级阶梯映射、§10 空缺的六条风险补全建议、实现进度指针）。
- `registry/kernels.json` +`agda-backend`（衡 §4.4 第二内核；本机未装，状态如实 not-installed-locally）。

### Notes

- 实现起点独立仓 `YIMENGLAOSHI/heng`：研究单元(research-unit/v0) → 受限核心规范化（双风格归一后比对指纹）→ Lean 后端真实编译（4.37.1，rc=0）→ Agda 生成+NOT_VERIFIED → attack 反例 → 两维证据记录。selftest 7/7；三演示单元覆盖 验证/反驳/显式拒绝 三态。

## [Unreleased] — MEL-0 设计 + 内核盘点（docs/43/44）

### Added

- `docs/43-mel-multikernel-language.md`：衡证据驱动多内核研究语言 v0.1——声明式 claim 文件、六类 sort 路由、格上 verdict 融合（冲突不投票→Suspended）、天花板为类型级不变量（内核聚合不转正，tb_aggregation 的语言学后果）。全账户检索证实该设计此前 0 命中，本文是第一份正式定义。
- `docs/44-kernel-survey.md`：RIA/Lean 之外 8 类验证×仿真内核盘点（FloatSpec/KeYmaera X/Storm/TLA+/Dafny/SymbiYosys/Rocq 数值栈/Dedukti），adopt/evaluate/defer/skip 决策列；关键联网核实：FloatSpec v0.7.0（Flocq→Lean4，无 sorry）、Rocq Platform 9.x、TUM zonotope→proof-certificate 双核管线、keymaerax agent REST。
- `registry/kernels.json`：内核注册表机器面（含 required_kernels_per_sort / conflictPolicy / absencePolicy / budgetRequired）。

## [Unreleased] — 内核派生谱系（补丁①②③）

### Added

- `kernelCitation`（evidence-level `$defs`）+ record/level 两处可选 `derivedFrom[]`：定理ID/仓/40位commit/公理集逐字回显/supports 说明，`additionalProperties:false`。
- 校验器语义门：`axioms` 非空的引用必须在 `limitations` 声明公理依赖（PKI-2），否则 FAIL；selftest +4 夹具（2正2负）。
- `registry/derivation-map.json`：6 条规则→空公理定理引用边（proven/motivates 二分）+ 3 条反谱系声明（含"TOE 物理内容零派生"）。
- `docs/42-derivation.md`：派生谱系正文（诚实条款前置）。
- `CHALLENGE.md`：公开攻击面——打内核/打分诊/打阶梯三条胜利条件 + 当前防御账 + 推翻者进台账永久行。

### Fixed

- README ⑪ 行 `tools/intake_frontier.py` 反引号被 tab 吞掉的损坏残留。

## [Unreleased] — intake v0.6

### Fixed

- 行合计红旗的表结构伪阳（第二批 EPMC 624 篇 / 2724 表 / 40 红旗全量复核结论）：`adjudicate_rowsum`
  护栏——标签须以 total 开头、剔除 `Total (n = …)` 样本量声明、尾列带小数即统计列、落在/低于分量范围
  判均值/其他统计量行。40 条原始红旗回放后仅 3 条幸存（疑漏列/可重叠类别），0 条升格。
  5 条真实复核案例固化为 selftest 夹具（12/12 → **17/17**）。

## [Unreleased] — docs/41 §7 落地第一批（recognition 三件）

### Added

- `schemas/recognition-registry.schema.json`：八列归属登记表（append-only；r4_disclaimer 常量为类型级 R4 禁令；ground『none announced』强制 mode≠none 等条件规则）。
- `tools/recognition_check.py`：零依赖校验器 + 删除检验评分器（输出 docs/02 风格回执），selftest 11/11。
- `registry/incompleteness-breakpoints.json`：归属三行 BP-AT-lyear-archetype / BP-AT-r4-ceiling / BP-AT-self-rows（含 F9 自指行，Suspended）。
- README 交付物表新增 ⑩（recognition registry，配套 conformance-kit deed-quota PR）。

## [Unreleased] — intake v0.5

### Added

- Layer B `judgment_debt`：`layer_b_backlog.jsonl`（b_claims 计数 + record_sha256），作为 RIA 专案候选清单，按主张密度降序消费。
- `docs/intake-triage-protocol.md`：红旗四问终审模板（对齐 RIA 核心四硬规则）、处置路由（TOOL_ARTIFACT 必入 selftest 夹具 / KILL 移交对应 RIA 层）、周配额与 ledger 不可变式。

### Fixed

- OpenAlex 持续拉取触发 IP 级 403（实跑观测）：`_get` 对 403 直接抛出，`run_openalex` 见 403 熔断整段而非原地退避烧时间；配 done.json 断点续跑。EPMC 全文层升为主攻入口。
- `run_epmc` v0.5 backlog 写盘位置修复（此前误入 early-return 分支）。

## [Unreleased] — 前沿文献分诊管道（intake）

### Added

- `tools/intake_frontier.py`：零依赖三层分诊管道（A 可判定→机器裁 GRIM/百分比算术/比值 CI 几何中点/点估计∈CI/表格行合计；B 统计主张→RIA 挂账；C 不可判定→仅登记）。数据源 OpenAlex（CC0）+ Europe PMC OA 全文表。selftest 10/10（现 12/12，见 v0.5 上方条目）；红旗 level 封顶 machine_checked，r4_disclaimer 逐字常量。
- 首批实测（batch1）：OpenAlex 800 篇，摘要层可抽取率 ~1%、0 红旗——证实可判定内容主要在全文表格，非摘要；据此 EPMC 全文模式为主战场。

## [Unreleased] — PKI 提案（仅规范文本）

### Added

- `docs/40-pki-layer.md`：证明内核层（PKI）规范提案——确定性判据的形式裁决层，判据 PKI-1…5（内核裁决/公理逐定理登记/阴性对照/提议者≠裁判者/双格式交付）、证据阶梯映射（`pki_checked/pki_verified`，天花板 `numerically_reproduced`）、失效码 `PKI-F1…F5`（含三方 F 码消歧）、在册判例锚点 `proof-kernel-m0@d77ff1f`。状态 **Proposal/Suspended**（依 SID §6 自指规矩）；不建 schema、不改校验器。
- README 交付物表新增 ⑨（标注提案态）。

## v1.x 2026-12-12 — model-claims 判据组（模型主张审计）
- registry/model-claims.json：三条 Tier-1 判据（RIA-J-BENCHLEAK / RIA-J-HEADLINE / RIA-J-LICENSE），触发案例为 Sage-Med-Preview / DAMO RADAR / VCC 2026（一手来源核实）
- schemas/model-claim.schema.json + tools/model_claims_check.py（零依赖，selftest 锚点回归）
- tools/claim_extract.py：双本地模型（Qwen2.5-1.5B-Instruct / DeepSeek-R1-Distill-Qwen-1.5B）共识提取层；实测暴露小模型 URL 幻觉 → needs_review 机制必要性实证
- tests/test_model_claims_check.py：6 项回归（含阈值边界与正面控制零误报）
# Changelog

本文件遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [SemVer](https://semver.org/lang/zh-CN/)。

## [2.0.0] - 2026-11-27

### Changed

- **`schemas/format-mapping.schema.json` 升为 2.0.0 并去掉对格式数量的硬编码**：`mappingId` 不再是常量 `five-formats`（改为 kebab-case 模式，当前值 `ecosystem-formats`），`formats` 不再有 `maxItems: 5` / `minItems: 5`（改为 `minItems: 1` + `uniqueItems`），`id` 不再是 5 个值的枚举（改为模式匹配，唯一性由校验器检查）。新增来源格式不再需要改 schema。
- **映射表扩为 7 套（7/7 业务仓）**：原有 5 条映射逐字不变；新增 `bloombloomgarden-law-package`（`bloombloomgarden@49c1551f`，11 行）与 `toe-sylva-proof-status`（`TOE-SYLVA@423836ba`，15 行），均为低保真并声明 `hardBoundaries` 与 `metadataGaps`。
- `validate_mapping` 新增机器强制的「不可自动升级」规则：`DOMAIN_VALIDATED` / `DEMONSTRATED` / `THEOREM` / `health: clean` / `evidenceTier` / `status: verified` 不得映射为 `externally_validated`（`clean` 亦不得为 `machine_checked` / `numerically_reproduced`）；`validations[].level` 等自由字符串永远不得作为 `evidence_level` 来源；`exact` 等级映射只允许同名枚举；`id` 与 `repo` 不得重复；含 `unmapped` 行的格式必须声明 `hardBoundaries` 与 `metadataGaps`。
- `tools/evidence_check.py` 版本号 1.0.0 → 2.0.0（`evidence-record` 的 `schemaVersion` 仍为 1.0.0）；`map` 命令现在同时打印硬边界与元数据缺口。
- README 首段与 GitHub description 不再宣称未兑现的「全生态」：改为「7 个业务仓证据格式的单一映射源，覆盖 7/7，其中 2 个低保真」，并明确「映射覆盖 ≠ 采用」。
- `docs/06-format-mapping.md` 更新为七套格式、规范版本 2.0.0，并新增 §8 / §9 两节低保真映射说明。

### Added

- `docs/08-coverage-matrix.md`：7/7 覆盖矩阵（固定提交、读取的真实产物、保真度、能／不能声称什么、硬边界、待补元数据、校验命令）。
- `mappings/formats.json` 的新可选字段 `hardBoundaries` / `metadataGaps`，以及新的映射目标类型 `unmapped`（必须配 `fidelity: orthogonal`）。
- `selftest` 第 10 项扩展为「7 formats covered (7/7 business repos)」并加入 3 个负例；单元测试从 20 个增至 31 个（`MappingTests` 11 个，含 6 个负例；新增 `map` CLI 用例）。
- `UPSTREAM.md` 与 `NOTICE.md` 登记 `bloombloomgarden`（MIT）与 `TOE-SYLVA`（CC BY 4.0，仅采用格式定义与字段语义）。

## [1.0.0] - 2026-11-27

### Added

- 五级科学证据量表：`schemas/evidence-level.schema.json` 与唯一权威实例 `mappings/levels.json`。
- 证据记录 Schema：`schemas/evidence-record.schema.json`，把五级门槛写成 `if/then`，并校验机器回执哈希、外部验证独立性与撤销链。
- SHA-256 证据快照：`schemas/evidence-snapshot.schema.json`，定义 JCS 规范化、`payloadSha256`、`records[].sha256` 与 `supersedes` 替代链。
- 上游登记模板：`templates/UPSTREAM.template.md`、`schemas/upstream-registry.schema.json` 与 Markdown 表格校验。
- 八要素策略块规范：`schemas/policy-block.schema.json` 与 Lean/Python 注释块解析。
- 六维分评标准：`schemas/six-dimension-review.schema.json`，含 0–4 锚点与判定一致性规则。
- 五套现有格式的映射表：`mappings/formats.json` 与 `docs/06-format-mapping.md`。
- 零第三方依赖校验 CLI：`tools/evidence_check.py`，支持 `check`、`check-repo`、`check-github`、`snapshot`、`upstream`、`policy-block`、`levels`、`map`、`selftest`。
- 两份示例证据文件（`examples/`）与 10 项内置自检。
