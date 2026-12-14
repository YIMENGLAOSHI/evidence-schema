# Matbench 分类榜指标翻转（metric-flip）审计 — 材料线入手点 A

> 对象：`materialsproject/matbench` v0.1 **分类任务榜**的 "ROC-AUC" 指标。
> 结论：榜上标称的 "ROC-AUC" 实为 **0.5 阈值后的 balanced accuracy（硬标签）**，二者可致**排序翻转**并**系统性低估概率型提交**——即 TOE/SID 意义上的**替身指标（shadow metric）**，与 FA-F1「错对象」同构。

## 1. 主张（一手，已核验）
Matbench 官方 README 自述（并经 issue 确认）：
> "ROC-AUC scores on the `matbench_v0.1` classification leaderboards were computed on predictions **thresholded at 0.5**. They therefore **equal balanced accuracy, not true ROC-AUC**, and **understate submissions that provided probabilities**. This is fixed for future scoring; **existing leaderboard scores have not been recomputed**. See #137 and #181."

锚点存在性核验（`tools/url_verify.py`，全部 HTTP 200 / verified=true）：
| 锚点 | 状态 |
|---|---|
| github.com/materialsproject/matbench（README note） | 200 ✅ |
| …/matbench/issues/137 | 200 ✅ |
| …/matbench/issues/181 | 200 ✅ |
| matbench.materialsproject.org（榜） | 200 ✅ |

## 2. 复算演示（可回归，`matbench_metricflip_demo.py`）
构造两个分类器（6 样本 3 正 3 负，无 sklearn，AUC=Mann-Whitney）：

| 模型 | 榜上"ROC-AUC"=BA@0.5 | 真 ROC-AUC |
|---|---|---|
| A（概率型，判别完美但整体偏置在 0.5 下） | **0.500** | **1.000** |
| B（阈值友好，但有一个正样本 0.30 低于一个负样本 0.40） | 0.833 | 0.889 |

- 按榜上指标排序：**B > A**；按真 ROC-AUC 排序：**A > B** → **RANK_FLIP = True**。
- A 的概率本是完美判别（AUC=1.0），却因硬阈值被记成 0.5 → **概率型提交被低估**，与官方自述一致。

## 3. 与 TOE 资产的连接
- **VEA 指标翻转/复算范式**（docs/23–26）：headline 指标口径不符 → 本例是"标称 ROC-AUC，实为 BA"的替身指标。
- **SID-F2 前提偷渡 / FA-F1 错对象**类比：榜的"排序"这一结论只关于**替身量**（阈值 BA），不是它声称的 ROC-AUC——正如 TOE-SYLVA 结论只关于替身 `riemannZeta`。
- 判据映射：可归 **RIA-J-HEADLINE**（标题/榜指标口径未并列声明）与新增候选 **RIA-J-SHADOWDEF**（替身对象/指标）。

## 4. 影响与诚实边界
- 影响面：v0.1 三个分类任务（expt_is_metal / glass / metallicity）历史榜排序可能失真；维护者已承认、仅对未来生效、**未重算历史**。
- 边界：本 demo 证明**机制成立**（阈值 BA ≠ ROC-AUC 且可翻转排序），**非**对某具体提交重算。真实重算需拉 `matbench` 仓库里各提交的**原始概率预测文件**（榜方存了 raw predictions）逐任务重算——可作为下一步（需下载数据）。
- 这不否定 Matbench 的价值（它主动披露并修复），恰是**正面披露**的范例；审计意义在于量化"未重算历史"的遗留影响。

## 5. 下一步（可选）
1. 拉某分类任务（如 `matbench_expt_is_metal`）的提交概率，逐模型重算真 ROC-AUC vs 榜上 BA，量化排名位移（接 docs/26 复算范式，产出可回归 CSV）。
2. 把本例固化为 `registry` 的一条 metric-flip 记录 + `RIA-J-SHADOWDEF` 候选判据的 anchor_case。

## 6. 可复现
```
PYTHONPATH=D:\ov_env python experiments/materials-audit/matbench_metricflip_demo.py
PYTHONPATH=D:\ov_env python tools/url_verify.py experiments/materials-audit/matbench-metricflip.claim.json
```
