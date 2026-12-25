---
title: "研究诚信评估（RIA）总纲"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "0 内核"
  - "1 范围与定位"
  - "2 六条审计层"
  - "3 层 × 判据 矩阵"
---
# 研究诚信评估（RIA）总纲

**Research Integrity Assessment (RIA): A Unified Falsifiable Audit Framework for Scientific & Medical Claims**

版本 **v1.1** ｜ 日期 2026-12-21 ｜ 作者 乔瀚 (yimeng2026)；方法学与实现 QwenWork
许可证 Apache-2.0（本框架代码/文档）；第三方模型/产品按各自许可证署名引用
状态 **Under Suspicion**（每条结论自带被推翻条件）

---

## 0 内核（一句话）
> **写不出"必然失败句"的主张不进 Metric 档；效应必须胜"匹配随机零"而非胜"什么都不做"；证据不跳级；每个结论自带被推翻条件。**

RIA 不训练模型、不冒充新发现，而是占住科研/医疗赛道真正稀缺的**可信评估位**：把"谁更强/是否有效/是否获批"从自报综合榜，改写成**基线锚定、匹配随机零、覆盖率与不确定度显式、可复算、可翻案**的第三方裁决。

> **框架级教训（源自 SVA #5，SPiP 实验标注大基准 n=99,616）**：当任务存在**平凡强基线**（此处为「到最近剪接位点的距离」，单独即 AUC 0.9712）时，**基准级 AUC 主要衡量基线与对照构成**（该集 95,000 条阴性为 MAF>5% 常见 SNP），而非模型所学机制（SpliceAI 0.9520 反而显著低于该基线，Δ−0.019）。故任何层的裁决都必须把**总体指标**与**按强特征分层的指标**并列给出，二者之差即该强特征贡献的上界。


## 1 范围与定位
- **做什么**：对科学/医疗主张做第三方判别力与失效边界审计，输出可复算裁决 + 证据分级。
- **不做什么**：不造更强模型；不复制权重/受限代码；不把"审计结论"冒充"科学发现"；不替代同行评审/前瞻验证/临床评价。
- **落点**：对接"健康 / 创新药 / 高端医疗器械 / 十五五 109 工程"的**证据完整性**接口。

## 2 六条审计层（同一内核，不同对象）
| 层 | 对象 | 仓 |
|---|---|---|
| **CTIA** 临床试验层 | 撤稿/正常 RCT（n=778, 11 刊） | sylva-ctia |
| **SFRA** 统计法证层 | GRIM/statcheck 确定性法证有无判别力 | sylva-sfra |
| **INTAKE** 第 0 层（前沿分诊） | 活体文献流水线：OpenAlex 摘要 + Europe PMC 全文表，三层分诊 A/B/C，红旗带 record_sha256 回执 | evidence-schema `tools/intake_frontier.py`（PR #63） |
| **MCIA** 营销主张/器械层 | 高值医疗技术"宣称"（5 例） | evidence-schema |
| **VCIA** 虚拟细胞层 | 扰动响应基础模型（CellGemma 等） | flora-vcell-audit |
| **FLORA** 引擎生死点 | 语言先验约束能否引导真折叠引擎（Boltz-2 A/B） | FLORA(archived) |
| **VEA** 变异效应层 | 变异效应预测器（ProteinGym / ClinVar） | sylva-vea |
| **SVA** 剪接变异层 | ClinVar 内含子变异 / SpliceAI·CI-SpliceAI·SQUIRLS·SPiP 基准（5 案） | sylva-sva |

## 3 层 × 判据 矩阵
| 判据（内核） | CTIA | SFRA | MCIA | VCIA | FLORA | **VEA** |
|---|---|---|---|---|---|---|
| ① 强制基线 | 元数据/期刊内 | 正常 RCT | 一手监管锚点 | mean-shift/线性 | 无约束 C0 | Site-Independent 等已发表基线 |
| ② 匹配随机零 | 期刊内置换 | 匹配随机零分布 | 越界宣称 vs 证据边界 | 泛化轴内置换 | **随机接触 C2** | assay 内置换标签 |
| ③ 显著性分层 + 整数 KILL | 分层 AUC+p | bootstrap+BH，AUC下界≤0.5→FAIL | 基率/必然失败句 | z≥1.96；hard 轴≤0→NO-SIGNAL | 配对 bootstrap+KILL | 稳健 assay 占比；榜首翻转即 OVERCLAIM |
| ④ 基率感知 PPV/NRR | π=5%→PPV≈0.10 | 低基率 PPV | 单病种≠普适 | 指标权重敏感性 | — | **π=1–2%→PPV 5.5–10.5%** |
| ⑤ 双通道 + intra≠inter | 多模型 vs 人工 | 解析↔网格+人工金标 | 产品层↔宣称层 | 自报聚合↔逐细胞重跑 | 均值↔per-seed | 官方性能表↔一手基率重算 |
| ⑥ 证据阶梯（禁跳级） | machine_checked | machine_checked+人工 | externally_validated | machine_checked | machine_checked | machine_checked |
| ⑦ 自我否证 | 全文 flag 判无判别力 | GRIM 判非判别器 | 真产品放行只抓越界 | 单种子幸运样本塌回 | C1 反不如 C2 | 拒用虚高 AUC 中位数 |
| ⑧ 指标权重敏感性 | 期刊内 vs 池化(0.98→0.70) | — | 亚组 vs 全人群 | 最难轴稳健率下降 | — | **τ=0.663，榜首翻转** |

## 4 核心四硬规则 vs 贯穿纪律（判据取舍）
- **核心四硬规则（每层必须满足，对齐 falsify.py R1–R4）**：① 强制基线、② 匹配随机零、③ 显著性分层+整数 KILL、④ 基率感知。
- **贯穿纪律（跨层通用）**：⑤ 双通道·intra≠inter、⑥ 证据阶梯禁跳级、⑦ 自我否证、⑧ 指标权重敏感性。
- 缺任一核心硬规则 → 该层裁决不成立；缺贯穿纪律 → 降级为"提示"不作"结论"。

## 5 层 × 结果（可翻案裁决）
| 层 | 核心裁决 | 证据档 | 可被推翻的点 |
|---|---|---|---|
| CTIA | 期刊内分层**弱判别**(AUC 0.672,p=0.0003)；全文 CARMA flag **无判别力** | machine_checked | 第二独立评审 |
| SFRA | **KILL=FAIL**：GRIM 是 ~84–90% 精确率**红旗生成器，非撤稿判别器** | machine_checked+人工 | 真 inter-rater κ |
| **INTAKE** | 第 0 层分诊：摘要层可判定面 ~1.1%（15/1309），EPMC 全文表为主攻面；首批 3 红旗**人工复核 3/3 为工具伪因**（精确率 0/3）→ v0.3 校准（算术对称豁免+几何容差 6→25%）→ 复跑 0 红旗。证明"红旗=待收讫请求"纪律落地，非指控器 | machine_checked | 大样本（≥1600）真实精确率、第二评审 κ |
| MCIA | **4 OVERCLAIM + 1 NOT_APPROVED/FABRICATED**（NK 回输产品未获批） | externally_validated | 逐队列分母/原文核对 |
| VCIA | **SURVIVES_WITH_FRAGILE**：32/32 点估超基线、24/32 稳健；超基线≠超同行(13/19) | machine_checked | 逐细胞重跑 + ± 语义 |
| **VEA** | 榜首=最优 **OVERCLAIM**；『90%准确』可临床判定 **OVERCLAIM_BASE_RATE**；官方临床 AUC **退化(BENCHMARK_LIMITATION)** | machine_checked | 置换零 MC + 错义特异基率 |
| FLORA | **KILL(null)**：C1 不优于匹配随机 C2（trypsin +0.02、tem1 +0.12Å，方向反） | machine_checked(已真跑) | — 已证伪 |

## 6 证据阶梯（禁跳级）
`generated → machine_checked（自报聚合+我方统计再处理）→ numerically_reproduced（逐样本/逐细胞重跑 matched-null）→ externally_validated（独立湿实验/前瞻盲对照/监管一手定性）`。
**machine_checked 永不自动跳 externally_validated。**

## 7 承重下一步（如实标注，不粉饰）
- **inter-rater 缺口**：CTIA/SFRA 现所谓"双评"实为 **intra-rater**（同一人 κ=0.933/0.641 同源）；整条链押在同一套判定上 → **最高优先 = 找第二独立评审跑真 inter-rater κ**。
- **逐细胞/逐样本重跑**：VCIA/FLORA 推 `numerically_reproduced` 需 GPU matched-null（本机无 CUDA，Kaggle 已跑 FLORA 引擎级=KILL）。
- **± 语义**：VCIA 卡片 ± 假定为 SE；若为 95%CI/SD，z 会变 → 需原始数据确认。
- **一手原文核对**：MCIA 具体数字取自公开监管报告/媒体/荟萃，逐队列分母仍需回原文钉。

## 8 合规与归属
本框架仅含审计代码/数据/文档，不含第三方模型权重或受限代码；Apache-2.0/MIT 允许署名二次开发；Arc State 等非商业代码仅引用公开数字、不集成；商标归各所有者，提及不代表背书。

## 9 复现指针
- registry 脊柱：`github.com/yimeng2026/evidence-schema`（MCIA 5 claims + docs 16–21）
- 平台/法证：`sylva-ctia`（含 `modules/mcia.py`）、`sylva-sfra`（含跨层互证）
- 第 0 层分诊：`evidence-schema` `tools/intake_frontier.py`（PR #63，selftest 12/12）+ `docs/intake-triage-protocol.md`（红旗四问终审/路由/配额）
- 细胞：`flora-vcell-audit`（`vcell_killtest.py` selftest 8/8）
- 变异效应：`github.com/yimeng2026/sylva-vea`（`vea_audit.py` / `clinvar_ppv2.py`）
- 引擎判据：`FLORA/analysis/falsify.py`（selftest：真效应 PASS / 引擎 null FAIL / 单种子拦截）
- 对外报告：MCIA Zenodo **10.5281/zenodo.24890163**；旗舰 **10.5281/zenodo.24777434**
- VEA 对外报告：Zenodo 系列 **concept DOI 10.5281/zenodo.24921972**（引用请用此号，自动指向最新版；版本史 v1.0→v1.3，全量对账数字已入 v1.3）
- **SVA 剪接变异效应审计**：10.5281/zenodo.24940148（concept 10.5281/zenodo.24940147，Report/CC-BY-4.0，2026-12-07）——五案裁决、十项主要发现（v1.1，concept DOI 不变），含深区 curated 集与 SPiP 大基准（n=99,616）上 DL vs 位置基线的分层结论。
| RIA 总纲 | 六层×判据矩阵 + 撤回声明（v1.5） | `10.5281/zenodo.24912321`（引用用 concept；v1.0→v1.5，v1.5 记录 G1 n=20 KILL(null) 与 n=6 初步 PASS 的正式撤回） |

## 10 局限
本总纲是**方法统一**，不是把各层结论互借（"共享一个词 ≠ 同一件事"）；跨域迁移的是判据与封顶规则，非结论。全部裁决 Under Suspicion，欢迎被一手证据/独立复现推翻。

> 更新（2026-12-07）：SVA 已发布 v1.1（version DOI 10.5281/zenodo.24942434，concept 10.5281/zenodo.24940147 不变），新增现审 #5 SPiP 大基准；VEA 已发布 v1.4（version DOI 10.5281/zenodo.24942211，concept 24921972 不变），其 related_identifiers 现反向关联 SVA concept。

> INTAKE 第 0 层（2026-12-21，v1.1 新增）：定位是 RIA 内核的**量产化**——"写不出必然失败句不进 Metric 档；证据不跳级"由分诊层在活体文献上持续执行。与 SFRA 的关系：SFRA 一次性审计判"GRIM 是 84–90% 精确率红旗生成器"，INTAKE 是让其常年运行并持续校准精确率的流水线；首批复核闭环（3/3 伪因→夹具化）是该判决的第一格新数据。挂账通道：`layer_b_backlog.jsonl` → RIA 专案候选清单；红旗终审模板 = 核心四硬规则（见 `docs/intake-triage-protocol.md`）。本层自身 Under Suspicion：真实精确率待大样本、外部收讫为零。

> VCIA 层进展（2026-12-08，含 n=20 复核）：CellGemma 计算路径已在 Kaggle T4×2 端到端跑通（PIPELINE_OK）。G1 基因特异性匹配零检验**最终裁决为 `G1 KILL(null)`**（n=20，有效对 20/20：Δ=-0.0303，95%CI [-0.0842, **+0.0084**]，置换单侧 p=0.2486；离散指标 2/20 vs 0/20，Fisher p=0.2436）。**此前 n=6 的「初步 PASS」予以撤回**：其为高丰度靶点存活于 token 截断的有利子集假象。同时记录度量缺陷：`max_new_tokens=512` 使 **17/20（85%）靶点对的 C1≡C2 数值全等**（`n_down` 20/20 恒为 128），故本轮读法为「配置度量下无基因特异性证据」，而非「特异性被证伪」；已预注册 G1b（`max_new_tokens≥2048` 或改用清单内秩，并规定信息对 <80% 只能判 INSUFFICIENT）。判据、翻案条件与成本/排队标定见 docs/32。
