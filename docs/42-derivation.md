# 42 · Derivation — 五级量表与相邻 schema 规则的内核派生谱系

> 状态：**v1.0（2026-12-22）** ｜ 数据面：`registry/derivation-map.json`（本文件的机器可读形态，二者必须同步）
> 内核锚点：`YIMENGLAOSHI/proof-kernel-m0` @ `db3acd593ce1370222397be333cb33fce1f1bc61`，文件 `lean/Recognition.lean`，全部被引定理 `#print axioms` 输出 **`[]`**（纯 core：无 mathlib、无 sorry、无 native_decide、无 `List.getD`）。
> 复现：克隆内核仓 → `python tools/check.py` → ALL GREEN。

## 0. 这份文档回答什么问题

脊柱（evidence-schema）此前是一组**工程约定**：五级阶梯、machine_checked 封顶、独立方要求、"重播不算收讫"。约定没有谱系，就等于说"我们碰巧这么定了"。本文档把这些规则逐条**接回内核定理**，让"学术层从 TOE 涌现"从叙事变成**可复算的引用边**：每条规则 → 一条空公理定理 → 一个钉死的 commit。

同时明确**反谱系**（§3）：哪些东西我们*不*声称被派生。这一节比 §2 更重要——它是这份文档自身遵守它所描述的阶梯的方式。

## 1. 诚实条款（先于一切结论）

`Recognition.lean` 文件头原文承诺：内核形式化的是**结构**——链模型、孪生世界、不可提取性——**不是哲学裁决**。"存在这样两个世界"的模型合理性是孪生论证的哲学负担；内核只保证：**一旦接受该模型，结论不可回避**。

因此下文三种关系的区分是硬性的：

| 关系 | 含义 | 不是什么 |
|---|---|---|
| `proven` | 模型内可判定，机器已验；schema 规则的**形状**由它决定 | 不是"现实为真"，是"模型内必然" |
| `motivates` | 定理确立的可能/不可能，使该政策成为**理性选择** | 不是逻辑蕴含；政策本身仍是规范性决定 |
| `convention` | 明确不派生（见 §3） | —— |

## 2. 派生表

| 规则（schema 位置） | 关系 | 内核定理（空公理） | 一句话机理 |
|---|---|---|---|
| 重播≠收讫：`numerically_reproduced` 必须新运行回执（record 门 + `ES-RECEIPT-NOT-REPLAY`） | **proven** | `Rec.tE_no_republish_repair` | 断链尾部追加任何环都修不回 `canState`；收讫的正形是 `hasReceipt`（可判定） |
| 流传统计不得作为理解级证据（R4 禁令的判定核） | **proven** | `Rec.tD_no_candidate` | 穷举有限候选函数，无一同时拟合孪生对（`by decide`） |
| 自产回执封顶 `machine_checked`（`ES-LADDER-CEILING`） | **motivates** | `Rec.tD_no_extraction`（一般形，Lawvere 对角的初等影子） | 任何投影下存在不可分辨孪生 ⇒ 无提取器；封顶是对此结构极限的政策回应 |
| 独立方必须异于签核者，人群附和不算锚点（`ES-INDEPENDENT-PARTY`） | **motivates** | `Rec.tb_aggregation` + `Rec.tb_no_knowledge` | Gettier 人群：全真+全被确证+链条绕开 ground ⇒ 集体知识为 false，任意追加 off-chain 信念仍 false |
| 归属登记表的存在理由：指称可活而涵义可死（recognition-registry / 5K 层） | **proven** | `Rec.tA_reference_outruns_content` | 构造性见证：`[false,false,false]` 保持指称、零涵义 |
| 空洞比是语料性质（R1–R3 合法），不是心灵性质（R4 禁区） | **proven** | `Rec.emptiness_cert` / `Rec.ground_cert` | 6/8 的合法读法范围在模型内钉死 |

## 3. 反谱系（明确不声称）

1. **五个级别的命名与序数拼写** = 约定。内核约束任何尊重天花板的阶梯的**形状**，不规定词汇。
2. **各业务审计（CTIA/VEA/SVA/…）结论的可靠性** = 内核范围之外。那些回执相对各自预注册判据 machine_checked，与本文件无关。
3. **TOE 的物理内容（任何物理预言）** = **未派生、不声称**。内核没有任何一条定理触碰物理主张。阶梯是证据论，不是物理。谁把本文件读成"TOE 被机器证明了"，谁就在违反本文件。

## 4. 机器面

- 记录级：`evidence-record.schema.json` 新增可选 `derivedFrom[]`（`$defs.kernelCitation`：`theoremId / sourceRepo / commitSha(40hex) / axioms[] / supports≥10字`，`additionalProperties:false`）。
- 语义门（`evidence_check.py`）：`axioms` 非空的引用必须在 `limitations` 中显式声明公理依赖（PKI-2 纪律），否则 FAIL；形状违规 FAIL。
- **引用永不构成外部验证**：`derivedFrom` 不参与 `machineCheck/reproduction/externalValidation` 的任何门——它是谱系元数据，不是证据。
- 一致性：`check` 会校验 derivation-map 每条 citation 形状；本文件与 JSON 的同步由 selftest 夹具保证（4 正 4 负）。

## 5. 这次接线改变了什么、没改变什么

**改变**：脊柱第一次有了可复算的理论血缘；"涌现"从立场声明变成一条 `git clone && python tools/check.py` 就能验的引用边；第三方审计仓可以（不强制）在回执里携带 `derivedFrom`，让规则来源透明。

**没改变**：天花板仍是天花板（引用定理不会抬升自己的级别——这正是定理本身说的）；TOE 的物理主张依旧零派生零验证；外部收讫依旧为零，直到有人跑过 §0 的复现命令并试图推翻 §2 而失败。
