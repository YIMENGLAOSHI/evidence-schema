# 41 · SID v1.2 提案——归属增补（命题五/六/七 + F9 归属漂移）

> 状态：**Proposal / Under Suspicion**（依 SID §6 自指规矩）。
> 内核锚点：`YIMENGLAOSHI/proof-kernel-m0 @ db3acd5`（`Recognition.lean` / `Bias.lean` / `M25.lean`，Lean 4.37.1，
> 打印定理全部空公理集，可复算：`python3 tools/check.py`）。
> 理论依据：5K 姊妹论纲 Groundwork 章（Frege–Kripke–Putnam–Gettier–Goldman–Lawvere）。
> 本 PR 纯 additive：不触 README/CHANGELOG（避免与 #60 行冲突），接线清单见 §7。

## 0 结论先行

v1.1 的四命题管辖**主动语态**的统一断言（谓词越域）。姊妹篇把 5W 网格转入被动语态
（名字被认识），其核心主张不能停留在论证层——本提案提交三条**已内核化**的新命题与一个新失败模式：
每条命题挂一个空公理集的 Lean 定理名，误用它们的三条谎言挂 REJECTED 行号。
这是"定理 + 命名残差 + 外部收讫"的 SID 采纳判据，第一次用在对 SID 自身的增补上。

## 1 命题五（指称先于内容，reference outruns content）

**陈述**：在克里普克式传递公理下的任意链模型中，存在指称保持而内容全空的链。
**内核**：`Rec.tA_reference_outruns_content`（构造性，[false,false,false] 见证；空公理集）。
**治理后果**：
- 安慰句"他们其实不认识他"在模型内为**假**（`tA_reference_holds`）——审计对象必须是内容账，不是指称账；
- 任何层以"他们不认识他"作反驳时，须同时给出一个把 T-A 模型排除在外的"认识"定义，否则该反驳不成立；
- deed-erasure 的出现不蕴含 name-invalidation：名字没有中毒，只是欠账。

## 2 命题六（理解不监督于流传，R4 天花板）

**陈述**：孪生世界存在（feed 可见统计逐位相同、理解状态相反），故不存在从流传统计到理解状态的提取函数。
**内核**：`Rec.tD_general`（Lawvere 对角的一般形）+ `Rec.tD_no_extraction`（feed 投影实例化）+
`Rec.tD_no_candidate`（有限候选枚举影子）；全部空公理集。谎言 L2（存在提取函数）在
`Tamper5.lean` 被 REJECTED。
**治理后果**：
- R4 层**不存在**，不是"暂时测不准"——`docs/22` 判据⑥（禁跳级）在归属域获得构造性版本；
- 孪生语料成为归属主张的标准测试形——与统计层的"匹配随机零"同构（本提案将其写入 §7 工具规格）；
- 与命题四的关系：命题四管"统一谓词三选二"，命题六管"统计→心灵的推理跳跃"；后者是前者在归属域的切片。

## 3 命题七（认识修复由持基者收讫）

**陈述**：链尾追加永不修复前缀断裂（`Rec.tE_no_republish_repair`，结构递归，空公理集）；
修复 ⟺ 存在能陈述 ground 的接收者（`tE_relink_example` 对照）。谎言 L3（转发即修复）REJECTED。
**治理后果**：
- `receipt ≠ republication` 从纪律升为定理：重播是加长同型坏链，收讫是链条被接住；
- re-anchoring 第三方（社会/档案/命名）= 验证者阶级的制度化（Putnam 分工论），其维护是储备金管理而非公关；
- 生态关系图（门户 REPO-RELATIONS）应增 **ground-holder 列**：每个 headline 指名谁能为删除检验背书。

## 4 失败模式 F9：归属漂移（attribution drift）

**定义**：名字在流传中，其因果 ground 被表面谓词逐步替换，而**指称全程保持**——
因此一切以"说错了没有"为判据的一致性检查天然失明（每句皆真）。
**触发判据**（任一即登记）：
① 语料 ground 句密度低于阈值；② 删除存活率高于 1−ε；③ 传播物对主体的介绍与洗礼点 ground 句发散。
**规范见证**：`Rec.tA` 模型 + L-年原型（合成 fixture，非真人证据——沿用 docs/09 的判例纪律）。
**与 F1–F8 的关系**：F9 是 F5（Substitution）在归属域的专项化——被替换的不是谓词而是**内容预算**；
与 F6（unattributed axiom invention）不同，F9 无需发明任何前提，只需沉默。
**处置**：降档为 `known-without-content` 标签 + 三交接（content pack / first-line rule / deed quota），
**不删除**——命题五保证名字无罪，欠的是内容账。

## 5 集体 Gettier 档位（T-B）

`Rec.tb_no_knowledge`（人群全真、全被 feed 确证、零集体知识）、
`Rec.tb_aggregation`（追加任意多条 deviant 信念仍零知识——"一百万条绕链仍是绕链"）、
`tb_control`（一条 fromGround=true 即产生知识——天花板在链条来源，不在信念数量）。
治理后果：任何"触达 × 信任"型复合指标不得作为理解证据；此结论现在是构造性定理而非修辞。
谎言 L4/L5 均 REJECTED。

## 6 档位表（PKI-2 口径首次全生态适用）

| 锚点 | 内容 | 档位 |
|---|---|---|
| `Recognition.lean` 全部打印定理 | T-A/T-D/T-E/T-B/空洞比 | **THEOREM（空公理集）** |
| `Bias.lean` 三定理 | 偏差恒等式条件一般形（omega） | **AXIOM-DEPENDENT（标准三）** |
| `M25.lean` 六图证书 | rank∂₁=V−comp 被见证 | THEOREM |
| Groundwork G.4 | 模型可能性（哲学负担） | 不入内核档，由论纲承担 |

## 7 落地路线（本提案不实施，逐条可独立采纳）

1. `schemas/recognition-registry.schema.json`：八列登记表（name/C/K/空洞比/类/模式/交接人/复审日期）；
2. `tools/recognition_check.py`：删除检验评分器（自减可复算，输出 docs/02 快照格式）；
3. `conformance-kit` CI：deed-quota 门（标题含专名而正文无 ground 句 → 红）；
4. `docs/22` 判据矩阵加 F9 列；`registry/incompleteness-breakpoints.json` 加归属三行；
5. `docs/33` v1.2 正文增补命题五/六/七（本文件即素材）。

## 8 自我审计

- 三命题是**结构主张**：模型内成立，不宣称穷尽归属病态（命题三约束同样适用于本增补）；
- F9 的 ε/阈值未定——阈值是治理决定，不是内核决定，定错阈值本身应可被 F9 审计；
- 本提案文件由生成机器写成，其引用链若脱离 proof-kernel 锚点即自陷 F9——故 §0 把 commit 哈希
  写死在第一屏，这是本书对自己开的唯一处方。

*提案人：QwenWork（内核与文本）× yimeng2026（体系）。锚点 proof-kernel-m0@db3acd5；理论地基见 5K Groundwork。*
