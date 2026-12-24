# evidence-schema




> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-25 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/evidence-schema/commits/main) · **门户与治理**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

**YIMENGLAOSHI 生态 7 个业务仓证据格式的单一映射源。** 只放规范与校验器，不放业务代码。



本仓库把散落在 `garden-ecosystem`、`frontier-breakthrough`、`observer-method-gardener`、`garden-widgets`、`PFE`、`bloombloomgarden`、`TOE-SYLVA` 七个仓库里的证据格式，收敛成一套可机器校验的规范：五级科学证据量表、SHA-256 证据快照、上游登记模板、八要素策略块、六维分评，以及七套现有格式的逐字段映射表。映射覆盖 7/7 业务仓，但保真度不同：前 5 套为高／中高保真；`bloombloomgarden` 与 `TOE-SYLVA` 为**低保真**，带显式的「不可自动升级」硬边界（见 [`docs/08-coverage-matrix.md`](docs/08-coverage-matrix.md)）。映射覆盖不等于被采用：截至 2026-11-27，7 个业务仓都还没有按本规范出具回执。



## 为什么需要它



生态里的每个仓库都在用自己的语言说「这条结论有多少证据」：



- `garden-ecosystem` 有五级量表，但只写在 README 里；

- `frontier-breakthrough` 的 `evidenceTier` 是来源层级，常被误读成证据等级；

- `observer-method-gardener` 有六维分评，但没有数值锚点；

- `garden-widgets` 有 SHA-256 快照，但没声明规范化算法；

- `PFE` 有八要素策略块，但置信度混用 1–10 与 0–1；

- `bloombloomgarden` 的 law package 有 `status` 与 24 条 validations，但 `validations[].level` 用了 23 个自造名称；

- `TOE-SYLVA` 有四级人工标签与公理登记表，但全仓 0 条 `claim_id` 实例。



结果：跨仓库引用时无法判断一条记录到底能声称什么。本仓库用 JSON Schema + 零依赖 CLI 把这些边界写成**可执行约束**。



## 交付物



| # | 交付物 | 文件 |

|---|---|---|

| ① | 五级科学证据量表 JSON Schema | [`schemas/evidence-level.schema.json`](schemas/evidence-level.schema.json) · 实例 [`mappings/levels.json`](mappings/levels.json) · 说明 [`docs/01-evidence-levels.md`](docs/01-evidence-levels.md) |

| ② | SHA-256 证据快照格式 | [`schemas/evidence-snapshot.schema.json`](schemas/evidence-snapshot.schema.json) · 说明 [`docs/02-snapshot-format.md`](docs/02-snapshot-format.md) |

| ③ | UPSTREAM.md 登记模板 | [`templates/UPSTREAM.template.md`](templates/UPSTREAM.template.md) · Schema [`schemas/upstream-registry.schema.json`](schemas/upstream-registry.schema.json) · 说明 [`docs/03-upstream-registry.md`](docs/03-upstream-registry.md) |

| ④ | 八要素策略块注释规范 | [`schemas/policy-block.schema.json`](schemas/policy-block.schema.json) · 说明 [`docs/04-policy-block.md`](docs/04-policy-block.md) |

| ⑤ | 六维分评标准 | [`schemas/six-dimension-review.schema.json`](schemas/six-dimension-review.schema.json) · 说明 [`docs/05-six-dimension-review.md`](docs/05-six-dimension-review.md) |

| ⑥ | 七套现有格式的映射表（7/7 业务仓） | [`mappings/formats.json`](mappings/formats.json) · 说明 [`docs/06-format-mapping.md`](docs/06-format-mapping.md) · 覆盖矩阵 [`docs/08-coverage-matrix.md`](docs/08-coverage-matrix.md) |

| ⑦ | 零第三方依赖校验 CLI | [`tools/evidence_check.py`](tools/evidence_check.py) · 说明 [`docs/07-validator.md`](docs/07-validator.md) |

| ⑧ | 合成不完备学说 (SID) 判定/证书规范 | [`schemas/synthesis-incompleteness.schema.json`](schemas/synthesis-incompleteness.schema.json) · 说明 [`docs/09-synthesis-incompleteness.md`](docs/09-synthesis-incompleteness.md) · 门禁 [`tools/synthesis_check.py`](tools/synthesis_check.py) |

| ⑨ | 证明内核层 (PKI) 规范 **（提案，Proposal/Suspended）** | 说明 [`docs/40-pki-layer.md`](docs/40-pki-layer.md) · 实现锚点 [`proof-kernel-m0@d77ff1f`](https://github.com/YIMENGLAOSHI/proof-kernel-m0) |

| ⑩ | 归属登记表 (recognition-registry) + 校验器 | [`schemas/recognition-registry.schema.json`](schemas/recognition-registry.schema.json) · 校验 [`tools/recognition_check.py`](tools/recognition_check.py) · 规范 [`docs/41`](docs/41-sid-doctrine-v1.2-proposal.md) |



示例证据文件：[`examples/`](examples/)（2 份 `*.evidence.json`，均为 `synthetic: true` 的格式夹具；另有 1 份快照示例）。



## 五级量表



| 级别 | 含义 | 不应推断为 |

|---|---|---|

| `generated` | 产生候选 | 已验证 |

| `executed` | 工具真实运行 | 结果正确 |

| `machine_checked` | Lean、测试或确定性校验接受 | 物理真实、自然语言命题完全等价 |

| `numerically_reproduced` | 固定版本与输入下数值复现 | 全域普遍成立 |

| `externally_validated` | 有明确独立实验或评审来源 | 永久不可推翻 |



完整门槛、降级触发与不变量见 [`docs/01-evidence-levels.md`](docs/01-evidence-levels.md)。



## 快速开始



```bash

# 无需安装任何依赖

python3 tools/evidence_check.py --version



# 校验示例

python3 tools/evidence_check.py check examples/*.evidence.json



# 扫描任意仓库

python3 tools/evidence_check.py check-repo /path/to/repo



# 校验快照

python3 tools/evidence_check.py snapshot snapshots/foo.json



# 校验 UPSTREAM.md

python3 tools/evidence_check.py upstream UPSTREAM.md



# 校验策略块

python3 tools/evidence_check.py policy-block src/Example.lean



# 查看量表与映射

python3 tools/evidence_check.py levels

python3 tools/evidence_check.py map garden-ecosystem



# 内置一致性测试

python3 tools/evidence_check.py selftest

```



`selftest` 当前结果：**10/10 通过**（7 个 schema 解析与 `$ref`、五级量表实例、2 份示例、五级正/负门槛、快照哈希与篡改检测、UPSTREAM 表、策略块、六维分评、七套格式映射含 6 个「不可升级」负例）。



## 仓库结构



```text

evidence-schema/

├── README.md

├── LICENSE                 MIT

├── NOTICE.md               上游格式归属与边界

├── CHANGELOG.md

├── UPSTREAM.md             本仓库的上游登记

├── schemas/                10 个 JSON Schema

│   ├── evidence-level.schema.json

│   ├── evidence-record.schema.json

│   ├── evidence-snapshot.schema.json

│   ├── upstream-registry.schema.json

│   ├── policy-block.schema.json

│   ├── six-dimension-review.schema.json

│   ├── format-mapping.schema.json

│   ├── synthesis-incompleteness.schema.json

│   ├── model-claim.schema.json

│   └── reference-positive.schema.json

├── mappings/

│   ├── levels.json         五级量表唯一权威实例

│   └── formats.json        七套格式逐字段映射（含硬边界）

├── templates/

│   ├── UPSTREAM.template.md

│   ├── evidence-record.template.json

│   └── policy-block.template.json

├── examples/               2 份示例证据 + 1 份示例快照

├── docs/                   43 篇规范说明

├── tools/

│   └── evidence_check.py   零依赖 CLI

└── tests/

    └── test_evidence_check.py

```



## 与七套现有格式的关系



| 来源 | 采用了什么 | 没有采用什么 |

|---|---|---|

| `garden-ecosystem` | 五级枚举、顺序、「不得推断为」语义 | 代码实现、mock 回执作为真实证据 |

| `frontier-breakthrough` | `evidenceTier` / `evidenceClass` 术语 | 项目数据、研究报告、`verified` 的越级解读 |

| `observer-method-gardener` | 六维名称与「可肯定／主要缺口」结构 | 审计结论、把定性描述当分数 |

| `garden-widgets` | `payloadSha256` / `records[].sha256` 快照字段 | 快照数据、未声明规范化算法的旧哈希 |

| `PFE` | 八要素字段名与注释块语法 | Lean 证明、策略文本、置信度数值 |

| `bloombloomgarden` | `status` / `validations[].status` 的粗粒度等级对齐；`sourceType` / `kind` / `verification` 记为 `unmapped` | 把 `DOMAIN_VALIDATED` 当外部验证；把 23 个自造 `level` 强行归一 |

| `TOE-SYLVA` | 四级人工标签与五类证据的粗粒度对齐；公理定位进 `sources[].locator` | 把 `THEOREM` 标签当机器检查；把 `health: clean` 当编译通过；把批量模块的「定理」计入 |



逐字段映射与保真度见 [`docs/06-format-mapping.md`](docs/06-format-mapping.md)；哪个仓能声称什么、不能声称什么，见 [`docs/08-coverage-matrix.md`](docs/08-coverage-matrix.md)。



## 边界



- 本仓库**不认证科学结论**。`externally_validated` 仍受范围约束，且可被新证据推翻。

- **映射覆盖不等于采用。** 7/7 业务仓有条目，不代表任何业务仓已按本规范出具回执；`bloombloomgarden` 与 `TOE-SYLVA` 的条目是低保真对齐，`hardBoundaries` 里列出的升级一律不允许。

- 本仓库**不替代同行评议**。它只保证记录结构与证据边界一致。

- 示例文件均为 `synthetic: true`，其哈希只证明夹具内部一致，不证明示例中的验证真实发生过。

- 校验器是 draft 2020-12 的实用子集，不是完整实现；限制见 [`docs/07-validator.md`](docs/07-validator.md)。



## CI 与贡献约定



改 workflow / 新增 schema 前请读 [`docs/10-ci-and-yaml-gotchas.md`](docs/10-ci-and-yaml-gotchas.md)：含「step `name:` 裸冒号会让整个 Actions workflow 解析失败、表现为 0‑jobs 秒失败」等已踩坑，以及"门禁脚本单一事实源""计数断言同步""draft 2020-12""Windows CRLF 假阳性"约定。



## 判据引擎依赖

`tools/model_claims_check.py` 的 10 条**通用**判据（ANCHOR / BENCHLEAK / HEADLINE / LICENSE / ENDPOINT / COUNTERFACTUAL / REGSTATUS / MODELTRANSPARENCY / SHADOWDEF / METRICFLIP）已**委托给 [ria-lint](https://github.com/YIMENGLAOSHI/ria-lint)**（单一事实源）；本仓仅保留 2 条模型专属判据（JUDGECONFLICT / TRUSTCHAIN）与全部案例夹具/登记。ANCHOR 回查注入本仓图谱镜像。运行前安装引擎：

```
pip install "ria-lint==0.5.0"
```

可复现回执：`python3 tools/model_claims_check.py receipt <claim.json>` 输出带 `core_sha256` 的回执（含本仓图谱镜像 + bundled criteria 的 sha256，与 materials-ria-audit 同值 982bef…/c7ef6f…），`judgments_applied` 标注命中的判据（含本仓专属 JUDGECONFLICT / TRUSTCHAIN）。回执核心逻辑在 ria-lint（单一事实源）。

## 🔗 L0 锚点图谱（共享单一事实源）

`RIA-J-ANCHOR` 的回查依赖 **L0 已验证锚点图谱**。权威源在姊妹仓
[`materials-ria-audit`](https://github.com/YIMENGLAOSHI/materials-ria-audit) 的 `registry/anchors.json`
（由该仓 `tools/recheck.py` 每月复验 url/doi 并自动开 drift issue）。本仓 `registry/anchors.json`
是**派生镜像**，由 `tools/sync_anchors.py` 生成，只复制 + 记录 `source / anchors_sha256 / mirrored_at`，
**绝不手改 verified**（generate-don't-author）。两仓读同一图谱、判据语义一致，避免各存各的核验态而漂移。

```
python3 tools/sync_anchors.py            # 从权威源刷新镜像
python3 tools/sync_anchors.py --check    # 只比对 sha256；漂移则退出码 3（CI 阻断，网络不可达不阻断）
python3 tools/anchor_lookup.py --resolve <URL 或 DOI>   # 查询节点核验态
```

CI 的「Anchor mirror sync check」步骤保证：若权威图谱已变而镜像未同步，PR 会被拦下提示重跑 sync。



## 许可证



[MIT](LICENSE)。上游格式的版权归其各自作者所有；本仓库只采用格式定义与字段语义，不复制实现。详见 [NOTICE.md](NOTICE.md)。


## 🔗 关联项目

| 项目 | 关系 |
|---|---|
| [garden-fcf](https://github.com/YIMENGLAOSHI/garden-fcf) | FCF schema 来源 |
| [garden-index](https://github.com/YIMENGLAOSHI/garden-index) | 目录交叉核对 |
| [materials-ria-audit](https://github.com/YIMENGLAOSHI/materials-ria-audit) | L0 锚点图谱权威源（本仓镜像同步自此） |
| [ria-lint](https://github.com/YIMENGLAOSHI/ria-lint) · [DOI 10.5281/zenodo.25180762](https://doi.org/10.5281/zenodo.25180762) | L0 锚点图谱的只读 pip 查询工具 + 判据 lint（CLI + API） |

**完整目录**：[garden-index](https://github.com/YIMENGLAOSHI/garden-index)
| ⑪ | 前沿文献分诊管道 (intake) | [`tools/intake_frontier.py`](tools/intake_frontier.py) · 规范 [docs/41](docs/41-sid-doctrine-v1.2-proposal.md) · 复核协议 [docs/intake-triage-protocol.md](docs/intake-triage-protocol.md) |
| ⑫ | 内核派生谱系 + 公开攻击面 | [docs/42-derivation.md](docs/42-derivation.md) · 数据面 [registry/derivation-map.json](registry/derivation-map.json) · [CHALLENGE.md](CHALLENGE.md) |
| ⑬ | 衡证据多内核语言 MEL-0 + 内核盘点 | [docs/43-mel-multikernel-language.md](docs/43-mel-multikernel-language.md) · [docs/44-kernel-survey.md](docs/44-kernel-survey.md) · 数据面 [registry/kernels.json](registry/kernels.json) |
| ⑭ | 「衡」语言 v0.1 主设计（原文收录+评审注记） | [docs/45-heng-language-v0.1.md](docs/45-heng-language-v0.1.md) · 实现起点仓 [heng](https://github.com/YIMENGLAOSHI/heng) |
