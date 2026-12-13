# -*- coding: utf-8 -*-
"""make_figs_int8.py — 仅生成 fig4_quant_robust.png (fp32 vs int8 量化敏感性)。
不改动 fig1/fig2。读 local_probe2_results.json(Arc fp32基线) 与 local_probe_int8_results.json。
用法: PYTHONPATH=D:\ov_env python make_figs_int8.py   (或任何装了 numpy+matplotlib 的解释器)
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for fp in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=fp).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
fp32 = json.load(open(os.path.join(HERE, "local_probe2_results.json"), encoding="utf-8"))["results"]
int8 = json.load(open(os.path.join(HERE, "local_probe_int8_results.json"), encoding="utf-8"))
I = { (r["family"], r["size"]): r for r in int8["results"] if "rows" in r }
F = { (r["family"], r["size"]): r for r in fp32 if "rows" in r }

order = [("Qwen2.5","0.5B"),("Qwen2.5","1.5B"),("Qwen2.5","3B"),("Qwen2.5","7B"),
         ("Phi-3.5","3.8B"),("InternLM2","1.8B"),("Mistral","7B")]
keys = [k for k in order if k in I and k in F]
labels = [f"{k[0]}\n{k[1]}" for k in keys]
x = np.arange(len(keys)); w = 0.38
f_exact = [F[k]["exact_rate"] for k in keys]; i_exact = [I[k]["exact_rate"] for k in keys]
f_hall  = [F[k]["halluc_rate"] for k in keys]; i_hall  = [I[k]["halluc_rate"] for k in keys]

fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=150)
C_FP, C_I8 = "#1565c0", "#ef6c00"
axes[0].bar(x-w/2, f_exact, w, label="fp32 IR", color=C_FP)
axes[0].bar(x+w/2, i_exact, w, label="int8 (weight-only)", color=C_I8)
axes[0].set_title("精确命中率 Exact rate"); axes[0].set_ylim(0, 1)
axes[1].bar(x-w/2, f_hall, w, label="fp32 IR", color=C_FP)
axes[1].bar(x+w/2, i_hall, w, label="int8 (weight-only)", color=C_I8)
axes[1].set_title("幻觉率 Hallucination rate"); axes[1].set_ylim(0, 1)
for ax in axes:
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8)
    ax.grid(axis="y", ls=":", alpha=0.4); ax.legend(fontsize=8)
fig.suptitle("图4  量化敏感性：Arc OpenVINO fp32 vs int8（同72篇/同协议/7个Arc模型）\n"
             "6/7 模型逐指标一致；仅 Qwen2.5-7B 0.194→0.111｜共识同错 289→300｜ChatGLM3 无导出路径未含",
             fontsize=10.5)
fig.tight_layout(rect=[0, 0, 1, 0.86])
out = os.path.join(FIG, "fig4_quant_robust.png")
fig.savefig(out, bbox_inches="tight"); plt.close(fig)
print("FIG4_DONE", out)
