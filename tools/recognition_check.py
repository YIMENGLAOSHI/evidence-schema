#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recognition_check.py —— 归属登记表校验器 + 删除检验评分器（零依赖）。

规范来源：docs/41 §7（SID v1.2 落地路线）与 5K §7.3；schema 见
``schemas/recognition-registry.schema.json``。本工具只判语料层统计，
不判断任何主体的实际认知（R4）。

用法::

    python tools/recognition_check.py validate <registry.json>
    python tools/recognition_check.py score --corpus <corpus.jsonl> --terms <terms.txt> [--out receipt.json]
    python tools/recognition_check.py selftest

退出码：0 通过；1 存在违规/FAIL；2 用法或 I/O 错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

MODES = {"none", "famefication", "deed-erasure", "relevance-window",
         "authority-transfer", "attribute-substitution", "merchandising"}
STATUSES = {"active", "juxtapose-only", "stop-loss", "rejected"}
ACTIONS = {"content-pack", "first-line", "deed-quota", "re-anchor", "stop-loss"}
R4_TEXT = ("This row is a property of the sampled corpus, not of any mind; "
           "no inference to understanding is licensed.")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def _valid_row(row, idx):
    errs = []
    req = ["id", "name", "ground_sentence", "corpus_pointer", "emptiness_ratio",
           "class_distribution", "mode", "trigger_verified", "handoff", "status",
           "review_date", "r4_disclaimer"]
    for k in req:
        if k not in row:
            errs.append("row[%d] 缺字段 %s" % (idx, k))
    if errs:
        return errs
    if row["mode"] not in MODES:
        errs.append("row[%d] mode 非法: %r" % (idx, row["mode"]))
    if row["status"] not in STATUSES:
        errs.append("row[%d] status 非法" % idx)
    if row["r4_disclaimer"] != R4_TEXT:
        errs.append("row[%d] r4_disclaimer 必须逐字等于常量（R4 类型级禁令）" % idx)
    cp = row["corpus_pointer"]
    if not isinstance(cp, dict) or not SHA_RE.match(str(cp.get("sha256", ""))):
        errs.append("row[%d] corpus_pointer.sha256 非法" % idx)
    if not isinstance(cp.get("sampled"), int) or cp.get("sampled", 0) < 1:
        errs.append("row[%d] corpus_pointer.sampled 须为 >=1 整数" % idx)
    if not DATE_RE.match(str(cp.get("date", ""))):
        errs.append("row[%d] corpus_pointer.date 非 YYYY-MM-DD" % idx)
    er = row["emptiness_ratio"]
    if not (isinstance(er, dict) and isinstance(er.get("num"), int)
            and isinstance(er.get("den"), int) and er["den"] >= 1
            and 0 <= er["num"] <= er["den"]):
        errs.append("row[%d] emptiness_ratio 须满足 0<=num<=den 且 den>=1" % idx)
    cd = row["class_distribution"]
    try:
        s = sum(cd[k] for k in ("record", "standing", "honor"))
        if abs(s - 1.0) > 1e-9:
            errs.append("row[%d] class_distribution 三占比和须为 1（现 %r）" % (idx, s))
    except Exception:
        errs.append("row[%d] class_distribution 结构非法" % idx)
    if row["ground_sentence"] == "none announced" and row["mode"] == "none":
        errs.append("row[%d] ground 未宣告而 mode=none（自相矛盾）" % idx)
    if row["mode"] != "none" and row["trigger_verified"] is not True:
        errs.append("row[%d] 非 none 模式必须 trigger_verified=true" % idx)
    if row["status"] in ("active", "juxtapose-only"):
        h = row["handoff"]
        if not isinstance(h, dict) or h.get("action") not in ACTIONS or not h.get("owner"):
            errs.append("row[%d] %s 状态要求完整 handoff(owner/action/due)" % (idx, row["status"]))
    if not DATE_RE.match(str(row["review_date"])):
        errs.append("row[%d] review_date 非 YYYY-MM-DD" % idx)
    return errs


def cmd_validate(path):
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("registry") != "recognition_registry" or not isinstance(doc.get("rows"), list):
        print("FAIL: 根结构非法（registry/rows）")
        return 1
    errs = []
    for i, row in enumerate(doc["rows"]):
        errs.extend(_valid_row(row, i))
    ids = [r.get("id") for r in doc["rows"] if isinstance(r, dict)]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    if dup:
        errs.append("行 id 重复: %s" % dup)
    if errs:
        for e in errs:
            print("FAIL:", e)
        return 1
    print("OK: rows=%d 全部通过（本判定仅覆盖语料层，不授权任何理解推理）" % len(doc["rows"]))
    return 0


def cmd_score(corpus_path, terms_path, out_path):
    terms = [t.strip().lower() for t in open(terms_path, encoding="utf-8") if t.strip()]
    n = hits = 0
    with open(corpus_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            n += 1
            low = line.lower()
            if any(t in low for t in terms):
                hits += 1
    if n == 0:
        print("FAIL: 语料为空")
        return 2
    receipt = {
        "corpus_sha256": hashlib.sha256(open(corpus_path, "rb").read()).hexdigest(),
        "terms_sha256": hashlib.sha256(open(terms_path, "rb").read()).hexdigest(),
        "method": "substring-any, case-insensitive; single pass",
        "sampled": n,
        "ground_hits": hits,
        "emptiness_ratio": {"num": n - hits, "den": n},
        "scored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "r4_disclaimer": R4_TEXT,
    }
    text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0


def _mk_row(**over):
    row = {
        "id": "rr-1", "name": "Dr. L", "venue_set": ["news", "feed"],
        "ground_sentence": "Dr. L 证明了蛋白 P 在衰老细胞中累积",
        "corpus_pointer": {"sha256": "a" * 64, "method": "stratified n=200",
                           "sampled": 200, "date": "2026-12-21"},
        "emptiness_ratio": {"num": 180, "den": 200},
        "class_distribution": {"record": 0.10, "standing": 0.30, "honor": 0.60},
        "mode": "attribute-substitution", "trigger_verified": True,
        "handoff": {"owner": "committee", "action": "content-pack", "due": "2027-01-15"},
        "status": "active", "review_date": "2027-03-21", "r4_disclaimer": R4_TEXT,
    }
    row.update(over)
    return row


def cmd_selftest():
    cases = []

    def case(name, rows, expect_fail):
        doc = {"registry": "recognition_registry", "version": "0.1", "rows": rows}
        p = os.path.join(os.environ.get("TEMP", "/tmp"), "rr_selftest.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        rc = cmd_validate(p)
        ok = (rc == 1) if expect_fail else (rc == 0)
        cases.append((name, ok))
        os.unlink(p)

    import io
    from contextlib import redirect_stdout
    real = sys.stdout
    with redirect_stdout(io.StringIO()):
        case("valid-row", [_mk_row()], False)
        bad = _mk_row()
        bad.pop("r4_disclaimer")
        case("missing-r4", [bad], True)
        case("wrong-r4-text", [_mk_row(r4_disclaimer="close but not verbatim")], True)
        case("ratio-den-zero", [_mk_row(emptiness_ratio={"num": 1, "den": 0})], True)
        case("cd-sum-bad", [_mk_row(class_distribution={"record": 0.5, "standing": 0.5, "honor": 0.5})], True)
        case("none-announced-mode-none",
             [_mk_row(ground_sentence="none announced", mode="none")], True)
        case("none-announced-with-mode",
             [_mk_row(ground_sentence="none announced")], False)
        case("mode-without-trigger", [_mk_row(trigger_verified=False)], True)
        case("active-without-handoff", [_mk_row(handoff=None)], True)
        case("dup-ids", [_mk_row(), _mk_row()], True)
        case("stop-loss-null-handoff", [_mk_row(status="stop-loss", handoff=None)], False)
    passed = sum(1 for _, ok in cases if ok)
    for name, ok in cases:
        print(("PASS " if ok else "FAIL ") + name)
    print("selftest: %d/%d" % (passed, len(cases)))
    sys.stdout = real
    return 0 if passed == len(cases) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recognition_check.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("path")
    s = sub.add_parser("score")
    s.add_argument("--corpus", required=True)
    s.add_argument("--terms", required=True)
    s.add_argument("--out")
    sub.add_parser("selftest")
    args = ap.parse_args(argv)
    if args.cmd == "validate":
        return cmd_validate(args.path)
    if args.cmd == "score":
        return cmd_score(args.corpus, args.terms, args.out)
    return cmd_selftest()


if __name__ == "__main__":
    sys.exit(main())
