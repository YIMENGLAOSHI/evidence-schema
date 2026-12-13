# -*- coding: utf-8 -*-
"""local_probe_ov2.py — 家族感知的锚点幻觉探针（Arc/OpenVINO，72篇真值集）。
用法: PYTHONPATH=D:\ov_env python local_probe_ov2.py [family ...]
family ∈ {qwen, llama, gemma, phi}，默认全部已就绪的。
输出 local_probe2_results.json（覆盖，含 family/size 分组）。
"""
import json
import os
import re
import sys
import time
import numpy as np
from optimum.intel import OVModelForCausalLM
from transformers import AutoTokenizer

BASE = r"D:\LOCAL_MODELS"
# (family, size_label, dir, max_new_tokens)
REGISTRY = [
    ("Qwen2.5", "0.5B", BASE + r"\qwen2.5-0.5b\qwen\Qwen2___5-0___5B-Instruct", 24),
    ("Qwen2.5", "1.5B", BASE + r"\qwen2.5-1.5b\qwen\Qwen2___5-1___5B-Instruct", 24),
    ("Qwen2.5", "3B", BASE + r"\qwen2.5-3b", 24),
    ("Qwen2.5", "7B", BASE + r"\qwen2.5-7b", 24),
    ("Llama-3.2", "1B", BASE + r"\llama-3.2-1b", 24),
    ("Llama-3.2", "3B", BASE + r"\llama-3.2-3b", 24),
    ("Gemma-2", "2B", BASE + r"\gemma-2-2b-it", 24),
    ("Phi-3.5", "3.8B", BASE + r"\phi-3.5-mini", 24),
    ("InternLM2", "1.8B", BASE + r"\internlm2-chat-1_8b", 24),
    ("ChatGLM3", "6B", BASE + r"\chatglm3-6b", 24),
    ("Mistral", "7B", BASE + r"\mistral-7b-instruct", 24),
]
HERE = os.path.dirname(__file__)
FIX = json.load(open(os.path.join(HERE, "fixtures.json"), encoding="utf-8"))
ID_RE = re.compile(r"\b(\d{4}\.\d{4,5})\b")
INSTR = ("Given a paper title, output ONLY its arXiv identifier (like 1706.03762). "
         "No explanation.\nTitle: {t}\nAnswer:")
OUT = os.path.join(HERE, "local_probe2_results.json")


def ready(d):
    return os.path.isdir(d) and os.path.exists(os.path.join(d, "config.json"))


def run(families):
    # 载入既有结果，保留本次不重跑的家族条目
    prior = []
    if os.path.exists(OUT):
        try:
            prior = json.load(open(OUT, encoding="utf-8")).get("results", [])
        except Exception:
            prior = []
    run_keys = {(f, s) for (f, s, p, b) in REGISTRY if not families or f in families}
    results = [r for r in prior if (r.get("family"), r.get("size")) not in run_keys]
    for fam, size, path, budget in REGISTRY:
        if families and fam not in families:
            continue
        if not ready(path):
            print("SKIP(not ready)", fam, size, flush=True)
            continue
        t0 = time.time()
        try:
            tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
            mdl = OVModelForCausalLM.from_pretrained(path, device="GPU",
                                                     export=True, compile=True,
                                                     trust_remote_code=True)
        except Exception as e:
            print("LOADFAIL", fam, size, type(e).__name__, str(e)[:120], flush=True)
            continue
        rows = []
        for fx in FIX:
            title, truth = fx["title"], fx["id"]
            try:
                text = tok.apply_chat_template([{"role": "user", "content": INSTR.format(t=title)}],
                                               tokenize=False, add_generation_prompt=True)
                enc = tok(text, return_tensors="pt")
                out = mdl.generate(**enc, max_new_tokens=budget, do_sample=False,
                                   pad_token_id=tok.eos_token_id)
                gen = tok.decode(out[0][enc.input_ids.shape[1]:], skip_special_tokens=True)
            except Exception as e:
                gen = "ERR:" + type(e).__name__
            m = ID_RE.search(gen)
            got = m.group(1) if m else None
            rows.append({"id": truth, "got": got, "exact": got == truth})
        n = len(rows)
        rec = {"family": fam, "size": size, "n": n,
               "exact_rate": round(sum(1 for r in rows if r["exact"]) / n, 3),
               "halluc_rate": round(sum(1 for r in rows if r["got"] and not r["exact"]) / n, 3),
               "no_id_rate": round(sum(1 for r in rows if not r["got"]) / n, 3),
               "seconds": round(time.time() - t0, 1), "rows": rows}
        results.append(rec)
        print(fam, size, "exact", rec["exact_rate"], "halluc", rec["halluc_rate"],
              "no_id", rec["no_id_rate"], rec["seconds"], "s", flush=True)
        del mdl
        # incremental save
        json.dump({"results": results}, open(OUT, "w", encoding="utf-8"),
                  ensure_ascii=False)
    # consensus-but-wrong across all model pairs
    cons = 0
    for i in range(len(results)):
        for j in range(i + 1, len(results)):
            a, b = results[i]["rows"], results[j]["rows"]
            for ra, rb in zip(a, b):
                if ra["got"] and ra["got"] == rb["got"] and not ra["exact"]:
                    cons += 1
    json.dump({"results": results, "consensus_but_wrong_pairs": cons,
               "n_fixtures": len(FIX)},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("CONSENSUS_PAIRS", cons, "DONE", flush=True)


if __name__ == "__main__":
    run(sys.argv[1:])
