# 上游登记

本文件登记**影响本规范定义**的上游仓库、固定提交、实际读取范围与采用边界。它不是依赖清单，也不表示本仓库认可上游的科学主张。

| 项目 | 许可证 | 固定提交 | 实际读取 | 采用方式与边界 |
|---|---|---|---|---|
| [yimeng2026/garden-ecosystem](https://github.com/yimeng2026/garden-ecosystem) | MIT | 80aa4389c6f9 | README「科学证据的五个级别」；`src/garden_ecosystem/receipts.py` 的 `VerificationLevel` 与 `VerificationReceipt` | 采用五级枚举名、顺序与「不得推断为」语义；不复制代码，不继承其 mock 回执作为真实证据。 |
| [yimeng2026/frontier-breakthrough](https://github.com/yimeng2026/frontier-breakthrough) | MIT | c1b466efef8e | `contracts/frontier-evidence.schema.json`；`data/projects.json` 的 `evidenceTier`、`evidenceClass`、`status` | 采用其证据分级术语做映射；明确 `evidenceTier` 是来源层级而非证据等级；不复制项目数据与研究报告。 |
| [yimeng2026/observer-method-gardener](https://github.com/yimeng2026/observer-method-gardener) | MIT | 08c9c83007cb | `README.md`；`EMPIRICAL_CLAIM_AUDIT.md` 第四节「六维分评」 | 采用六维名称与「可肯定之处／主要缺口」结构；不复制审计结论，不把定性分评当成认证。 |
| [yimeng2026/garden-widgets](https://github.com/yimeng2026/garden-widgets) | MIT | a90b162f9ac3 | `schemas/law-package.schema.json`；`snapshots/law-packages.json`；`snapshots/validation-records.json` | 采用 `payloadSha256`、`sources[].sha256`、`records[].sha256` 快照字段；不复制快照数据，不沿用未声明规范化算法的哈希。 |
| [yimeng2026/PFE](https://github.com/yimeng2026/PFE) | MIT | eea60642e75a | `docs/qianjie-garden-pattern.md` 1.2「八要素注释格式」；`scripts/internal_strategy_engine.py` 的 `StrategyResult` | 采用八要素字段名与注释块语法；不复制 Lean 证明、策略文本或置信度数值。 |
| [yimeng2026/bloombloomgarden](https://github.com/yimeng2026/bloombloomgarden) | MIT | 49c1551fd758 | `data/law-packages/seed.json` 与 `data/law-packages/user/*.json`（8 个 law package / 24 条 validations）；`data/protocol-requests/ca-six-2026.json` 的 8 条 ProtocolEvidence；`prisma/schema.prisma` 的 ValidationResult | 采用 `status`、`validations[].status`、`ProtocolEvidence.level` 等术语做低保真映射，并写死「`DOMAIN_VALIDATED` ≠ externally_validated」等硬边界；不复制 law package 数据，不把自评 PASS 当外部验证。 |
| [yimeng2026/TOE-SYLVA](https://github.com/yimeng2026/TOE-SYLVA) | CC-BY-4.0 | 423836ba6f0c | `framework/proof_status.md` v1.2；`framework/proof_status_derived/status.json`；`framework/axiom_registry.json` v2.0；`framework/CANONICAL_SOURCES.json`；`framework/104_cnf_empirical_validation_protocol.md` | 采用四级人工标签、模块健康度与五类证据（F / N / C / E / P）的术语做低保真映射，并写死「`THEOREM` 是标签不是机器检查」「`clean` ≠ 编译通过」等硬边界；不复制 Lean 源码、公理登记数据或批量模块的「定理」计数。 |
| [YIMENGLAOSHI/genome-evolution-platform](https://github.com/YIMENGLAOSHI/genome-evolution-platform) | MIT | b0fae46289c773b7df75db68e4d838824eda5818 | `pyproject.toml`；`CITATION.cff`；`FILE_MANIFEST.json`；`SHA256SUMS.txt`；`results/**/release.json`；`.github/workflows/ci.yml`；以及 Zenodo 归档 `genome-evolution-platform-v1.0.0.zip` 的 538 个成员与逐文件 CRC 比对 | 以 **DOI 10.5281/zenodo.25556031**（Concept DOI 10.5281/zenodo.25556030）+ 上述完整 40 位提交号作为该平台的强制引用锚点：引用本平台 v1.0.0 即引此 DOI 与此提交，不接受 `latest`/`main`。仅采用其发布身份与可复现性声明的可核验部分；**未采纳**其 schema 语义、证据分级判据或门禁阈值，也不把「该平台 CI 绿」当作本仓规范成立的证据。归档完整性只主张 Zenodo 层——该平台记录的 `swh` 为空，Software Heritage 未存档，不得据此声称双重长期保存。 |

## 登记规则

1. **固定提交**：写 7–40 位十六进制提交号；不接受 `latest`、`main` 或空值。需要长期引用时使用完整 40 位。
2. **实际读取**：只写真正打开过的文件或目录，不写「整个仓库」。
3. **采用方式与边界**：必须说明采用了什么、没有采用什么；至少 10 个字符。
4. **许可证**：填写 SPDX 标识符或 `未声明`；复合许可用 `；` 分隔。
5. **机器校验**：`python3 tools/evidence_check.py upstream UPSTREAM.md`。

## 与机器可读登记的关系

本表是给人读的单一事实源；`mappings/formats.json` 保存七套格式的完整提交号、读取范围与逐字段映射。两者由 `evidence_check.py upstream --json-file` 交叉校验。
