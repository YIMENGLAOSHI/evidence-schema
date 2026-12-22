#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""intake_frontier.py —— 前沿文献大规模分诊管道（零依赖，三层）。

Layer A（可判定 → 机器裁）：GRIM（M·n mod 10^k == 0）、百分比算术、
  比值 CI 几何中点、点估计∈CI、表格行合计。
Layer B（统计主张）：p 值/效应量句计数 → RIA 层挂账。
Layer C（不可判定）：仅登记元数据。

数据源：OpenAlex（CC0 元数据+摘要倒排）、Europe PMC OA 全文表。
纪律：红旗=待收讫的核查请求，不是造假判定；level 封顶 machine_checked。

用法::
    python tools/intake_frontier.py selftest  # v0.5
    python tools/intake_frontier.py run --queries q.txt --max 400 --out intake/
    python tools/intake_frontier.py epmc --query "circulating tumor DNA" --max 60 --out intake/
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# v0.4: mailto 中的 + 按 RFC 百分号编码，避免被解析为空格/触发 abuse-prevention 401
UA = {"User-Agent": "Mozilla/5.0 (intake-frontier/0.5; mailto:286619465%2BYIMENGLAOSHI@users.noreply.github.com)"}
R4 = "flag is a triage request, not a verdict of misconduct"


def _get(url, timeout=45, tries=4):
    # v0.4: 429/401/5xx 是节流信号，长退避（20s 起）；其余错误短退避。
    # v0.5: 403 单独抛出——OpenAlex 把本机 IP 打进持续限流时靠 sleep 无解，
    #        调用方应据此触发全局冷却/切换数据源，而不是原地重试烧时间。
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # noqa: PERF203
            last = e
            if e.code == 403:
                raise  # 硬限流：交调用方决策
            if e.code in (401, 429, 500, 502, 503, 504):
                ra = e.headers.get("Retry-After") if e.headers else None
                try:
                    wait = int(ra) if ra else 20 + 20 * i
                except ValueError:
                    wait = 20 + 20 * i
                time.sleep(min(wait, 120) + 0.0)
            else:
                time.sleep(3 + 4 * i)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 + 4 * i)
    raise RuntimeError(str(last)[:120])


def _get_text(url, timeout=20, tries=2):
    # v0.5: 短超时 + 一次重试，避免网络抖动时逐篇卡 60s
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(str(last)[:120])


def _sha(s):
    return hashlib.sha256(s.encode("utf-8") if isinstance(s, str) else s).hexdigest()


def abstract_from_inv(inv):
    if not inv:
        return ""
    pos = [(i, w) for w, idxs in inv.items() for i in idxs]
    pos.sort()
    return " ".join(w for _, w in pos)


# ---------------- Layer A 检查（纯函数，可自测） ----------------
def check_grim(mean_str, n):
    """mean 报 k 位小数（M=mean·10^k）：sum=mean·n 为整数 ⇔ M·n ≡ 0 (mod 10^k)。"""
    if "." not in mean_str:
        return True
    k = len(mean_str.split(".")[1])
    M = int(mean_str.replace(".", ""))
    return (M * n) % (10 ** k) == 0


def check_pct(p, a, b):
    return b != 0 and abs(float(p) - 100.0 * a / b) <= 0.5 + 1e-9


def check_ratio_ci(point, lo, hi, rel=0.25):
    # v0.3（首批 3 红旗人工复核后校准）：
    #  1) 算术中点已贴合点估计 → 这是差值/算术 CI，比值判据不适用，直接放行；
    #  2) 小事件数精确 CI 天然不对称，几何容差从 6% 放宽到 25%。
    if lo <= 0 or hi <= 0 or point <= 0:
        return True
    arith = (lo + hi) / 2.0
    if abs(arith - point) / point <= 0.02:
        return True
    return abs(math.sqrt(lo * hi) - point) / point <= rel


def point_in_ci(pt, lo, hi):
    return lo - 1e-9 <= pt <= hi + 1e-9


def check_rowsum(parts, total, tol=1):
    return abs(sum(parts) - total) <= tol


def adjudicate_rowsum(label, vals, tot):
    """v0.6（据首批 40 红旗复核校准的护栏，见 FLAG_REVIEW 第二轮）：
    "total" 关键词命中 ≠ 可加行。SKIP=表结构伪阳；FLAG=加总后仍不自洽。
    校准数据：40 原始红旗 → SKIP 25 + 复核保留 12(GRIM 4+行级 8) → 本护栏后
    行级仅 3 条幸存（列缺失/可重叠类别），0 条升格。"""
    lab = (label or "").strip().lower()
    if not lab.startswith("total"):
        return "SKIP", ""                      # "total" 是变量名一部分（Total Cholesterol…）
    if re.match(r"total\s*\(?\s*n\s*=", lab):
        return "SKIP", ""                      # "Total (n = 15)" 是样本量声明，非行合计
    if any(abs(v - round(v)) > 1e-9 for v in list(vals) + [tot]):
        return "SKIP", ""                      # 尾列带小数 = 统计列（p 值/均值），不是计数
    s, mx, mn = sum(vals), max(vals), min(vals)
    if mn <= tot <= mx or tot < mn:
        return "SKIP", ""                      # 落在分量范围/低于分量 = 均值或其他统计量行
    if abs(s - tot) <= 1:
        return "PASS", ""
    why = ("total 大于分项和（疑漏列/重复）" if tot > s + 1
           else "total 与分项和不一致（疑可重叠类别计数）")
    return "FLAG", why


# ---------------- 文本模式 ----------------
PCT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%\s*\(\s*(\d+)\s*/\s*(\d+)\s*\)")
RATIO_RE = re.compile(
    r"\b(?:OR|RR|HR|aOR|aRR|aHR)\b[^0-9()]{0,14}"
    r"(\d+(?:\.\d+)?)\s*[\(\[]\s*(?:95\s*%?\s*CI[,:]?\s*)?(\d+(?:\.\d+)?)\s*(?:to|[-–—])\s*(\d+(?:\.\d+)?)\s*[\)\]]",
    re.I,
)
GRIM_RE = re.compile(
    r"(\d+\.\d+)\s*(?:years?|months?|kg|cm|mm|g\b|score)?\s*[,;(]{1,2}\s*"
    r"(?:SD|std\.?|standard deviation)?\s*[:=]?\s*[\d.]+[^0-9]{0,14}n\s*=\s*(\d+)", re.I)


def scan_text(text, wid, doi, out, where="abstract"):
    flags = ok = 0

    def emit(check, reported, why):
        out.append({"work": wid, "doi": doi, "check": check, "reported": reported[:60],
                    "status": "FLAG", "why": why, "where": where, "level": "machine_checked",
                    "r4_disclaimer": R4})

    for m in GRIM_RE.finditer(text):
        if check_grim(m.group(1), int(m.group(2))):
            ok += 1
        else:
            flags += 1
            emit("grim", m.group(0), "mean·n 不落在报出精度的整数格点")
    for m in PCT_RE.finditer(text):
        if check_pct(float(m.group(1)), int(m.group(2)), int(m.group(3))):
            ok += 1
        else:
            flags += 1
            emit("pct-arith", m.group(0), "p% 与 a/b 差超舍入容差")
    for m in RATIO_RE.finditer(text):
        pt, lo, hi = (float(m.group(i)) for i in (1, 2, 3))
        if not point_in_ci(pt, lo, hi):
            flags += 1
            emit("ratio-ci", m.group(0), "点估计不在区间内")
        elif not check_ratio_ci(pt, lo, hi):
            flags += 1
            emit("ratio-ci", m.group(0), "CI 双中点（算术/几何）均偏离点估计>25%")
        else:
            ok += 1
    return flags, ok


def count_b(text):
    return len(re.findall(r"p\s*[<>=]\s*0?\.\d+", text))


# ---------------- OpenAlex ----------------
def run_openalex(queries, max_per_q, outdir):
    os.makedirs(outdir, exist_ok=True)
    ledger = os.path.join(outdir, "layer_a_ledger.jsonl")
    stats = {"works": 0, "with_abstract": 0, "extractable": 0, "checks_ok": 0,
             "flags": 0, "layer_b_only": 0, "layer_c": 0}
    flags_all = []
    backlog = []  # v0.5: Layer B 主张 → RIA 挂账（judgment debt）行
    with open(ledger, "w", encoding="utf-8") as lh:
        for q in queries:
            # v0.4: cursor 翻页在 sustained 拉取时不稳定（meta.next_cursor 时有时无、
            # 偶发 401），改为 page 翻页（官方支持至 10k）+ DOI 去重。
            page, got, seen = 1, 0, set()
            blocked = False  # v0.5: 403 = IP 级限流，别在其余 query 上原地烧退避
            while got < max_per_q and not blocked:
                url = ("https://api.openalex.org/works?filter=from_publication_date:2026-06-01,type:article"
                       "&search=" + urllib.parse.quote(q) + "&per-page=200&page=" + str(page)
                       + "&select=doi,id,title,abstract_inverted_index"
                       + "&mailto=286619465%2BYIMENGLAOSHI%40users.noreply.github.com")
                try:
                    j = _get(url)
                except urllib.error.HTTPError as e:  # noqa: BLE001
                    if e.code == 403:
                        print("  [net] IP blocked (403), aborting stage")
                        blocked = True
                        break
                    print("  [net] stop page:", str(e)[:70])
                    break
                except Exception as e:  # noqa: BLE001
                    print("  [net] stop page:", str(e)[:70])
                    break
                time.sleep(2.5)  # v0.4: 页间限速，避开 sustained-burst 401
                if not j.get("results"):
                    break
                for w in j.get("results", []):
                    if got >= max_per_q:
                        break
                    doi = (w.get("doi") or "").replace("https://doi.org/", "")
                    if doi and doi in seen:  # v0.4: page 翻页偶发跨页重复
                        continue
                    seen.add(doi)
                    got += 1
                    stats["works"] += 1
                    ab = abstract_from_inv(w.get("abstract_inverted_index"))
                    wid = _sha((doi or w.get("id", "")) + (w.get("title") or ""))[:12]
                    if not ab:
                        stats["layer_c"] += 1
                        continue
                    stats["with_abstract"] += 1
                    rows = []
                    f, ok = scan_text(ab, wid, doi, rows)
                    bh = count_b(ab)
                    if f or ok:
                        stats["extractable"] += 1
                    elif bh:
                        stats["layer_b_only"] += 1
                        backlog.append({"doi": doi, "work": wid, "b_claims": bh,
                                        "where": "abstract", "query": q,
                                        "level": "machine_checked", "r4_disclaimer": R4,
                                        "record_sha256": _sha(json.dumps(w, sort_keys=True))})
                    else:
                        stats["layer_c"] += 1
                    stats["flags"] += f
                    stats["checks_ok"] += ok
                    for r in rows:
                        r["query"] = q
                        r["record_sha256"] = _sha(json.dumps(w, sort_keys=True))
                        lh.write(json.dumps(r, ensure_ascii=False) + "\n")
                    flags_all.extend(rows)
                if len(j.get("results", [])) < 200:
                    break
                page += 1
                print("  [%s] works=%d flags=%d extractable=%d" % (q[:24], stats["works"], stats["flags"], stats["extractable"]))
    with open(os.path.join(outdir, "layer_b_backlog.jsonl"), "w", encoding="utf-8") as bh_f:
        for r in backlog:
            bh_f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return stats, flags_all


# ---------------- Europe PMC 全文表 ----------------
CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.S)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
NUM_RE = re.compile(r"^-?\d+(?:\.\d+)?$")


def _cells(row_html):
    return [TAG_RE.sub("", c).replace("&nbsp;", " ").strip() for c in CELL_RE.findall(row_html)]


def run_epmc(query, max_papers, outdir):
    os.makedirs(outdir, exist_ok=True)
    stats = {"papers": 0, "with_tables": 0, "tables": 0, "checks_ok": 0, "flags": 0, "layer_c": 0}
    flags_all = []
    backlog = []  # v0.5
    consec = 0
    base = "https://www.ebi.ac.uk/europepmc/webservices/rest"
    srch = (base + "/search?query=" + urllib.parse.quote(query + ' AND (OPEN_ACCESS:Y AND SRC:PMC)')
            + "&format=json&pageSize=" + str(max_papers) + "&resultType=lite")
    try:
        res = _get(srch, timeout=30, tries=2)
    except Exception as e:  # noqa: BLE001
        print("  [epmc] search failed:", str(e)[:80])
        return stats, flags_all
    for art in res.get("resultList", {}).get("result", [])[:max_papers]:
        pmcid = art.get("pmcid")
        if not pmcid:
            stats["layer_c"] += 1
            continue
        try:
            xml = _get_text("%s/%s/fullTextXML" % (base, pmcid))
        except Exception:  # noqa: BLE001
            stats["layer_c"] += 1
            consec += 1
            if consec >= 12:  # v0.5: 连续失败=通道级故障，弃本轮（done.json 之外可重跑该 query）
                print("  [epmc] 12 consecutive fetch failures, aborting query")
                break
            continue
        consec = 0
        stats["papers"] += 1
        bh_n = count_b(xml[:400000])  # v0.5: 全文统计主张计数 → RIA 挂账
        doi0 = (art.get("doi") or pmcid).replace("https://doi.org/", "")
        if bh_n:
            backlog.append({"doi": doi0, "work": _sha(pmcid)[:12], "b_claims": bh_n,
                            "where": "fulltext", "query": query,
                            "level": "machine_checked", "r4_disclaimer": R4,
                            "record_sha256": _sha(xml[:400000])})
        tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", xml, re.S)
        if not tables:
            continue
        stats["with_tables"] += 1
        doi = (art.get("doi") or pmcid).replace("https://doi.org/", "")
        wid = _sha(pmcid)[:12]
        for tb in tables:
            stats["tables"] += 1
            for r in (_cells(x) for x in ROW_RE.findall(tb)):
                if not r or "total" not in " ".join(r).lower():
                    continue
                nums = []
                for c in r[1:]:
                    cc = c.replace(",", "").replace("%", "")
                    nums.append(float(cc) if NUM_RE.match(cc) else None)
                vals = [x for x in nums[:-1] if x is not None]
                tot = nums[-1] if nums and nums[-1] is not None else None
                if tot is not None and len(vals) >= 2:
                    verdict, rwhy = adjudicate_rowsum((r[0] if r else ""), vals, tot)
                    if verdict == "SKIP":
                        stats["rowsum_skipped"] = stats.get("rowsum_skipped", 0) + 1
                    elif verdict == "PASS":
                        stats["checks_ok"] += 1
                    else:
                        stats["flags"] += 1
                        flags_all.append({"work": wid, "doi": doi, "check": "rowsum",
                                          "reported": "%s: %s vs total %g" % ((r[0] if r else "")[:20], vals, tot),
                                          "status": "FLAG", "why": rwhy,
                                          "where": "table", "level": "machine_checked", "r4_disclaimer": R4})
            plain = " ".join(TAG_RE.sub(" ", tb).split())
            f, ok = scan_text(plain, wid, doi, flags_all, where="table")
            stats["flags"] += f
            stats["checks_ok"] += ok
        if stats["papers"] % 10 == 0:
            print("  [epmc] papers=%d tables=%d flags=%d" % (stats["papers"], stats["tables"], stats["flags"]))
    bpath = os.path.join(outdir, "layer_b_backlog.jsonl")
    with open(bpath, "a" if os.path.exists(bpath) else "w", encoding="utf-8") as bh_f:
        for r in backlog:
            bh_f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return stats, flags_all


def cmd_selftest():
    assert check_grim("4.2", 8) is False        # 42*8=336 %10=6
    assert check_grim("4.25", 8) is True        # 425*8=3400 %100=0
    assert check_grim("3.5", 4) is True         # 35*4=140 %10=0
    assert check_grim("3.5", 7) is False        # 35*7=245 %10=5
    assert check_pct("40", 2, 5) is True
    assert check_pct("44", 2, 5) is False
    assert check_ratio_ci(6.0, 3.0, 12.0) is True
    assert check_ratio_ci(4.0, 3.0, 12.0) is False
    assert check_ratio_ci(15.3, 4.7, 26.0) is True   # 算术对称→差值CI，放行
    assert check_ratio_ci(0.04, 0.01, 0.24) is True   # 精确CI不对称，25%容差内放行
    assert check_rowsum([20, 30], 50) and not check_rowsum([20, 30], 55)
    # v0.6 护栏夹具（取 2026-12-22 第二批复核的真实行）
    assert adjudicate_rowsum("Total Cholesterol", [145.0, 186.0, 259.0], 142.0)[0] == "SKIP"
    assert adjudicate_rowsum("Total (n = 15)", [3.0, 10.0, 3.0, 4.0], 15.0)[0] == "SKIP"
    assert adjudicate_rowsum("total", [23.0, 29.0], 49.0)[0] == "FLAG"       # 和52≠49
    assert adjudicate_rowsum("Total", [142.0, 508.0], 2573.0)[0] == "FLAG"   # total>Σ 疑漏列
    assert adjudicate_rowsum("Total", [30.0, 20.0], 50.0)[0] == "PASS"
    out = []
    t = "OR 6.00 (95% CI 3.00-12.00), and OR 4.00 (3.00-12.00)"
    f, ok = scan_text(t, "t1", "doi:t", out)
    assert (f, ok) == (1, 1), (f, ok)
    print("selftest: 17/17 PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(prog="intake_frontier.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--queries", required=True)
    r.add_argument("--max", type=int, default=400)
    r.add_argument("--out", default="intake")
    e = sub.add_parser("epmc")
    e.add_argument("--query", required=True)
    e.add_argument("--max", type=int, default=60)
    e.add_argument("--out", default="intake")
    sub.add_parser("selftest")
    args = ap.parse_args()
    if args.cmd == "selftest":
        return cmd_selftest()
    if args.cmd == "run":
        with open(args.queries, encoding="utf-8-sig") as fh:
            queries = [ln.strip() for ln in fh if ln.strip()]
        stats, flags = run_openalex(queries, args.max, args.out)
    else:
        stats, flags = run_epmc(args.query, args.max, args.out)
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "layer_a_ledger.jsonl"), "w", encoding="utf-8") as fh:
            for f in flags:
                fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    with open(os.path.join(args.out, "triage_summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"stats": stats,
                   "flag_rate": stats["flags"] / max(1, stats["flags"] + stats["checks_ok"])},
                  fh, ensure_ascii=False, indent=2)
    print("== TRIAGE SUMMARY ==")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("flag rate over extractable checks: %.2f%%" % (100.0 * stats["flags"] / max(1, stats["flags"] + stats["checks_ok"])))
    for f in flags[:6]:
        print("  FLAG %s | %s | %s | %s" % (f.get("doi"), f["check"], f["reported"][:40], f["why"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
