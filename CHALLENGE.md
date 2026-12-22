# CHALLENGE — 攻击面与公开推翻条件

> 本页是本生态学术层的**可信机制替代品**：不投论文，改为公开可复算的攻击面。
> 你的胜利条件写死在这里；我们的防御记录也写死在这里。两者都可以当场验证。

## 我们相信什么（三条可攻击主张）

1. **判定链不可被静默欺骗**：`proof-kernel-m0` 的证书-预筛-裁决链会拒绝一切构造好的伪证（Tamper1–6），且全部被引定理 `#print axioms` 为空集。
2. **分诊不冤枉人**：`intake_frontier` 两批 43 条红旗经全量人工复核 0 条确认不实、0 条升格——工具宁可漏报，不可错告。
3. **阶梯不可自抬**：`evidence-schema` 校验器 + 内核定理（docs/42）使任何自产回执无法凭内部操作越过 `machine_checked`。

## 怎么打（按目标分列）

### A. 打内核（最高价值）
```bash
git clone https://github.com/YIMENGLAOSHI/proof-kernel-m0
cd proof-kernel-m0 && python tools/check.py        # 基线 ALL GREEN
```
**胜利条件**：构造一份证书，使 `check.py` 输出 `ACCEPTED`，但其结论为假（判据：结论与 `lean/` 中任一已证定理矛盾，或引入了未申报公理——`#print axioms` 可查）。把证书文件与你的 commit 提 issue。
**已知难度参考**：Tamper1–6 共 17 条谎言全部被按行号拒绝；`List.getD` 类经典公理泄漏已被预筛器捕获。

### B. 打分诊管道
```bash
git clone https://github.com/YIMENGLAOSHI/evidence-schema
python evidence-schema/tools/intake_frontier.py selftest   # 17/17
```
**胜利条件（任一）**：
- 找到一条被管道标 FLAG、经其自身协议复核为"论文真错"、而实际是工具伪因的升格案例（即 0/43 记录被打破）；
- 构造一条含**真**算术不一致（GRIM 可判类）的摘要/表格，管道跑完既不出 FLAG 也不入 layer-B。

### C. 打阶梯
**胜利条件**：构造一份 `evidence-record`，通过 `tools/evidence_check.py` 全部校验，但把 `externally_validated` 归因于纯内部操作（自引用、循环背书、或 `derivedFrom` 冒充外部锚点）。

## 当前防御账（可复核，截至 2026-12-22）

| 主张 | 证据 |
|---|---|
| 内核空公理 | `Recognition.lean` 尾部 7 条 `#print axioms`，commit `db3acd5` |
| 篡改拒绝 | Tamper1–6，17/17 REJECTED 含行号回执 |
| 分诊零冤枉 | 两批全量复核记录（FLAG_REVIEW，Zenodo `10.5281/zenodo.25511663`） |
| 阶梯防自抬 | 校验器语义门 + docs/42 反谱系清单（含"TOE 物理内容零派生"） |

## 赢了会得到什么

- 你的名字/ID 进入本仓 `ACKNOWLEDGMENTS.md` 与 `registry/incompleteness-breakpoints.json` 的**永久行**（推翻记录与断点记录同权）；
- 对应仓的修复 PR 挂你的 issue 号；
- 没有奖金——这个生态目前的全部资产就是"推翻失败记录"本身，你的胜利会直接折旧它，这是我们能给出的最诚实的对赌。

## 交战规则

- 走 issue 提交复现包（脚本+输入+预期 vs 实际），不接受纯口头主张；
- 30 天内无公开复现的"漏洞"不计入防御账；
- 我们不修指标、不删历史：失败一旦确认，进台账原文保留。
