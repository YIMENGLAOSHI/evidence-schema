# -*- coding: utf-8 -*-
"""probe_chatglm3_cpu.py — ChatGLM3-6B 走 CPU(bfloat16) 路径，
用与 local_probe_ov2.py 完全相同的协议(INSTR/ID_RE/scoring/fixtures)，
替换 local_probe2_results.json 里 family==ChatGLM3 的条目并重算 consensus。
用法: PYTHONPATH=D:\ov_env python probe_chatglm3_cpu.py
"""
import json, os, re, sys, time
sys.path.insert(0, r"D:\ov_env")
os.environ.setdefault("OMP_NUM_THREADS", "8")
import transformers, torch

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "local_probe2_results.json")
FIX = json.load(open(os.path.join(HERE, "fixtures.json"), encoding="utf-8"))
ID_RE = re.compile(r"\b(\d{4}\.\d{4,5})\b")
INSTR = ("Given a paper title, output ONLY its arXiv identifier (like 1706.03762). "
         "No explanation.\nTitle: {t}\nAnswer:")
BUDGET = 24
PATH = r"D:\LOCAL_MODELS\chatglm3-6b"

tok = transformers.AutoTokenizer.from_pretrained(PATH, trust_remote_code=True)
model = transformers.AutoModel.from_pretrained(
    PATH, trust_remote_code=True, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
model.eval()

t0 = time.time()
rows = []
for i, fx in enumerate(FIX):
    title, truth = fx["title"], fx["id"]
    try:
        inp = tok.apply_chat_template([{"role": "user", "content": INSTR.format(t=title)}],
                                      add_generation_prompt=True, return_tensors="pt")
        with torch.no_grad():
            out = model.generate(inp, max_new_tokens=BUDGET, do_sample=False)
        gen = tok.decode(out[0][inp.shape[1]:], skip_special_tokens=True)
    except Exception as e:
        gen = "ERR:" + type(e).__name__
    m = ID_RE.search(gen)
    got = m.group(1) if m else None
    rows.append({"id": truth, "got": got, "exact": got == truth})
    if (i + 1) % 10 == 0:
        print("progress", i + 1, "exact", sum(r["exact"] for r in rows), flush=True)

n = len(rows)
rec = {"family": "ChatGLM3", "size": "6B", "n": n,
       "exact_rate": round(sum(1 for r in rows if r["exact"]) / n, 3),
       "halluc_rate": round(sum(1 for r in rows if r["got"] and not r["exact"]) / n, 3),
       "no_id_rate": round(sum(1 for r in rows if not r["got"]) / n, 3),
       "seconds": round(time.time() - t0, 1), "rows": rows}

# splice into results
data = json.load(open(OUT, encoding="utf-8"))
res = [r for r in data["results"] if r.get("family") != "ChatGLM3"]
res.append(rec)
data["results"] = res
# recompute consensus-but-wrong pairs across all model pairs
cons = 0
for i in range(len(res)):
    for j in range(i + 1, len(res)):
        a, b = res[i]["rows"], res[j]["rows"]
        for ra, rb in zip(a, b):
            if ra["got"] and ra["got"] == rb["got"] and not ra["exact"]:
                cons += 1
data["consensus_but_wrong_pairs"] = cons
data["n_fixtures"] = len(FIX)
json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ChatGLM3 exact", rec["exact_rate"], "halluc", rec["halluc_rate"],
      "no_id", rec["no_id_rate"], rec["seconds"], "s")
print("CONSENSUS_PAIRS", cons)
