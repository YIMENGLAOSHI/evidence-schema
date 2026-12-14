# 材料科学 × RIA/TOE：可入手的审计点（scoping memo，2026-12-14）

> 目的：把 TOE-SYLVA 已固化的方法资产，迁移到材料科学论文/GitHub 仓库上，找可复现、可回归的入手点。每条都标了**一手锚点**、**对应 TOE 资产/判据**、**工作量/价值**。锚点存在性待用 `tools/url_verify.py` 逐条核验（本 memo 先登记来源，不臆造）。

## 0. 可复用的 TOE 资产（来自 docs/36、docs/33、reports/）
- **公理/前提审计法**：计数、"同一标识符既是公理又是定理"（51 个）、**前提偷渡 SID-F2**（把答案写进假设，如 `axiom P_neq_NP` 再"证" SAT∉P）、**无归属公理发明 SID-F6**、**替身定义 FA-F1/shadow definition**（自定义 `riemannZeta` 遮蔽 Mathlib 权威定义，结论只关于替身）。
- **Mathlib 溯源比对**：某概念是"语料自造"还是"库中已有"（`reports/toe-sylva-axioms-mathlib-provenance-*.csv`）。
- **formalization-assurance 三层**：verification（有没有 sorry）≠ assumption review（假设是什么）——健康分看不见未证公理。
- **VEA 指标翻转/复算法**（docs/23–26）：headline 指标被误算/口径不符。
- **锚点存在性核验** `url_verify` + **model-claims 判据组**（含刚加的 COUNTERFACTUAL/REGSTATUS/MODELTRANSPARENCY）。

## 1. 一手目标（按性价比排序）

### ★ A. Matbench 分类榜 "ROC-AUC" 实为阈值化平衡准确率（指标完整性）
- 来源：`materialsproject/matbench` README 自述 + issue **#137 / #181**——"matbench_v0.1 分类榜的 ROC-AUC 是对 0.5 阈值后的预测算的，**等于 balanced accuracy，不是真 ROC-AUC**，低估了给出概率的提交；历史分数**未重算**"。
- 对应：**VEA 指标翻转** + **RIA-J-HEADLINE**（标题指标口径不符）；TOE 的"替身定义"类比——榜上写的是 ROC-AUC，实际度量的是另一个量（替身指标）。
- 价值/工作量：**高/低**。纯文本+可复算：拉榜上某分类任务的预测，按真 ROC-AUC vs 阈值 BA 重算，量化"低估幅度"，产出一个可回归的 metric-flip 案例（接 docs/26 的复算范式）。

### ★ B. 开物纪 Kairos Prophet「登顶 Matbench Discovery」主张（厂商自评审计）
- 来源：公众号/官网 Tech Report `kairosmaterials.com/papers/Prophet.pdf`、`github.com/kairosmaterial/prophet`、`huggingface.co/kairosmaterial/prophet`；称 CPS 0.912 居第一、"2.1 亿构型 ELEMENTA"、"OOD 能量误差降 56.6%"、"热导率误差降 62%"。
- 对应：**model-claims 记录**（像 PROCOVA 那样建一条跑 `model_claims_check.py`）→ 命中 **RIA-J-BENCHLEAK**（OOD/训练×测试重叠是否声明）、**HEADLINE**（"第一/降 X%"是否并列分解、是否单一任务驱动）、**ANCHOR**（PDF/GitHub/HF 是否可解析）、**MODELTRANSPARENCY**（权重是否真可复算）。
- 价值/工作量：**中/低**。建记录 + url_verify 三个锚点即可，产出进 registry 的又一条真实主张审计。

### ★★ C. LK-99 / Ranga Dias 室温超导（替代终点 + 前提偷渡，最贴 TOE 精神）
- 来源：LK-99 复现否定（Habamahoro 等 `Supercond. Sci. Technol. 37 045004 (2024)`，异常源于 **Cu₂S 杂质相变**、无零阻/Meissner、部分悬浮不符 Earnshaw）；Dias 两篇 **Nature 撤稿**（2020 C-S-H 撤于 2022、2023 Lu-N-H 撤于 2023）；理论侧"DFT 平坦带"支持说（ScienceDirect 2025 反证带宽过窄、不满足 flat/steep 模型）。
- 对应：
  - **RIA-J-ENDPOINT**：把"电阻骤降/部分磁悬浮"当超导证据 = **替代终点**冒充"零电阻+完全抗磁性"患者级结局。
  - **TOE 前提偷渡 SID-F2 类比**：用 DFT 平均场"平坦带"当超导证据，而超导是强关联、BCS 麦克米兰极限（常压>40K 需新理论）——**方法根本给不出该结论**，正如 TOE 把 P≠NP 写进公理再"证"。
  - **TRUSTCHAIN**：撤稿链条、原始数据 vs 主张。
- 价值/工作量：**高/中**。可写一篇"从 TOE 公理审计到材料主张审计"的桥接案例，把 **premise smuggling / shadow definition** 提炼成**跨形式化与实证科学的统一判据**。

### D. JARVIS-Leaderboard（NIST，npj Comput. Mater. 2024）——正面锚/合作面
- 来源：`pages.nist.gov/jarvis_leaderboard`、`github.com/usnistgov/jarvis_leaderboard`；每条贡献须 DOI + `run.sh` + metadata + 可选 Dockerfile。
- 对应：可作 **positive_control**（"可复现基准"该长什么样），或对已登记贡献抽样跑 `run.sh` 复算，做"榜方自述可复现 vs 实测"核验。
- 价值/工作量：**中/中**。

### E. GNoME「38 万稳定晶体」等发现型主张
- 来源：Google DeepMind GNoME（Nature 2023）。"stable"是模型预测还是 DFT 确认、凸包判据口径 → **HEADLINE/ANCHOR**。
- 价值/工作量：**中/中**。

## 2. 统一贡献点（把 TOE 方法外推为通用判据）
TOE 的教训"结论只关于替身对象/答案写进前提"在材料里同样成立（替身指标、替身定义、方法越权）。建议把 SID 的 **F1 替身对象 / F2 前提偷渡** 正式落为通用 `RIA-J-SHADOWDEF`、`RIA-J-PREMISE`，既审 Lean 语料，又审材料榜单/超导主张——一条判据跨两个学科，正是 METHODS §4.3"闭环审计链"的下一步。

## 3. 建议先做
1. **A（Matbench 指标翻转）**：最快、最硬、可复算、直接复用 VEA 范式——先出这个。
2. 顺带 **B（Prophet 建记录跑判据）**，把 C 作为桥接案例文档。
> 全程只读 + url_verify + 本地复算，不合并任何外部 PR、不改他人仓库。
