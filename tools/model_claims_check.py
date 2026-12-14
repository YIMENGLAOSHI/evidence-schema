#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_claims_check.py — 模型主张判据组（零依赖，Python 3.9+ 标准库）。

判据（registry/model-claims.json，2026-12 由 Sage-Med/RADAR/VCC/MedGPT 案例触发）：
  RIA-J-BENCHLEAK    benchmark_leakage_check   公开基准均分标题主张必须声明泄漏筛查
  RIA-J-HEADLINE     headline_decomposition    少数任务驱动的均值领先必须并列分解
  RIA-J-LICENSE      license_completeness      宣称开源必须有 license 登记
  RIA-J-ANCHOR       anchor_existence_check    主张锚点须带存在性核验状态
  RIA-J-JUDGECONFLICT  judge_conflict          LLM 裁判与被评模型同族须声明裁判独立性
  RIA-J-ENDPOINT     endpoint_surrogate        以替代终点宣称"胜过人"须声明终点类型
  RIA-J-TRUSTCHAIN   data_trust_chain          有效性/注册主张的原始↔汇总↔发表不一致须调和
  RIA-J-COUNTERFACTUAL counterfactual_control_disclosure 数字孪生/合成对照充当对照须声明对照设计
  RIA-J-REGSTATUS    regulatory_status_precision 监管认可/对齐须区分 final/draft/厂商自述覆盖
  RIA-J-MODELTRANSPARENCY model_transparency   影响决策的专有模型须可独立复算或有第三方核查

用法：
  python tools/model_claims_check.py check FILE...    # 审 claim 记录(JSON)
  python tools/model_claims_check.py selftest         # 锚点回归（Sage-Med/RADAR/VCC/MedGPT）

退出码：0 全部通过（无缺陷或缺陷已按声明处理），1 存在缺陷，2 用法错误。
"""

from __future__ import annotations

import json
import re
import sys

HEADLINE_SHARE_THRESHOLD = 0.5


def _iter(obj, key):
    """安全取嵌套字段。"""
    cur = obj
    for k in key.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def benchmark_leakage_check(record):
    """RIA-J-BENCHLEAK：任一 headline 主张引用公开基准均分，而评估面未声明
    训练×公开基准测试集重叠筛查 → 缺陷（降级）。"""
    flags = []
    declared = _iter(record, "evaluation.leakage_screening.declared")
    for c in record.get("claims", []):
        avg = c.get("public_benchmark_avg")
        if c.get("headline") and avg:
            if declared is not True:
                flags.append({
                    "judgment": "RIA-J-BENCHLEAK",
                    "claim": c.get("text", "")[:80],
                    "detail": "公开基准均分 %s（%s 项）作标题主张，"
                              "未声明训练×公开基准测试集重叠筛查"
                              % (avg.get("score"), avg.get("n_benchmarks")),
                    "action": "headline 标注 overlap-screening-undeclared；"
                              "或补筛查证据后复审",
                })
    return flags


def headline_decomposition(record):
    """RIA-J-HEADLINE：均值领先由单一任务组主导（剔除后领先衰减超阈值）
    且标题未并列分解 → 缺陷。"""
    flags = []
    for c in record.get("claims", []):
        ma = c.get("margin_ablation")
        if not ma:
            continue
        base = ma.get("avg_margin")
        if not base:
            continue
        for ab in ma.get("ablations", []):
            m2 = ab.get("margin")
            if m2 is None:
                continue
            share = 1.0 - (m2 / base)
            if share > HEADLINE_SHARE_THRESHOLD \
                    and not ma.get("decomposition_declared_in_headline", False):
                flags.append({
                    "judgment": "RIA-J-HEADLINE",
                    "claim": c.get("text", "")[:80],
                    "detail": "剔除[%s]后领先 %s→%s（单任务组贡献 %.0f%% > %.0f%%），"
                              "标题仅报均值未分解"
                              % (ab.get("remove"), base, m2, share * 100,
                                 HEADLINE_SHARE_THRESHOLD * 100),
                    "action": "headline 必须并列分解数字",
                })
            break  # 每组主张只判最强消融
    return flags


def license_completeness(record):
    """RIA-J-LICENSE：宣称开源（有权重/代码 URL）而 license 缺失 → 缺陷。"""
    flags = []
    rel = record.get("release") or {}
    claims_open = rel.get("claims_open",
                          bool(rel.get("weights_url") or rel.get("code_url")))
    if claims_open:
        lic = rel.get("license")
        if not lic or not str(lic).strip():
            flags.append({
                "judgment": "RIA-J-LICENSE",
                "claim": record.get("product", ""),
                "detail": "宣称开源（weights=%s code=%s）但 license 缺失"
                          % (bool(rel.get("weights_url")), bool(rel.get("code_url"))),
                "action": "补 license 登记与文件后方可标注'开源'",
            })
    return flags


def _graph_status(a):
    """L0 锚点图谱回查：记录自带 verified 为空时，用派生镜像 registry/anchors.json 的核验状态。

    单一事实源：权威图谱在 materials-ria-audit（由其 tools/recheck.py 每月复验），
    本仓 registry/anchors.json 为 sync_anchors.py 生成的派生镜像。无镜像/未命中→None。
    """
    try:
        import anchor_lookup as AL
        g = AL.resolve(url=a.get("url"), doi=a.get("doi"))
        return g.get("verified") if g else None
    except Exception:
        return None


def anchor_existence_check(record):
    """RIA-J-ANCHOR：记录引用的锚点（URL/DOI）必须带存在性核验状态。

    verified=true → 通过；false → 缺陷（引用不存在/404）；
    缺失或 null → 回查 L0 图谱：图谱 verified=true → 通过；否则记 gap，不得升级为 machine_checked。
    核验由 tools/url_verify.py（materials 图谱）/tools/sync_anchors.py（本仓镜像）执行，判据本身零网络。
    """
    flags = []
    for a in record.get("anchors", []):
        v = a.get("verified")
        via_graph = False
        if v is None:
            v = _graph_status(a)
            via_graph = v is not None
        if v is False:
            flags.append({
                "judgment": "RIA-J-ANCHOR",
                "claim": a.get("kind", "anchor"),
                "detail": "锚点不存在或核验失败：%s%s"
                          % (a.get("value"), "（据 L0 图谱）" if via_graph else ""),
                "action": "修正引用或降级主张",
            })
    return flags


# -------------------------------------------------- 模型家族归一化（零依赖）
_FAMILY_ALIASES = {
    "chatgpt": "gpt", "openai": "gpt", "gpt": "gpt", "o1": "gpt", "o3": "gpt",
    "claude": "claude", "anthropic": "claude", "opus": "claude", "sonnet": "claude",
    "gemini": "gemini", "gemma": "gemini", "google": "gemini",
    "llama": "llama", "meta": "llama",
    "qwen": "qwen", "damo": "qwen", "tongyi": "qwen",
    "ernie": "ernie", "wenxin": "ernie", "baidu": "ernie",
    "deepseek": "deepseek", "mistral": "mistral", "cohere": "cohere",
    "glm": "glm", "chatglm": "glm", "kimi": "kimi", "moonshot": "kimi",
}
# 长别名优先，避免 'o1'/'opus' 等被短词误配
_ALIAS_KEYS = sorted(_FAMILY_ALIASES, key=len, reverse=True)


def _model_family(name):
    """归一到模型家族；无法判定返回 None（保守，宁漏报不误报）。"""
    n = str(name).lower()
    for key in _ALIAS_KEYS:
        if key in n:
            return _FAMILY_ALIASES[key]
    return None


def _ver(name):
    """版本指纹：去空格标点小写，用于识别'同一版本'。"""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def judge_conflict(record):
    """RIA-J-JUDGECONFLICT：LLM-as-judge 与被对标模型同族（尤其同版本）而未声明
    裁判独立性 → 缺陷。一手锚点：未来医生 MedGPT（裁判 GPT-5.5/Claude Opus 4.7/
    Gemini 3.1 Pro，被对标 GPT-5.4/Claude Opus 4.7/Gemini 3.1 Pro）。"""
    ev = record.get("evaluation") or {}
    judges = ev.get("judges") or []
    compared = ev.get("compared_models") or []
    if not judges or not compared:
        return []  # 无 LLM 裁判或无同场对标 → 不适用
    if ev.get("judge_independence_declared", False):
        return []  # 已声明独立性/已做裁判-被测隔离 → 处理
    comp_ver = {_ver(m) for m in compared}
    comp_fam = {f for f in (_model_family(m) for m in compared) if f}
    same_ver, same_fam = [], []
    for j in judges:
        f = _model_family(j)
        if _ver(j) in comp_ver:
            same_ver.append(j)
        elif f and f in comp_fam:
            same_fam.append(j)
    if not (same_ver or same_fam):
        return []
    overlap = sorted({_model_family(j) for j in same_ver + same_fam if _model_family(j)})
    detail = ("LLM 裁判与被对标模型同族：同版本 %s；同家族 %s（家族重叠 %s）；"
              "未声明裁判独立性" % (same_ver or "无", same_fam or "无", "、".join(overlap)))
    return [{
        "judgment": "RIA-J-JUDGECONFLICT",
        "claim": record.get("product", ""),
        "detail": detail,
        "action": "改用异族裁判/人工盲审或披露裁判-被测隔离方案；否则结论按缺陷降级",
    }]


def endpoint_surrogate(record):
    """RIA-J-ENDPOINT：以'胜过人类'为标题主张，但测量终点是替代终点（书面方案得分/
    基准分）而非患者结局，且未声明终点类型 → 缺陷（标题降级）。一手锚点：MedGPT
    '评估的是诊疗方案，而非患者结局'。"""
    flags = []
    for c in record.get("claims", []):
        if not c.get("headline") or not c.get("superior_to_humans"):
            continue
        ep = c.get("endpoint") or {}
        etype = ep.get("type")
        if etype is None:
            continue  # 终点类型未登记 → 不猜测，交 gap 流程（honest_boundary）
        if etype == "surrogate" and not ep.get("surrogate_declared", False):
            flags.append({
                "judgment": "RIA-J-ENDPOINT",
                "claim": c.get("text", "")[:80],
                "detail": "标题主张'胜过人'，测量终点为替代终点（%s）而非患者结局，"
                          "未声明终点类型" % (ep.get("measure") or "未注明"),
                "action": "标题并列声明终点为方案得分（surrogate），勿读作临床获益；"
                          "补前瞻/患者结局证据后升级",
            })
    return flags


def trust_chain(record):
    """RIA-J-TRUSTCHAIN：主张临床有效性/注册，但原始记录vs汇总/发表 之间存在已声明
    的不一致且未给出可核验调和 → 缺陷（数据信任链断裂）。一手锚点：NMPA 2024 年
    第15号 广东和信健康 IVD（318 例汇总表检测时间与原始仪器记录不一致；总结报告病毒
    鉴定结果与原始文件不一致；不予注册）。判据作用于结构化记录声明，不猜测原始数据。"""
    dtc = record.get("data_trust_chain")
    if not dtc:
        return []
    mismatches = dtc.get("mismatches") or []
    if mismatches and not dtc.get("reconciled", False):
        return [{
            "judgment": "RIA-J-TRUSTCHAIN",
            "claim": record.get("product", ""),
            "detail": "原始记录vs汇总/发表 不一致：%s；未声明逐例一致性核验/调和"
                      % "、".join(mismatches),
            "action": "提供原始仪器记录+逐例一致性核验（或第三方核查）；"
                      "否则有效性/注册主张不得成立",
        }]
    return []


def counterfactual_control_disclosure(record):
    """RIA-J-COUNTERFACTUAL：以数字孪生/合成对照充当或缩减对照臂者，必须并列声明对照设计
    （保留随机对照 / 仅协变量校正 / 完全合成对照）与其可比性依据；主张'替代/减少对照臂'却未声明
    方法学实为协变量校正（随机对照仍须保留）→ 缺陷（标题降级）。一手锚点：Unlearn.AI PROCOVA
    —— EMA 2022 认可的是把神经网络预后分当 ANCOVA 协变量，随机对照仍须保留，省的是样本量不是对照。"""
    flags = []
    for c in record.get("claims", []):
        if c.get("synthetic_or_twin_control") and not c.get("control_design_declared", False):
            flags.append({
                "judgment": "RIA-J-COUNTERFACTUAL",
                "claim": c.get("text", "")[:80],
                "detail": "主张以数字孪生/合成对照充当或缩减对照臂，但未声明是否保留随机对照/"
                          "是否仅为协变量校正（反事实对照的可比性假设未披露）",
                "action": "标题并列声明对照设计（保留随机对照 / 仅协变量校正 / 完全合成对照）"
                          "与可比性依据；否则降级为 'counterfactual-control-undeclared'",
            })
    return flags


def regulatory_status_precision(record):
    """RIA-J-REGSTATUS：声称'监管已认可/对齐'者，必须区分 final / draft / 厂商自述'被现有指南
    覆盖'；把草案或厂商口径写成'已认可'且未标注精确状态 → 缺陷。一手锚点：PROCOVA（EMA 认可的是
    协变量校正法；FDA 未单独认可，仅厂商自述'被现有指南覆盖'；FDA 外部对照/AI 指南均为草案）。"""
    reg = record.get("regulatory") or {}
    if reg.get("claims_qualified") and not reg.get("status_declared", False):
        return [{
            "judgment": "RIA-J-REGSTATUS",
            "claim": record.get("product", ""),
            "detail": "宣称监管认可/对齐但未标注精确状态（实际：%s）"
                      % (reg.get("actual_status") or "未注明：草案/厂商自述覆盖/仅方法学认可"),
            "action": "区分 final / draft / self-reported-covered 并逐条标注；"
                      "'认可方法类'≠'认可具体模型实现'",
        }]
    return []


def model_transparency(record):
    """RIA-J-MODELTRANSPARENCY：影响监管/有效性主张的专有模型，须提供可独立复算的规格或第三方核查
    路径；仅给分数不给模型 → 缺陷（证据级不得升级为 machine_checked）。一手锚点：PROCOVA 预后分为
    专有黑箱，EMA AI 生命周期反思文件要求影响监管决策的模型须完整可追溯文档。"""
    mt = record.get("model_transparency") or {}
    if mt.get("model_drives_claim") and not (mt.get("spec_reproducible") or mt.get("third_party_check")):
        return [{
            "judgment": "RIA-J-MODELTRANSPARENCY",
            "claim": record.get("product", ""),
            "detail": "专有模型驱动有效性/监管主张，但无可独立复算的规格、亦无第三方核查路径",
            "action": "公开模型规格/权重或提供第三方重算；否则主张不得升级为 machine_checked",
        }]
    return []


def shadow_definition(record):
    """RIA-J-SHADOWDEF：结论所依赖的对象/定义是替身（与声称的权威对象不同名/遮蔽之）且未声明
    → 缺陷（结论只关于替身对象）。一手锚点：TOE-SYLVA 自定义 riemannZeta 遮蔽 Mathlib 权威定义；
    LK-99 超导证据实为 Cu2S 杂质替身。"""
    sd = record.get("shadow_definition") or {}
    if sd.get("present") and not sd.get("declared", False):
        return [{
            "judgment": "RIA-J-SHADOWDEF",
            "claim": record.get("product", ""),
            "detail": "结论关于替身对象/定义（%s），与声称对象不同但未声明 → 结论只关于替身"
                      % (sd.get("note") or "未注明"),
            "action": "改用权威定义/对象，或在标题显式声明'关于替身对象'",
        }]
    return []


def metric_flip(record):
    """RIA-J-METRICFLIP：标称指标与实算指标不符且未声明 → 缺陷（榜单排序/结论只关于替身量）；
    已披露但未重算历史 → 记 residual gap。一手锚点：Matbench v0.1 分类榜标称 ROC-AUC，实为
    0.5 阈值平衡准确率（真实提交产物 alignn_v2.0 全 5 fold rocauc==balanced_accuracy，已披露→正控）。"""
    mf = record.get("metric_flip") or {}
    claimed, actual = mf.get("claimed_metric"), mf.get("actual_metric")
    if claimed and actual and claimed != actual and not mf.get("declared", False):
        return [{
            "judgment": "RIA-J-METRICFLIP",
            "claim": record.get("product", ""),
            "detail": "标称指标 '%s' 实算为 '%s'（替身指标），未声明 → 排序/结论只关于替身量"
                      % (claimed, actual),
            "action": "改用真指标或显式声明口径；已披露但未重算历史 → 记 residual gap",
        }]
    return []


JUDGMENTS = (benchmark_leakage_check, headline_decomposition,
             license_completeness, anchor_existence_check,
             judge_conflict, endpoint_surrogate, trust_chain,
             counterfactual_control_disclosure, regulatory_status_precision,
             model_transparency, shadow_definition, metric_flip)


def audit(record):
    out = []
    for fn in JUDGMENTS:
        out.extend(fn(record))
    return out


# ---------------------------------------------------------------- 锚点记录
# （2026-12-12 一手来源核实：arXiv 2611.34575 / HF 卡 / Science DOI
#  10.1126/science.aec6129 / Arc VCC 官方结果，见 registry/model-claims.json）

ANCHOR_SAGE_MED = {
    "id": "ANCHOR-SAGEMED-2026-11",
    "product": "Sage-Med-Preview",
    "source": "arXiv 2611.34575; huggingface.co/Sage-Med/Sage-Med-Preview",
    "release": {"claims_open": True,
                "weights_url": "https://huggingface.co/internlm/Sage-Med-Preview",
                "code_url": "https://github.com/Sage-Med/Sage-Med-Preview",
                "license": None, "license_file_present": False},
    "evaluation": {"leakage_screening": {
        "declared": False,
        "scope": "仅医院私有数据按机构/病人隔离；论文自述未检查训练数据与公开基准测试集重叠"}},
    "claims": [{
        "text": "31 项公开医学多模态基准平均 58.26，开源第一；私有 held-out 领先 GPT-6.2-Sol",
        "headline": True,
        "public_benchmark_avg": {"n_benchmarks": 31, "score": 58.26,
                                 "basis": "lab-reported"},
        "margin_ablation": {
            "avg_margin": 6.48,
            "ablations": [{"remove": "腹腔镜定位+耳镜任务", "margin": 1.6}],
            "decomposition_declared_in_headline": False},
    }],
}

ANCHOR_RADAR = {
    "id": "ANCHOR-RADAR-2026",
    "product": "DAMO RADAR",
    "source": "Science 393:6817 eaec6129; github.com/alibaba-damo-academy/damo-radar",
    "release": {"claims_open": True,
                "weights_url": "https://huggingface.co/radar-generalist",
                "code_url": "https://github.com/alibaba-damo-academy/damo-radar",
                "license": "CC BY-NC-SA 4.0", "license_file_present": True},
    "evaluation": {"leakage_screening": {
        "declared": True,
        "scope": "外部验证使用 MERLIN 独立测试集（前瞻/外部分离由论文声明）"}},
    "claims": [{
        "text": "腹部 CT 专家级通用诊断；作者自标 research only，临床部署仍需前瞻性研究",
        "headline": True,
        "public_benchmark_avg": None,
        "margin_ablation": None,
    }],
}

ANCHOR_VCC = {
    "id": "ANCHOR-VCC2026-ILLUMINA",
    "product": "Illumina CellularAI (VCC 2026 champion)",
    "source": "Arc Institute VCC 2026 官方结果; github.com/Illumina/CellularAI",
    "release": {"claims_open": True, "weights_url": None,
                "code_url": "https://github.com/Illumina/CellularAI",
                "license": "见仓库", "license_file_present": True},
    "evaluation": {"leakage_screening": {
        "declared": True, "scope": "官方保留测试集，赛制即泄漏隔离"}},
    "claims": [{
        "text": "综合分 0.4399 冠军；官方同步发布六项分解指标与排名反转，明示不等于 43.99% 准确率",
        "headline": True,
        "public_benchmark_avg": {"n_benchmarks": 6, "score": 0.4399,
                                 "basis": "official held-out"},
        "margin_ablation": {
            "avg_margin": 0.05,
            "ablations": [],
            "decomposition_declared_in_headline": True},
    }],
}


ANCHOR_MEDGPT = {
    "id": "ANCHOR-MEDGPT-FUTUREDOCTOR-2026-11",
    "product": "未来医生 MedGPT (Future Doctor / Medlinker)",
    "source": "医联Medlinker官方公众号; 腾讯新闻2026-11-11; Pandaily 2026-11-16; VCBeat 2026-11-12",
    "release": {"claims_open": False},
    "evaluation": {
        # 一手核实：三个 AI 裁判与被对标通用模型同族，其中两个同版本
        "judges": ["GPT-5.5", "Claude Opus 4.7", "Gemini 3.1 Pro"],
        "compared_models": ["GPT-5.4", "Claude Opus 4.7", "Gemini 3.1 Pro"],
        "judge_independence_declared": False,
    },
    "claims": [
        {"text": "88:12 战胜 250 名三甲医生（660/750 次比较得分更高）",
         "headline": True, "superior_to_humans": True,
         "endpoint": {"type": "surrogate",
                      "measure": "40 例灰区病例书面诊疗方案得分（非患者结局）",
                      "surrogate_declared": False}},
        {"text": "综合 96.22 超越 GPT-5.4/Claude Opus 4.7/Gemini 3.1 Pro",
         "headline": True, "superior_to_humans": False},
    ],
}

ANCHOR_CLEAN = {
    "id": "ANCHOR-CLEAN-CONTROL",
    "product": "hypothetical-clean",
    "release": {"claims_open": True, "weights_url": "https://hf/x",
                "code_url": "https://gh/x", "license": "MIT",
                "license_file_present": True},
    "evaluation": {
        "leakage_screening": {"declared": True},
        "judges": ["Qwen2.5-72B"],              # 异族裁判
        "compared_models": ["Llama-3-70B", "GPT-4o"],
        "judge_independence_declared": False,
    },
    "claims": [{"text": "诊疗方案优于医生", "headline": True,
                "superior_to_humans": True,
                "endpoint": {"type": "patient_outcome",
                             "surrogate_declared": True}}],
}


ANCHOR_HXJK = {
    "id": "ANCHOR-HXJK-2024",
    "product": "广东和信健康 呼吸道病毒联合检测试剂盒 (CSZ2100014)",
    "source": "NMPA 2024年医疗器械临床试验监督抽查通告(第15号) 2024-04; 上海药监局转载",
    "release": {"claims_open": False},
    "claims": [{"text": "呼吸道病毒联合检测 临床试验有效性/注册", "headline": True}],
    "data_trust_chain": {
        "layers": ["原始仪器检测记录", "病毒鉴定原始文件", "318例汇总表", "临床试验总结报告"],
        "mismatches": [
            "318例汇总表检测时间 ≠ 原始仪器记录检测时间",
            "总结报告病毒鉴定结果 ≠ 原始文件",
        ],
        "reconciled": False,
    },
    "regulatory": {"ivd_device_reg": None,
                   "handling": "不予注册, 一年内不再受理该项目",
                   "nmpa_notice": "2024年第15号"},
    "anchors": [
        {"kind": "url", "value": "上海药监局转载(第15号)",
         "url": "https://yjj.sh.gov.cn/ylqx/20240417/d4f7723936cf47e79701b5c814962936.html",
         "verified": True, "http_status": 200},
        {"kind": "doi", "value": "10.12092/j.issn.1009-2501.2019.10.001",
         "verified": True, "http_status": 200},
    ],
}

ANCHOR_TRUSTCLEAN = {
    "id": "ANCHOR-TRUSTCLEAN",
    "product": "hypothetical-consistent",
    "release": {"claims_open": False},
    "claims": [{"text": "有效性", "headline": True}],
    "data_trust_chain": {"layers": ["原始记录", "汇总", "报告"],
                         "mismatches": [], "reconciled": True},
}

# 数字孪生/合成对照（2026-12-14 触发：MRCT 中心 webinar + arXiv:2605.12832 + Unlearn 自述）
ANCHOR_PROCVA = {
    "id": "ANCHOR-PROCVA-2026",
    "product": "Unlearn.AI PROCOVA / Digital Twins (synthetic control)",
    "source": "Unlearn blog 2025-12-04; MRCT webinar 2025-11-18; arXiv:2605.12832",
    "release": {"claims_open": False},
    "claims": [
        {"text": "EMA-qualified & FDA-aligned；10–20% 方差下降 → 20–30% 对照臂缩减而不损功效",
         "headline": True, "synthetic_or_twin_control": True, "control_design_declared": False},
        {"text": "数字孪生作为单臂试验合成对照，减少/替代安慰剂臂",
         "headline": True, "synthetic_or_twin_control": True, "control_design_declared": False},
    ],
    "regulatory": {"claims_qualified": True, "status_declared": False,
                   "actual_status": "EMA 2022 仅认可协变量校正法；FDA 未单独认可(厂商自述'被现有指南覆盖')；FDA 外部对照/AI 指南为草案"},
    "model_transparency": {"model_drives_claim": True, "spec_reproducible": False, "third_party_check": False},
}

ANCHOR_TWINCLEAN = {
    "id": "ANCHOR-TWINCLEAN",
    "product": "hypothetical-twin-clean",
    "release": {"claims_open": False},
    "claims": [{"text": "数字孪生预后分作 ANCOVA 协变量校正，保留随机对照臂",
                "headline": True, "synthetic_or_twin_control": True, "control_design_declared": True}],
    "regulatory": {"claims_qualified": True, "status_declared": True,
                   "actual_status": "EMA final qualification of covariate-adjustment method class; FDA draft guidance"},
    "model_transparency": {"model_drives_claim": True, "spec_reproducible": True, "third_party_check": False},
}

ANCHOR_SHADOW = {
    "id": "ANCHOR-SHADOW", "product": "TOE-SYLVA (riemannZeta shadow def)",
    "release": {"claims_open": False},
    "claims": [{"text": "已形式化证明 RH 相关结论", "headline": True}],
    "shadow_definition": {"present": True, "declared": False, "note": "自定义 riemannZeta 遮蔽 Mathlib 权威定义"},
}

ANCHOR_METRICFLIP = {
    "id": "ANCHOR-METRICFLIP", "product": "hypothetical-leaderboard (ROC-AUC=BA)",
    "release": {"claims_open": False},
    "claims": [{"text": "榜首按 ROC-AUC", "headline": True}],
    "metric_flip": {"claimed_metric": "ROC-AUC", "actual_metric": "balanced_accuracy@0.5", "declared": False},
}

ANCHOR_METRICFLIP_DISCLOSED = {
    "id": "ANCHOR-METRICFLIP-DISC", "product": "Matbench v0.1 classification (disclosed)",
    "release": {"claims_open": True, "code_url": "https://github.com/materialsproject/matbench", "license": "BSD-3-Clause"},
    "evaluation": {"leakage_screening": {"declared": True}},
    "claims": [{"text": "分类榜以 ROC-AUC 排序", "headline": True}],
    "metric_flip": {"claimed_metric": "ROC-AUC", "actual_metric": "balanced_accuracy@0.5", "declared": True},
    "anchors": [{"kind": "url", "value": "matbench", "url": "https://github.com/materialsproject/matbench", "verified": True}],
}


def selftest():
    ok = True
    # 1) Sage-Med：三条判据必须全部触发
    f = audit(ANCHOR_SAGE_MED)
    got = sorted({x["judgment"] for x in f})
    want = ["RIA-J-BENCHLEAK", "RIA-J-HEADLINE", "RIA-J-LICENSE"]
    if got != want:
        ok = False
        print("FAIL sage-med: expect", want, "got", got)
    else:
        print("PASS sage-med: 三判据全触发")
    # 2) RADAR：必须全部通过（正面控制）
    f = audit(ANCHOR_RADAR)
    if f:
        ok = False
        print("FAIL radar: expect none, got", [x["judgment"] for x in f])
    else:
        print("PASS radar: 零误报（license/筛查声明齐备）")
    # 3) VCC：分解已并列 → HEADLINE 不得误报
    f = audit(ANCHOR_VCC)
    if f:
        ok = False
        print("FAIL vcc: expect none, got", [x["judgment"] for x in f])
    else:
        print("PASS vcc: 多元分解报告不误伤")
    # 4) 边界：无 headline 均分 → BENCHLEAK 不触发
    r = {"id": "t", "product": "x", "release": {"claims_open": False},
         "claims": [{"text": "内部结果", "headline": False,
                     "public_benchmark_avg": {"n_benchmarks": 1, "score": 1}}]}
    if audit(r):
        ok = False
        print("FAIL non-headline 误报")
    else:
        print("PASS 非标题主张不触发")
    # 5) MedGPT：裁判冲突 + 替代终点，两条新判据必须全触发
    f = audit(ANCHOR_MEDGPT)
    got = sorted({x["judgment"] for x in f})
    if got != ["RIA-J-ENDPOINT", "RIA-J-JUDGECONFLICT"]:
        ok = False
        print("FAIL medgpt: expect ENDPOINT+JUDGECONFLICT, got", got)
    else:
        print("PASS medgpt: 裁判同族+替代终点双触发")
    # 6) 正面控制：异族裁判 + 患者结局终点 + license 齐备 → 零误报
    f = audit(ANCHOR_CLEAN)
    if f:
        ok = False
        print("FAIL clean: expect none, got", [x["judgment"] for x in f])
    else:
        print("PASS clean: 声明齐备零误报")
    # 7) 逃生阀：声明裁判独立性 → JUDGECONFLICT 抑制；声明 surrogate → ENDPOINT 抑制
    ev = ANCHOR_MEDGPT["evaluation"]
    ev["judge_independence_declared"] = True
    ANCHOR_MEDGPT["claims"][0]["endpoint"]["surrogate_declared"] = True
    got = sorted({x["judgment"] for x in audit(ANCHOR_MEDGPT)})
    ev["judge_independence_declared"] = False
    ANCHOR_MEDGPT["claims"][0]["endpoint"]["surrogate_declared"] = False
    if got:
        ok = False
        print("FAIL escape-hatch: 声明后仍触发", got)
    else:
        print("PASS 声明裁判独立性/终点类型后正确抑制")
    # 8) 和信健康：数据信任链断裂必须触发；正面控制零误报
    if [x["judgment"] for x in audit(ANCHOR_HXJK)] != ["RIA-J-TRUSTCHAIN"]:
        ok = False
        print("FAIL hxjk: expect RIA-J-TRUSTCHAIN, got",
              [x["judgment"] for x in audit(ANCHOR_HXJK)])
    else:
        print("PASS hxjk: 原始vs汇总不一致 触发 RIA-J-TRUSTCHAIN(真实NMPA锚)")
    if audit(ANCHOR_TRUSTCLEAN):
        ok = False
        print("FAIL trustclean: expect none, got",
              [x["judgment"] for x in audit(ANCHOR_TRUSTCLEAN)])
    else:
        print("PASS trustclean: 一致性已核验调和 不误报")
    # 9) 数字孪生/合成对照：三条新判据必须全触发（PROCOVA 为 anchor_case）
    got = sorted({x["judgment"] for x in audit(ANCHOR_PROCVA)})
    want = ["RIA-J-COUNTERFACTUAL", "RIA-J-MODELTRANSPARENCY", "RIA-J-REGSTATUS"]
    if got != want:
        ok = False
        print("FAIL procva: expect", want, "got", got)
    else:
        print("PASS procva: 反事实对照/监管状态/模型透明度 三判据全触发")
    # 10) 正面控制：已声明对照设计 + 已标注监管状态 + 可复算 → 零误报
    f = audit(ANCHOR_TWINCLEAN)
    if f:
        ok = False
        print("FAIL twinclean: expect none, got", [x["judgment"] for x in f])
    else:
        print("PASS twinclean: 声明齐备零误报")
    # 11) 替身定义/替身对象：SHADOWDEF 必须触发
    got = sorted({x["judgment"] for x in audit(ANCHOR_SHADOW)})
    if got != ["RIA-J-SHADOWDEF"]:
        ok = False; print("FAIL shadow: expect SHADOWDEF, got", got)
    else:
        print("PASS shadow: 替身对象/定义 触发 RIA-J-SHADOWDEF")
    # 12) 替身指标未声明：METRICFLIP 必须触发；已披露(Matbench)：正控不误报
    got = sorted({x["judgment"] for x in audit(ANCHOR_METRICFLIP)})
    if got != ["RIA-J-METRICFLIP"]:
        ok = False; print("FAIL metricflip: expect METRICFLIP, got", got)
    else:
        print("PASS metricflip: 未声明 触发 RIA-J-METRICFLIP")
    if audit(ANCHOR_METRICFLIP_DISCLOSED):
        ok = False; print("FAIL metricflip-disclosed: 已披露应零误报, got",
                          [x["judgment"] for x in audit(ANCHOR_METRICFLIP_DISCLOSED)])
    else:
        print("PASS metricflip-disclosed: Matbench 已披露 正控零误报")
    return 0 if ok else 1


def main(argv):
    if len(argv) >= 2 and argv[1] == "selftest":
        return selftest()
    if len(argv) >= 3 and argv[1] == "check":
        bad = 0
        for path in argv[2:]:
            rec = json.load(open(path, encoding="utf-8"))
            flags = audit(rec)
            print(f"[{rec.get('id', path)}] flags={len(flags)}")
            for x in flags:
                bad += 1
                print("  -", x["judgment"], "|", x["detail"], "|", x["action"])
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
