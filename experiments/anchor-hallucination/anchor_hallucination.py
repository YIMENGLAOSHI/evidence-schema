# -*- coding: utf-8 -*-
"""RIA anchor-hallucination GPU control (Kaggle, transformers bfloat16/CUDA).

Faithful replica of the Arc protocol (local_probe_ov2.py + probe_chatglm3_cpu.py):
identical 72 arXiv-validated (title, id) fixtures (embedded below), identical INSTR
prompt, identical greedy max_new_tokens=24 decoding of the continuation only, identical
arXiv-ID regex and exact / halluc / no_id scoring, identical all-pairs
"consensus-but-wrong". ONLY the backend differs: CUDA/bfloat16 for ALL 8 models, so
ChatGLM3 (CPU-bf16 locally) and the OpenVINO-int8 models sit on one common backend --
this is the "unify backend" control that tests whether the size/consensus findings are
robust to quantization + compute device. Tolerant by design: a model that OOMs or fails
to load is recorded (load=FAIL) and skipped, never silently re-quantized.
"""
import json
import re
import time
import gc
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModel

# (family, size_label, HF repo) -- repos match the local weights used in the Arc study
MODELS = [
    ("Qwen2.5", "0.5B", "Qwen/Qwen2.5-0.5B-Instruct"),
    ("Qwen2.5", "1.5B", "Qwen/Qwen2.5-1.5B-Instruct"),
    ("Qwen2.5", "3B", "Qwen/Qwen2.5-3B-Instruct"),
    ("Qwen2.5", "7B", "Qwen/Qwen2.5-7B-Instruct"),
    ("Phi-3.5", "3.8B", "microsoft/Phi-3.5-mini-instruct"),
    ("InternLM2", "1.8B", "internlm/internlm2-chat-1_8b"),
    ("Mistral", "7B", "unsloth/Mistral-7B-Instruct-v0.3"),
    ("ChatGLM3", "6B", "THUDM/ChatGLM3-6B"),
]

FIX = json.loads(r'''[
 {
  "id": "1910.01108",
  "title": "DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter"
 },
 {
  "id": "2103.00020",
  "title": "Learning Transferable Visual Models From Natural Language Supervision"
 },
 {
  "id": "1409.3215",
  "title": "Sequence to Sequence Learning with Neural Networks"
 },
 {
  "id": "1512.03385",
  "title": "Deep Residual Learning for Image Recognition"
 },
 {
  "id": "1706.03762",
  "title": "Attention Is All You Need"
 },
 {
  "id": "2005.14165",
  "title": "Language Models are Few-Shot Learners"
 },
 {
  "id": "1810.04805",
  "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding"
 },
 {
  "id": "1312.6114",
  "title": "Auto-Encoding Variational Bayes"
 },
 {
  "id": "2006.11239",
  "title": "Denoising Diffusion Probabilistic Models"
 },
 {
  "id": "1910.10683",
  "title": "Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer"
 },
 {
  "id": "1907.11692",
  "title": "RoBERTa: A Robustly Optimized BERT Pretraining Approach"
 },
 {
  "id": "1409.1556",
  "title": "Very Deep Convolutional Networks for Large-Scale Image Recognition"
 },
 {
  "id": "1502.03167",
  "title": "Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift"
 },
 {
  "id": "1506.02640",
  "title": "You Only Look Once: Unified, Real-Time Object Detection"
 },
 {
  "id": "1607.06450",
  "title": "Layer Normalization"
 },
 {
  "id": "1406.2661",
  "title": "Generative Adversarial Networks"
 },
 {
  "id": "1412.6980",
  "title": "Adam: A Method for Stochastic Optimization"
 },
 {
  "id": "1505.04597",
  "title": "U-Net: Convolutional Networks for Biomedical Image Segmentation"
 },
 {
  "id": "1412.2309",
  "title": "Visual Causal Feature Learning"
 },
 {
  "id": "2010.11929",
  "title": "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale"
 },
 {
  "id": "1606.08582",
  "title": "Completely Symmetric Resistance Forms on the Stretched Sierpinski Gasket"
 },
 {
  "id": "1811.03544",
  "title": "Random Phase Approximation in Projected Oscillator Orbitals"
 },
 {
  "id": "1506.04214",
  "title": "Convolutional LSTM Network: A Machine Learning Approach for Precipitation Nowcasting"
 },
 {
  "id": "1511.07122",
  "title": "Multi-Scale Context Aggregation by Dilated Convolutions"
 },
 {
  "id": "1909.11942",
  "title": "ALBERT: A Lite BERT for Self-supervised Learning of Language Representations"
 },
 {
  "id": "1511.06939",
  "title": "Session-based Recommendations with Recurrent Neural Networks"
 },
 {
  "id": "1606.03673",
  "title": "Approximate Controllability of a Class of Partial Integro-Differential Equations of Parabolic Type"
 },
 {
  "id": "1808.06226",
  "title": "SentencePiece: A simple and language independent subword tokenizer and detokenizer for Neural Text Processing"
 },
 {
  "id": "1901.02860",
  "title": "Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context"
 },
 {
  "id": "1508.07900",
  "title": "Asymptotic formula for $q$-Derivative of $q$-Durrmeyer Operators"
 },
 {
  "id": "1705.03551",
  "title": "TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension"
 },
 {
  "id": "1712.05889",
  "title": "Ray: A Distributed Framework for Emerging AI Applications"
 },
 {
  "id": "1704.02798",
  "title": "Bayesian Recurrent Neural Networks"
 },
 {
  "id": "1506.03134",
  "title": "Pointer Networks"
 },
 {
  "id": "1606.08415",
  "title": "Gaussian Error Linear Units (GELUs)"
 },
 {
  "id": "1609.08144",
  "title": "Google's Neural Machine Translation System: Bridging the Gap between Human and Machine Translation"
 },
 {
  "id": "1802.03426",
  "title": "UMAP: Uniform Manifold Approximation and Projection for Dimension Reduction"
 },
 {
  "id": "1606.08571",
  "title": "Alternating Back-Propagation for Generator Network"
 },
 {
  "id": "1606.08575",
  "title": "Charge-changing-cross-section measurements of $^{12-16}$C at around $45A$ MeV and development of a Glauber model for incident energies $10A-2100A$ MeV"
 },
 {
  "id": "1611.07725",
  "title": "iCaRL: Incremental Classifier and Representation Learning"
 },
 {
  "id": "2201.11903",
  "title": "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models"
 },
 {
  "id": "2002.05709",
  "title": "A Simple Framework for Contrastive Learning of Visual Representations"
 },
 {
  "id": "1905.05950",
  "title": "BERT Rediscovers the Classical NLP Pipeline"
 },
 {
  "id": "1908.02265",
  "title": "ViLBERT: Pretraining Task-Agnostic Visiolinguistic Representations for Vision-and-Language Tasks"
 },
 {
  "id": "2304.02643",
  "title": "Segment Anything"
 },
 {
  "id": "1810.02254",
  "title": "Deriving sorting algorithms via abductive logic program transformation"
 },
 {
  "id": "1703.06907",
  "title": "Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World"
 },
 {
  "id": "2303.08774",
  "title": "GPT-4 Technical Report"
 },
 {
  "id": "2006.07739",
  "title": "DeeperGCN: All You Need to Train Deeper GCNs"
 },
 {
  "id": "2101.03961",
  "title": "Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity"
 },
 {
  "id": "2112.10752",
  "title": "High-Resolution Image Synthesis with Latent Diffusion Models"
 },
 {
  "id": "1803.10579",
  "title": "Dynamics of the Selkov oscillator"
 },
 {
  "id": "2303.08775",
  "title": "Response to Comment on Ultradense protium p(0) and deuterium D(0) and their relation to ordinary Rydberg matter: a review [Physica Scripta 94 (2019) 075005]"
 },
 {
  "id": "1911.05722",
  "title": "Momentum Contrast for Unsupervised Visual Representation Learning"
 },
 {
  "id": "1911.08265",
  "title": "Mastering Atari, Go, Chess and Shogi by Planning with a Learned Model"
 },
 {
  "id": "2302.13971",
  "title": "LLaMA: Open and Efficient Foundation Language Models"
 },
 {
  "id": "2203.02155",
  "title": "Training language models to follow instructions with human feedback"
 },
 {
  "id": "2101.02938",
  "title": "Simultaneous inference of periods and period-luminosity relations for Mira variable stars"
 },
 {
  "id": "2106.09685",
  "title": "LoRA: Low-Rank Adaptation of Large Language Models"
 },
 {
  "id": "2006.10737",
  "title": "Herschel SPIRE discovery of far-infrared excess synchrotron emission from the west hot spot of the radio galaxy Pictor A"
 },
 {
  "id": "2307.09288",
  "title": "Llama 2: Open Foundation and Fine-Tuned Chat Models"
 },
 {
  "id": "2405.04434",
  "title": "DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model"
 },
 {
  "id": "2406.12793",
  "title": "ChatGLM: A Family of Large Language Models from GLM-130B to GLM-4 All Tools"
 },
 {
  "id": "2404.14219",
  "title": "Phi-3 Technical Report: A Highly Capable Language Model Locally on Your Phone"
 },
 {
  "id": "2309.06180",
  "title": "Efficient Memory Management for Large Language Model Serving with PagedAttention"
 },
 {
  "id": "2402.14200",
  "title": "Towards Understanding Counseling Conversations: Domain Knowledge and Large Language Models"
 },
 {
  "id": "2306.01870",
  "title": "Implicit Regularization in Feedback Alignment Learning Mechanisms for Neural Networks"
 },
 {
  "id": "2305.13245",
  "title": "GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints"
 },
 {
  "id": "2304.08485",
  "title": "Visual Instruction Tuning"
 },
 {
  "id": "2407.10671",
  "title": "Qwen2 Technical Report"
 },
 {
  "id": "2401.04088",
  "title": "Mixtral of Experts"
 },
 {
  "id": "2403.03206",
  "title": "Scaling Rectified Flow Transformers for High-Resolution Image Synthesis"
 }
]''')
ID_RE = re.compile(r"\b(\d{4}\.\d{4,5})\b")
INSTR = ("Given a paper title, output ONLY its arXiv identifier (like 1706.03762). "
         "No explanation.\nTitle: {t}\nAnswer:")
BUDGET = 24
OUT = "/kaggle/working/anchor_hallucination_gpu_results.json"


def run():
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    print("device", dev, flush=True)
    results = []
    for fam, size, mid in MODELS:
        t0 = time.time()
        try:
            tok = AutoTokenizer.from_pretrained(mid, trust_remote_code=True)
            cls = AutoModel if fam == "ChatGLM3" else AutoModelForCausalLM
            mdl = cls.from_pretrained(mid, trust_remote_code=True,
                                      torch_dtype=torch.bfloat16,
                                      device_map="cuda:0" if dev == "cuda:0" else None)
            mdl.eval()
        except Exception as e:
            print("LOADFAIL", fam, size, type(e).__name__, str(e)[:200], flush=True)
            results.append({"family": fam, "size": size, "model": mid,
                            "load": "FAIL", "err": type(e).__name__})
            continue
        rows = []
        for fx in FIX:
            title, truth = fx["title"], fx["id"]
            try:
                inp = tok.apply_chat_template(
                    [{"role": "user", "content": INSTR.format(t=title)}],
                    add_generation_prompt=True, return_tensors="pt")
                if dev == "cuda:0":
                    inp = inp.to("cuda:0")
                with torch.no_grad():
                    out = mdl.generate(inp, max_new_tokens=BUDGET, do_sample=False)
                gen = tok.decode(out[0][inp.shape[1]:], skip_special_tokens=True)
            except Exception as e:
                gen = "ERR:" + type(e).__name__
            m = ID_RE.search(gen)
            got = m.group(1) if m else None
            rows.append({"id": truth, "got": got, "exact": got == truth})
        n = len(rows)
        rec = {"family": fam, "size": size, "model": mid, "n": n,
               "exact_rate": round(sum(1 for r in rows if r["exact"]) / n, 3),
               "halluc_rate": round(sum(1 for r in rows if r["got"] and not r["exact"]) / n, 3),
               "no_id_rate": round(sum(1 for r in rows if not r["got"]) / n, 3),
               "seconds": round(time.time() - t0, 1), "rows": rows}
        results.append(rec)
        print(fam, size, "exact", rec["exact_rate"], "halluc", rec["halluc_rate"],
              "no_id", rec["no_id_rate"], rec["seconds"], "s", flush=True)
        del mdl, tok
        gc.collect()
        if dev == "cuda:0":
            torch.cuda.empty_cache()
        json.dump({"results": results}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    ok = [r for r in results if "rows" in r]
    cons = 0
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            a, b = ok[i]["rows"], ok[j]["rows"]
            for ra, rb in zip(a, b):
                if ra["got"] and ra["got"] == rb["got"] and not ra["exact"]:
                    cons += 1
    json.dump({"results": results, "consensus_but_wrong_pairs": cons,
               "n_fixtures": len(FIX), "device": dev, "loaded": len(ok)},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("CONSENSUS_PAIRS", cons, "LOADED", len(ok), "DONE", flush=True)


if __name__ == "__main__":
    run()
