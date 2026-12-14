# 数字孪生 / 合成对照（Unlearn.AI PROCOVA）— RIA 审计结果

> 触发：B 站转载的哈佛/布莱根 **MRCT 中心** "AI Digital Twins and Synthetic Data" 系列 webinar（Part 2/4，2025-11-18，讲者 Daniele Bertolini / Unlearn.AI）。本审计用 `tools/model_claims_check.py`（确定性、零网络）+ `tools/url_verify.py`（锚点存在性）对 Unlearn/PROCOVA 的公开主张跑现有 `RIA-J-*` 判据。记录：`unlearn-procova.claim.json`。

## 1. 锚点存在性核验（C）
`url_verify.py` 就地写回，全部 HTTP 200、`verified=true`：

| 锚点 | 类型 | 状态 | verified |
|---|---|---|---|
| Unlearn blog（EMA-qualified/FDA-aligned、20–30% 对照缩减） | url | 200 | ✅ |
| arXiv:2605.12832《Digital Twins as Synthetic Controls in Single-Arm Trials》 | url | 200 | ✅ |
| DOI 10.48550/arXiv.2605.12832 | doi | 200 | ✅ |
| MRCT Center webinar 系列存档 | url | 200 | ✅ |
| 第三方方法综述（指出 EMA 仅认可协变量校正、仍需随机对照；Zenodo） | url | 200 | ✅ |

- **结论**：本记录所引锚点均真实存在，**无 RIA-J-ANCHOR 缺陷**。
- **诚实边界**：EMA CHMP 2022 认可意见、FDA 2023-02 外部对照草案、FDA 2025-01 AI 草案的**官方 URL 本轮未逐字捕获**，依本项目"共识≠真、不臆造 URL"原则**不猜测添加**，仅以文字记入 `counter_evidence`，标为待补锚（gap）。

## 2. 判据命中（A）
### 2a 原有 7 条：`flags=0`（全部不触发）
逐条说明为何不适用（非漏报，是射程之外）：

| 判据 | 结果 | 原因 |
|---|---|---|
| RIA-J-LICENSE | 不触发 | 专有、未宣称开源（`claims_open=false`） |
| RIA-J-BENCHLEAK | 不触发 | 非"公开基准均分"标题（无 `public_benchmark_avg`） |
| RIA-J-HEADLINE | 不触发 | 无官方/复算消融数字（`margin_ablation=null`）→ 记 gap，不猜测 |
| RIA-J-JUDGECONFLICT | 不触发 | 无 LLM-as-judge |
| RIA-J-ENDPOINT | 不触发 | 未主张"胜过人类医生"（`superior_to_humans=false`） |
| RIA-J-TRUSTCHAIN | 不触发 | 无已声明的"原始↔汇总↔发表"数据不一致 |
| RIA-J-ANCHOR | 不触发 | 锚点全部核验通过（见 §1） |

### 2b 新增三条判据后（本次实现并入代码）：`flags=4`
把 PROCOVA 的公开主张按新判据字段登记后，`model_claims_check.py check` 触发：

| 判据 | 结果 | 命中点 |
|---|---|---|
| RIA-J-COUNTERFACTUAL | 触发（×2 条主张） | 称"缩减/替代对照臂"但未声明对照设计（随机对照仍须保留 / 仅协变量校正） |
| RIA-J-REGSTATUS | 触发 | "EMA-qualified & FDA-aligned"未区分 final/draft/厂商自述覆盖 |
| RIA-J-MODELTRANSPARENCY | 触发 | 专有黑箱预后模型驱动有效性主张，无可复算规格/第三方核查 |

> `selftest` 共 11 项全过：`procva` 三判据全触发、`twinclean` 正面控制零误报。

## 3. 关键发现：覆盖缺口（不是"PROCOVA 没问题"）
PROCOVA 的真实诚信风险**不在现有七判据射程内**，但客观存在：
- **协变量校正被扩大为"替代/减少对照臂"**：EMA 2022 认可的是把神经网络预后分当 ANCOVA 协变量，**随机对照臂仍须保留**——省的是样本量，不是随机对照。
- **"FDA-aligned"是厂商口径**：FDA 未单独认可 PROCOVA，仅"被现有指南覆盖"（自述），与"已认可"不同。
- **草案 ≠ 定稿**：FDA 外部对照（2023-02）与 AI 药物开发（2025-01）均为**草案**；EMA 外部对照专门指南 2026 仍停留在概念文件。
- **专有不可复算 / VVUQ 未标准化**：模型黑箱、点预测而非分布、第三方无法独立重编。

→ 现有判据放行 + 上述风险未被捕捉 = **判据组对"预测模型充当对照"类主张存在系统性盲区**。

## 4. 新增判据（已并入 `model_claims_check.py` + `registry/model-claims.json`，selftest 覆盖）
延续 METHODS §4.3"闭环审计链"：把本例固化为可回归判据，新增三条：

- **RIA-J-COUNTERFACTUAL（反事实对照披露）**
  `claims_synthetic_or_twin_control ∧ ¬control_design_declared ⇒ DEFECT(downgrade)`
  凡以模型生成的反事实/数字孪生充当对照者，必须并列声明"是否保留随机对照 / 是否仅为协变量校正"；对外表述为"替代/减少对照臂"而方法学实为协变量校正（对照仍须）且未声明 → 缺陷（标题降级）。

- **RIA-J-REGSTATUS（监管状态精确化）**
  `claims_regulatory_qualified ∧ status∈{draft, self-reported-covered} ∧ ¬status_declared ⇒ DEFECT`
  声称"监管已认可/对齐"者，必须区分 **final / draft / 厂商自述"被现有指南覆盖"**；把草案或厂商口径写成"已认可"且未标注 → 缺陷。

- **RIA-J-MODELTRANSPARENCY（影响决策的模型可复算性）**
  `model_drives_regulatory_or_efficacy_claim ∧ ¬(spec_reproducible ∨ third_party_check) ⇒ UPGRADE-BLOCK(gap)`
  影响监管/有效性主张的专有模型，须提供可独立复算的规格或第三方核查路径；仅给分数不给模型 → 证据级不得升级为 machine_checked。

## 5. 诚实边界
- 判据只判"**披露 / 主张-证据一致性**"，不判"疗效真伪"。本例结论是"现有判据全放行 + 存在覆盖缺口"，**不等于** PROCOVA 无效或有害；其方法学在特定条件下（大效应、自然史清楚、客观终点）有合理价值。
- 数字（10–20% 方差、20–30% 对照缩减）均为**厂商自报**，同行评审/前瞻证据状态按 §3 逐条标注。

## 6. 可复现
```
PYTHONPATH=D:\sylva_tools\python_libs python tools/url_verify.py experiments/digital-twin-audit/unlearn-procova.claim.json
PYTHONPATH=D:\sylva_tools\python_libs python tools/model_claims_check.py check experiments/digital-twin-audit/unlearn-procova.claim.json
PYTHONPATH=D:\sylva_tools\python_libs python tools/model_claims_check.py selftest
```
