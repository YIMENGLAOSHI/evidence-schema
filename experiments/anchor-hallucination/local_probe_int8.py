# -*- coding: utf-8 -*-
"""local_probe_int8.py — Arc/OpenVINO 量化敏感性对照。

与 local_probe_ov2.py 完全相同的协议(72篇fixtures/INSTR/apply_chat_template/
greedy max_new_tokens=24/ID_RE/exact-halluc-no_id/全对consensus)，唯一区别：
本脚本用 OVWeightQuantizationConfig(bits=8) 做**真正的 weight-only int8**，
而 ov2 基线实为 fp32 IR(见 dtype 探针: hf_torch_dtype=torch.float32, 无量化器)。
目的：量化 fp32 vs int8 的稳健性对照；不覆盖 ChatGLM3(无 optimum-intel 导出路径)。
输出 local_probe_int8_results.json(独立文件，不改动 fp32 基线)。
用法: PYTHONPATH=D:\ov_env python local_probe_int8.py [family ...]
"""
import json, os, re, sys, time
import torch
from optimum.intel import OVModelForCausalLM, OVWeightQuantizationConfig
from transformers import AutoTokenizer

BASE = r"D:\LOCAL_MODELS"
REGISTRY = [
    ("Qwen2.5", "0.5B", BASE + r"\qwen2.5-0.5b\qwen\Qwen2___5-0___5B-Instruct"),
    ("Qwen2.5", "1.5B", BASE + r"\qwen2.5-1.5b\qwen\Qwen2___5-1___5B-Instruct"),
    ("Qwen2.5", "3B",   BASE + r"\qwen2.5-3b"),
    ("Qwen2.5", "7B",   BASE + r"\qwen2.5-7b"),
    ("Phi-3.5", "3.8B", BASE + r"\phi-3.5-mini"),
    ("InternLM2", "1.8B", BASE + r"\internlm2-chat-1_8b"),
    ("Mistral", "7B", BASE + r"\mistral-7b-instruct"),
]
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = json.load(open(os.path.join(HERE, "fixtures.json"), encoding="utf-8"))
ID_RE = re.compile(r"\b(\d{4}\.\d{4,5})\b")
INSTR = ("Given a paper title, output ONLY its arXiv identifier (like 1706.03762). "
         "No explanation.\nTitle: {t}\nAnswer:")
OUT = os.path.join(HERE, "local_probe_int8_results.json")
BUDGET = 24


def ready(d):
    return os.path.isdir(d) and os.path.exists(os.path.join(d, "config.json"))


def run(families):
    # resumable: load existing int8 results, keep entries not being (re)run this pass
    prior = []
    if os.path.exists(OUT):
        try:
            prior = json.load(open(OUT, encoding="utf-8")).get("results", [])
        except Exception:
            prior = []
    done_keys = {(r.get("family"), r.get("size")) for r in prior if "rows" in r}
    results = [r for r in prior if "rows" in r or (r.get("family"), r.get("size")) not in {
        (f, s) for (f, s, p) in REGISTRY if not families or f in families}]
    for fam, size, path in REGISTRY:
        if families and fam not in families:
            continue
        if (fam, size) in done_keys:
            print("SKIP(done)", fam, size, flush=True)
            continue
        if not ready(path):
            print("SKIP(not ready)", fam, size, flush=True)
            continue
        t0 = time.time()
        try:
            tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
            # fp16 pre-load halves peak RAM; weight-only int8 quant is unaffected by load dtype.
            mdl = OVModelForCausalLM.from_pretrained(
                path, device="GPU", export=True, compile=True, trust_remote_code=True,
                torch_dtype=torch.float16,
                quantization_config=OVWeightQuantizationConfig(bits=8))
        except Exception as e:
            print("LOADFAIL", fam, size, type(e).__name__, str(e)[:200], flush=True)
            results.append({"family": fam, "size": size, "load": "FAIL",
                            "err": type(e).__name__, "seconds": round(time.time()-t0, 1)})
            continue
        rows = []
        for fx in FIX:
            title, truth = fx["title"], fx["id"]
            try:
                text = tok.apply_chat_template([{"role": "user", "content": INSTR.format(t=title)}],
                                               tokenize=False, add_generation_prompt=True)
                enc = tok(text, return_tensors="pt")
                out = mdl.generate(**enc, max_new_tokens=BUDGET, do_sample=False,
                                   pad_token_id=tok.eos_token_id)
                gen = tok.decode(out[0][enc.input_ids.shape[1]:], skip_special_tokens=True)
            except Exception as e:
                gen = "ERR:" + type(e).__name__
            m = ID_RE.search(gen)
            got = m.group(1) if m else None
            rows.append({"id": truth, "got": got, "exact": got == truth})
        n = len(rows)
        rec = {"family": fam, "size": size, "precision": "int8(wo)", "n": n,
               "exact_rate": round(sum(1 for r in rows if r["exact"]) / n, 3),
               "halluc_rate": round(sum(1 for r in rows if r["got"] and not r["exact"]) / n, 3),
               "no_id_rate": round(sum(1 for r in rows if not r["got"]) / n, 3),
               "seconds": round(time.time() - t0, 1), "rows": rows}
        results.append(rec)
        print(fam, size, "exact", rec["exact_rate"], "halluc", rec["halluc_rate"],
              "no_id", rec["no_id_rate"], rec["seconds"], "s", flush=True)
        del mdl
        json.dump({"results": results}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    ok = [r for r in results if "rows" in r]
    cons = 0
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            a, b = ok[i]["rows"], ok[j]["rows"]
            for ra, rb in zip(a, b):
                if ra["got"] and ra["got"] == rb["got"] and not ra["exact"]:
                    cons += 1
    json.dump({"results": results, "consensus_but_wrong_pairs_7model": cons,
               "n_fixtures": len(FIX), "precision": "int8(wo)", "loaded": len(ok)},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("CONSENSUS_PAIRS_7MODEL", cons, "LOADED", len(ok), "DONE", flush=True)


if __name__ == "__main__":
    run(sys.argv[1:])
