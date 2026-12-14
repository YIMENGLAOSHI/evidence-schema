#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_anchors.py — 从权威图谱生成 L0 锚点镜像(generate-don't-author)。

权威来源: materials-ria-audit/registry/anchors.json（该仓 tools/recheck.py 每月复验 url/doi）。
本脚本只做: 拉取 → 校验 JSON → 复制 anchors 数组 → 记录出处(source/sha256/计数/时间)。
绝不修改任何 verified/http_status/checked_at；镜像是纯派生物。

用法:
  python tools/sync_anchors.py                # 优先 raw URL, 失败回退本地同机路径
  python tools/sync_anchors.py --source PATH   # 指定本地文件
  python tools/sync_anchors.py --check          # 只比对当前镜像与权威源的 sha256, 不写盘

退出码: 0 一致/已同步, 1 校验失败或非图谱, 2 拉取失败, 3 --check 发现漂移(需同步)。
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MIRROR = os.path.join(HERE, "..", "registry", "anchors.json")
RAW = ("https://raw.githubusercontent.com/yimeng2026/materials-ria-audit/"
       "main/registry/anchors.json")
LOCAL_FALLBACK = os.path.join(HERE, "..", "..", "materials-ria-audit",
                              "registry", "anchors.json")
UA = "Mozilla/5.0 (evidence-schema; +ria-anchor-sync)"


def _payload_sha(anchors):
    """对 anchors 数组做规范化序列化后取 sha256（与顺序/内容绑定，忽略顶层镜像头）。"""
    blob = json.dumps(anchors, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def fetch(source=None):
    """返回 (data, origin_desc)。"""
    if source:
        with open(source, encoding="utf-8") as f:
            return json.load(f), "file://" + os.path.abspath(source)
    try:
        req = urllib.request.Request(RAW, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")), RAW
    except Exception as e:
        sys.stderr.write("raw fetch failed: %s\n" % e)
    if os.path.exists(LOCAL_FALLBACK):
        with open(LOCAL_FALLBACK, encoding="utf-8") as f:
            return json.load(f), "file://" + os.path.abspath(LOCAL_FALLBACK)
    return None, None


def build_mirror(data, origin):
    anchors = data.get("anchors")
    if not isinstance(anchors, list) or not anchors:
        return None
    return {
        "mirror_of": "materials-ria-audit/registry/anchors.json",
        "source": origin,
        "anchors_sha256": _payload_sha(anchors),
        "node_count": len(anchors),
        "mirrored_at": __import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "version": data.get("version"),
        "schema_version": data.get("schema_version"),
        "recheck_policy": data.get("recheck_policy"),
        "note": ("派生镜像，勿手改。权威源在 materials-ria-audit；重跑 tools/sync_anchors.py 更新。"
                 "本仓 anchor_lookup/model_claims_check 读此镜像做 RIA-J-ANCHOR 回查(单一事实源)。"),
        "anchors": anchors,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--check", action="store_true")
    ns = ap.parse_args(argv)

    data, origin = fetch(ns.source)
    if data is None:
        sys.stderr.write("cannot fetch authoritative graph (no URL, no local)\n")
        return 2
    mirror = build_mirror(data, origin)
    if mirror is None:
        sys.stderr.write("authoritative source is not a valid anchor graph\n")
        return 1

    if ns.check:
        if not os.path.exists(MIRROR):
            print("MIRROR_MISSING → 需 sync"); return 3
        cur = json.load(open(MIRROR, encoding="utf-8"))
        same = cur.get("anchors_sha256") == mirror["anchors_sha256"]
        print("in_sync" if same else
              "DRIFT mirror=%s authoritative=%s → 重跑 sync_anchors.py"
              % (cur.get("anchors_sha256"), mirror["anchors_sha256"]))
        return 0 if same else 3

    json.dump(mirror, open(MIRROR, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("synced %d nodes | sha256=%s | from %s"
          % (mirror["node_count"], mirror["anchors_sha256"][:12], origin))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
