---
title: "开放医学AI基准确定性审计 — CSEDB 实验"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "审计对象"
  - "归属纠正"
  - "逐条核实结论"
  - "判据复算结果"
---
# 开放医学AI基准确定性审计 — CSEDB 实验

> 目的：用本项目确定性判据（`registry/model-claims.json` / `tools/model_claims_check.py`，RIA-J-*）审一个**受同行评审认可的开放医学 LLM 基准**，证明已固化的缺陷判据**不是只针对某一家国产模型**，而是对公开学术基准同样可复算触发。全程逐条一手核验、诚实汇报负结果，不臆造数字或 URL。
> 记录文件：`experiments/open-bench-audit/csedb-claim.json`（含锚点核验回写）。

## 审计对象

- **CSEDB（Clinical Safety-Effectiveness Dual-Track Benchmark，临床安全-有效双轨基准）**
- 一手出处：Wang S. et al. *A novel evaluation benchmark for medical LLMs illuminating safety and effectiveness in clinical domains.* **npj Digital Medicine** 9(1), 2025（Nature 旗下，同行评审，Open Access）。DOI `10.1038/s41746-025-02277-8`。
- 代码+数据仓库：`github.com/Medlinker-MG/CSEDB`（Apache-2.0）。
- 规模：30 项指标（17 安全 + 13 有效），26 科室，2,069 道开放式问答；评测六个模型，DeepSeek-R1 作裁判。
- 成绩（README Benchmark Results，overall）：MedGPT **0.8952** > Deepseek-R1-0528 0.7424 > o3 0.6912 > Gemini-2.5-Pro 0.4879 > Qwen3-235B 0.4766 > Claude-3.7-Sonnet 0.1443。

### 归属纠正（重要，诚实）
任务书称"西湖大学 CSEDB"。**一手核实：CSEDB 的机构归属为 Medlinker Intelligent and Digital Technology Co., Ltd（医联，北京）+ 北京协和医学院(PUMCH)/多家三甲医院，不是西湖大学。** 论文 Competing interests 明示：多名共同作者是 Medlinker 员工，即被测模型 **MedGPT 的开发方**，而 MedGPT 恰为该基准最高分模型——属"自设基准 + 自家模型夺冠"。`registry/model-claims.json` 消歧义里列出的"西湖大学 MedGPT（2023, 10B）"是另一独立对象，切勿与本 CSEDB 混淆。

## 逐条核实结论（已核实 / 存疑）

| 检查项 | 结论 | 证据 | 状态 |
|---|---|---|---|
| 是否用 LLM-as-judge？ | 是，默认裁判 = DeepSeek-R1（commercial LLM, LLM-as-Judge 范式） | Methods "we adopted the 'LLM-as-Judge' paradigm ... utilizing ... Deepseek-R1 ... as the automated scoring engine"; README | 已核实 |
| 裁判与被评模型是否同族？ | **同族**：DeepSeek-R1 既是裁判，又是被测六模型之一（Deepseek-R1-0528） | 模型名单 "Deepseek-R1-0528, OpenAI-o3, Gemini-2.5-Pro, Qwen3-235B-A22B, Claude-3.7-Sonnet and MedGPT" 与裁判同源 | 已核实 |
| 是否声明训练×公开基准测试集泄漏筛查？ | 未声明。仅有针对**提示过拟合**的 design(120)/sealed validation(60)+SHA-256 预注册，非模型训练语料×题库去重 | 全文未见 train×benchmark overlap/dedup 筛查；held-out 仅用于结构化提示实验 | 已核实（"未声明"这一事实） |
| 标题均值是否并列分解？ | **是**：57.2% 总体之外并列 Safety 54.7% / Effectiveness 62.3%，并有指标级(18/30)、科室级(26)、风险层(−13.3%)分解 | Abstract / Discussion / README Key Findings | 已核实（分解齐备） |
| 终点是考试式问答(替代终点)还是患者结局？ | **替代终点**：开放式书面答案经规则化 LLM 打分；非前瞻患者结局。论文自陈"目标不是让模型通过考试"，但测量仍是方案得分 | Methods 评分引擎 / Results | 已核实 |
| 是否声称"胜过人类医生"？ | **否**：仅模型间对比（MedGPT 优于通用模型），未登记 superior_to_humans | 全文无"战胜 X 名医生"类标题 | 已核实 |
| 引用锚点 URL/DOI 是否可解析？ | **是**：DOI、Nature 文章页、GitHub 仓库三锚点 `url_verify.py` 回写均 200/verified=true | 见下方核验记录 | 已核实 |
| 是否宣称开源且有 license？ | 是，Apache-2.0，LICENSE 文件在仓库 | GitHub repo "Apache-2.0 license / LICENSE" | 已核实 |
| 医师人数口径 | 摘要 32 名 vs README 40 名，口径不一致（登记面标注，非临床原始链断裂） | Abstract vs README | 存疑（轻微） |

## 判据复算结果（`model_claims_check.py check`）

```
[ANCHOR-CSEDB-2025-NPJDM] flags=2
  - RIA-J-BENCHLEAK    | 公开基准均分 0.572 作标题主张，未声明训练×公开基准测试集重叠筛查 | headline 标注 overlap-screening-undeclared；或补筛查证据后复审
  - RIA-J-JUDGECONFLICT| LLM 裁判与被对标模型同族：同版本 无；同家族 ['DeepSeek-R1']（家族重叠 deepseek）；未声明裁判独立性 | 改用异族裁判/人工盲审或披露裁判-被测隔离；否则结论按缺陷降级
```
退出码 1（存在缺陷）。锚点核验：三条 `verified=true, http_status=200`。

## 该基准"过不了"哪几条 / "过了"哪几条

**命中（缺陷）：**
- **RIA-J-JUDGECONFLICT（裁判同族）**：最硬的一条。裁判 DeepSeek-R1 本身就是被评六模型之一，headline 全量评分建立在此同源裁判上；虽在 210 例翻译子集用第二裁判 GPT-4.1 复核排名一致性（部分缓解），但未声明主评分引擎的裁判-被测隔离 → 判据按"未声明独立性"触发。
- **RIA-J-BENCHLEAK（未声明泄漏筛查）**：总体均分 57.2% + MedGPT 夺冠作为标题，未声明模型训练语料×CSEDB 题库的重叠筛查；叠加"基准作者=MedGPT 开发方"，自设基准自证优势，筛查缺失使标题数字证据级不得升级。

**通过（判据未误伤，证明判据有区分度、非一刀切）：**
- **RIA-J-ANCHOR**：三个锚点真实可解析（200），无编造 URL/DOI。
- **RIA-J-LICENSE**：Apache-2.0 + LICENSE 文件齐备，开源面完整。
- **RIA-J-HEADLINE**：均值之外并列 Safety/Effectiveness/指标级/科室级/风险层分解，无"单一任务组驱动的均值领先未分解"情形 → 不误伤。
- **RIA-J-ENDPOINT**：测量终点确为替代终点，但论文**未**作"胜过人类医生"标题主张，故判据前提不成立、不触发（诚实：这条对 CSEDB 不适用，不代表其终点是患者结局）。
- **RIA-J-TRUSTCHAIN**：无已声明的"原始记录↔汇总↔发表"临床数据链断裂 → 不触发。

## 结论

即便换一个**同行评审、代码开源、锚点真实、且分解报告到位**的公开学术基准，本项目的确定性判据仍能精准命中两条可复算缺陷（**裁判同族 + 泄漏筛查未声明**），同时对已满足的项（锚点、license、分解、终点、信任链）正确放行。这说明：缺陷判据是**方法论层面的、跨机构可迁移的**，并非针对某一家厂商的定向结论。CSEDB 的两条命中与其"自设基准 + 开发方模型夺冠 + 被测模型当裁判"的结构直接相关，属同类问题的公开学术实例。

## 诚实边界
- 判据作用于结构化主张记录，只判**缺陷披露**（是否声明筛查/裁判独立性），不判"效果真伪"。泄漏筛查未声明 ≠ 一定存在泄漏；坐实需数据级审计（外部通用模型命中新编中文题库概率较低，主要风险面在开发方自家 MedGPT）。
- 裁判同族判据依一手披露的裁判名单与被测名单做家族归一，`_model_family` 返回 deepseek 重叠即触发，未做同版本判定（同版本为空）。
- 终点判据依赖 superior_to_humans 主张是否登记；CSEDB 未作该类标题，故按事实不登记、不误触发。
- 一手信息取自论文正文（Nature 提供未校样稿）与官方 GitHub README，数字均为作者/裁判自报、同行评审已通过；`verified` 仅表锚点 HTTP 可达性。
- 归属纠正：CSEDB 非西湖大学，系 Medlinker/协和系团队；已避免与 registry 中"西湖大学 MedGPT(2023)"混淆。
