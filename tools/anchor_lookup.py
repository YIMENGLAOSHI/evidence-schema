#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_lookup.py — 读取 L0 已验证锚点图谱(派生镜像 registry/anchors.json)。

图谱的**权威来源**是 materials-ria-audit/registry/anchors.json（由该仓 tools/recheck.py 每月复验）。
本仓仅存一份派生镜像，由 tools/sync_anchors.py 同步（generate-don't-author：只复制+记录出处，
绝不手填 verified/http_status）。与 materials-ria-audit 的 anchor_lookup 同 API，语义一致。

用法:
  python tools/anchor_lookup.py QUERY [QUERY...]
  python tools/anchor_lookup.py --resolve URL_OR_DOI
退出码: 0 命中, 3 未命中。
"""
from __future__ import annotations
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
GRAPH = os.path.join(HERE, "..", "registry", "anchors.json")


def load(path=GRAPH):
    return json.load(open(path, encoding="utf-8"))["anchors"]


def _is_stale(a, today=None):
    if a.get("kind") not in ("url", "doi"):
        return False
    ra, ca = a.get("recheck_after"), (a.get("checked_at") or "")[:10]
    if not ra or not ca:
        return False
    today = today or datetime.date.today().isoformat()
    return ra < today


def resolve(url=None, doi=None, anchors=None):
    anchors = anchors if anchors is not None else load()
    for a in anchors:
        if url and a.get("url") == url:
            return a
        if doi and a.get("doi") == doi:
            return a
    return None


def find(q, anchors=None):
    anchors = anchors if anchors is not None else load()
    ql = str(q).lower()
    out = []
    for a in anchors:
        hay = " ".join(str(a.get(k, "")) for k in ("value", "url", "doi", "id", "group", "conclusion")).lower()
        if ql in hay:
            out.append(a)
    return out


def _fmt(a):
    tag = "STALE" if _is_stale(a) else ""
    return (f"[{a.get('group')}] {a.get('kind')} {a.get('id')} :: "
            f"verified={a.get('verified')} http={a.get('http_status')} checked_at={a.get('checked_at')} {tag}\n"
            f"    value: {a.get('value')}\n    conclusion: {a.get('conclusion')}")


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    if not os.path.exists(GRAPH):
        print("NO_MIRROR: 先运行 python tools/sync_anchors.py"); return 4
    if argv[1] == "--resolve":
        a = resolve(url=argv[2]) or resolve(doi=argv[2])
        print(_fmt(a) if a else "NOT_IN_GRAPH: " + argv[2])
        return 0 if a else 3
    hits = []
    for q in argv[1:]:
        hits += find(q)
    seen, out = set(), []
    for a in hits:
        if a["id"] not in seen:
            seen.add(a["id"]); out.append(a)
    for a in out:
        print(_fmt(a))
    if not out:
        print("no matches"); return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
