# 40 · 证明内核层（PKI）规范提案——把确定性判据从统计裁决升格为形式裁决

> 状态：**Proposal / Suspended**（依 SID §6 自指规矩：本规范自身未获独立收讫前不得按 pass 流通）。
> 载体实现：`YIMENGLAOSHI/proof-kernel-m0 @ d77ff1f`（Lean 4.37.1，可复算）。
> 上游对齐：`docs/formalization-assurance-alignment.md` 所登记的 `math-commons/formalization-assurance`
> 约定集；本提案是其中 **Verification 层**的可执行具象化，不发明新保障词汇。

## 0 结论先行

RIA 七层（CTIA/SFRA/MCIA/VCIA/VEA/SVA/FLORA）的裁决全部是**统计性**的：结论 Under Suspicion、
可翻案、依赖基线与零模型。这是正确的分工——但生态里长期缺一层处理**确定性主张**：
"rank ∂₁ = 3 吗""336 mod 10 = 0 吗""OR 在这张表上等于 RR 吗"。这类主张不需要 p 值，
需要的是内核归约。本提案设立 **PKI（Proof-Kernel Instance）层**，
把它与 SID（流程门禁，裁"断言的形状"）和 RIA 统计层（裁"效应是否胜过零"）并置为第三种裁决：**裁"数学内容是否为真"**。

## 1 层定义

- **裁决对象**：有限/可判定结构上的确定性命题——整除与计数恒等式、矩阵秩与同调、
  四格表算术一致性、组合规则的适用域。
- **裁决手段**：类型论内核（Lean 4 `decide`/`rfl` 归约）+ 声明式等式见证（基/左逆/穷举覆盖）
  + 对抗性阴性对照（篡改必拒）。
- **不是什么**：不是统计检验的替代品（效应量主张仍归 RIA 各层）；不是"形式化即真理"
  （见 §3 失效码——内核只裁已编码命题，编码忠实度归 Validation）。

### 进入判据（PKI-1 … PKI-5）

| # | 判据 | 机检方式 | 依据 |
|---|---|---|---|
| PKI-1 | **内核裁决**：判定文件 `lean`/`lake build` 退出码 0，error 计数 = 0 | 【机】构建 | FA-Verification |
| PKI-2 | **公理登记逐定理**：`#print axioms` 全部输出入库；含 `sorryAx` 或 `Lean.ofReduceBool`（native_decide）→ **拒收**；仅标准三公理 → 记为 AXIOM-DEPENDENT；**空集才可称 THEOREM 档** | 【机】审计行匹配 | FA 硬性约定④（公理计数是 kernel facts，禁止手写） |
| PKI-3 | **阴性对照 ≥1 组**：被篡改命题清单 + 预期 error 数 + 行号逐条命中；`REJECTED 数 = 预期数` 才通过 | 【机】Tamper 套件 | 本生态"自我否证"纪律（RIA 判据⑦） |
| PKI-4 | **提议者≠裁判者**：候选值的生成端与判定端必须枚举为 ≥2 种不同算法技术，且判定端不复用生成端实现 | 【机】工具链声明 + 【人】抽查 | SID 命题一（不能自证） |
| PKI-5 | **双格式交付**：裁判格式（证书/定理/对照）+ 结论与证明格式（报告体，每个数字挂回定理名，含"可声称/不可声称"节） | 【机】索引核对 | 本仓库 `reports/` 实践 |

判据映射说明：RIA 通用八判据在 PKI 层的对应——①强制基线 = 病规则对照组必须显式给出；
②匹配随机零 = "恰好通过"实例强制留档（`naive_rule_coincides` 模式）；③整数 KILL = PKI 本体
（统计层的"整数 KILL"在形式层由内核归约天然满足）；⑥证据阶梯禁跳级 = §2。

## 2 证据阶梯映射（硬边界）

```
formalized（命题已编码，未裁决）
  → pki_checked     （PKI-1/2 过：THEOREM 档或 AXIOM-DEPENDENT 档）
  → pki_verified    （+ PKI-3/4 过：对抗性与独立性达标）——本层天花板
  ⊄ externally_validated（永远不自动升）
```

- `pki_verified` 到顶是**语义**限制而非工程限制：内核裁决的是"已编码命题为真"，
  "编码=原始主张"属于 FA 的 Validation 层（informal↔formal 对读），机器无法自闭
  ——这正是 SID 命题一在证据阶梯上的投影。
- **有限实例 ≠ 一般域**：单例判定只证伪通用性、只确证声明域。测绘类判例（如 M2 六实例
  适用域表）最高声称形态是"N/N 与恒等式一致 + 差一条未形式化引理"（M2.5 立项制）。
- 与 `docs/01` 五级量表的机器映射：`pki_checked → machine_checked`、`pki_verified → numerically_reproduced`
  （均为**不高于**关系；`externally_validated` 仅当第二独立评审用独立工具链复跑整个判例包并由人签收）。

## 3 失效码（PKI-F*，与 SID-F*、FA-F* 的三方符号消歧）

| 码 | 含义 | 本生态真实案 |
|---|---|---|
| PKI-F1 | **编码失实**（wrong encoding）：定理裁的对象 ≠ 主张说的对象 | 对应 FA-F1 wrong object；由 PKI-4/PKI-5 与人工对读联防 |
| PKI-F2 | **空虚见证**：覆盖枚举为空/容差自设过宽/证书退化为恒真 | 对应 FA-F2；防线 = "合法对照必须同跑"（AppGrim `ok_control` 模式） |
| PKI-F3 | **单裁判**：两侧同算法互证冒充独立 | M0 状态即此档；M1 起以"三技术互证"修复（分数消元/内核归约/穷举见证） |
| PKI-F4 | **表示截断**：数域表示吞掉主张（Nat 减法截断负 χ、除零约定等） | 真实案：M2 的 Σ₂ 在 Nat 下 `χ = 0`（真值 −2 被截断）——已在报告 §4 如实登记 |
| PKI-F5 | **顺序耦合**：双端枚举序/词序未对齐造成假失败或假通过 | 真实案：`vecsP` LSB/MSB 错位，四面体被拒、RP² 假绿——"部分通过"掩盖的 bug 类 |

## 4 在册判例（锚点 = proof-kernel-m0 commit，复算 = `python3 tools/check.py`）

| 判例包 | 内容 | 档位 |
|---|---|---|
| M0 `lean/M0.lean` | S² Euler–Poincaré；`cycle_rank≠b₁` 反例；RP² 规则互换（𝔽₂/𝔽₃ 挠） | pki_verified（打印定理空公理集） |
| M1 `lean/M1.lean` | 声明式证书重判（基+左逆+穷举覆盖）；`rankF` 降为被测对象 | pki_verified |
| APP `lean/APP.lean` | 化学守恒量 S−R 反例；OR↔RR 域界；GRIM+舍入逃逸封死 | pki_verified |
| M2 `lean/M2.lean` | 六实例适用域测绘；χ 奇偶双留档；偏差恒等式 6/6 | pki_verified（一般化未达，标 M2.5 制） |

## 5 与 SID / RIA / FA 的分工表

| 系统 | 裁什么 | 何时用 |
|---|---|---|
| FA 约定集 | 形式化项目的保障词汇与审计格式 | 全层通用，本层逐条遵循 |
| SID（`docs/09/12/33`） | 断言**流程**门禁：不能自证/反抹除/反偷换 | 任何层（含 PKI 自身） |
| RIA 统计层（`docs/22`） | 效应主张 vs 匹配零的概率裁决 | 有噪声、有基率、有抽样 |
| **PKI（本提案）** | 已判定命题的真值裁决 | 有限/可判定对象，零噪声 |

## 6 实施路线

1. **本 PR（阶段 0）**：规范文本入册，状态 Proposal；不建 schema、不动 `validate_mapping`。
2. 阶段 1：`proof-kernel-m0` 侧产出 `pki_receipt.json`（PKI-1/2/3 的机检回执：构建退出码、
   逐定理 `#print axioms`、Tamper 行号命中表），按 `docs/02` 快照格式落 SHA-256。
3. 阶段 2：`mappings/formats.json` 增加 `proof-kernel-pki` 条目（高保真，字段一一对应 §1 判据），
   并把 `pki_checked/pki_verified` 的"不高于"规则写进 `validate_mapping` 硬边界
   （与 v2.0.0 的 `clean 不得映射 machine_checked` 同类条款）。
4. 阶段 3：`evidence_check.py` 增 `pki` 子命令消费阶段 1 回执；进 CI 门禁。
5. 符号消歧义务：本层失效码用 `PKI-F*` 前缀，与 SID §4 的 `F*`、FA hub 的 `FA-F*` 三方并存
   （`formalization-assurance-alignment.md` §2 已记录 SID/FA 撞码教训，本层不再制造第四种裸 `F`）。

## 7 不做什么（拒绝超卖）

- 不声称 PKI 能裁决科学主张本身（可判定片段之外一概不归本层）；
- 不声称空公理集 = 正确（它只意味着裁决不依赖未登记假设；编码忠实度另案）；
- 不在本提案内建 schema 与 CLI——先文本后机器，走 `docs/10` 记过的 YAML/CI 坑清单再动手。

---

*提案人：QwenWork（方法学实现）× yimeng2026（体系设计）。实现锚点 proof-kernel-m0@d77ff1f；本文件遵循仓库"只放规范与校验器，不放业务代码"边界。*
