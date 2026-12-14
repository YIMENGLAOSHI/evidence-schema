# -*- coding: utf-8 -*-
"""matbench_metricflip_demo.py — 复现 Matbench 分类榜"ROC-AUC 实为 0.5 阈值平衡准确率"的替身指标效应。
证明: 同一批提交, 用 阈值BA(=榜上'ROC-AUC') 与 真ROC-AUC 排序会翻转, 且概率型提交被低估。
无 sklearn 依赖(自实现 AUC=Mann-Whitney, BA=平衡准确率)。"""
import numpy as np

def balanced_acc_at_half(y, p):
    y = np.asarray(y); hard = (np.asarray(p) >= 0.5).astype(int)
    pos = y == 1; neg = y == 0
    sens = hard[pos].mean() if pos.sum() else float("nan")
    spec = (1 - hard[neg]).mean() if neg.sum() else float("nan")
    return (sens + spec) / 2

def roc_auc(y, p):
    y = np.asarray(y); p = np.asarray(p, dtype=float)
    pos = p[y == 1]; neg = p[y == 0]
    # Mann-Whitney U with tie=0.5
    wins = 0.0
    for a in pos:
        wins += np.sum(a > neg) + 0.5 * np.sum(a == neg)
    return wins / (len(pos) * len(neg))

# 两个分类器: A=概率型(判别完美但整体偏置在0.5以下), B=阈值友好但排序稍差
y = [1, 1, 1, 0, 0, 0]
A = [0.20, 0.15, 0.10, 0.05, 0.04, 0.03]   # 每个正样本都>每个负样本 => 真AUC=1.0; 但全<0.5 => 阈值BA=0.5
B = [0.80, 0.30, 0.70, 0.40, 0.10, 0.20]   # 阈值BA 高, 但有一个正(0.30)低于一个负(0.40) => 真AUC<1

rows = []
for name, p in [("A(prob-providing)", A), ("B(hard-label-ish)", B)]:
    rows.append((name, balanced_acc_at_half(y, p), roc_auc(y, p)))

print("model                 BA@0.5(=榜上'ROC-AUC')   true_ROC-AUC")
for n, ba, auc in rows:
    print(f"{n:20s}   {ba:.3f}                  {auc:.3f}")

rank_ba  = sorted(rows, key=lambda r: -r[1])
rank_auc = sorted(rows, key=lambda r: -r[2])
print("\n按 阈值BA 排序(现状):", [r[0] for r in rank_ba])
print("按 真ROC-AUC 排序(应为):", [r[0] for r in rank_auc])
print("RANK_FLIP:", [r[0] for r in rank_ba] != [r[0] for r in rank_auc])
print("UNDERSTATE_A(prob型被低估):",
      rows[0][1] < rows[0][2] - 1e-9)  # A 的 BA(0.5) 远低于其真 AUC(1.0)
