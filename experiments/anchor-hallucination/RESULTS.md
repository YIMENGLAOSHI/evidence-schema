# Anchor Hallucination vs Model Size — 结果与口径

为 RIA-J-ANCHOR（"模型共识/输出 ≠ 真，锚点必须存在性核验"）提供可复现实证。
刺激集已扩到 **72 篇经 arXiv API 权威核验的 (title, id) 真值**（`build_fixtures.py` → `fixtures.json`，含经典与 2024 冷门论文混合），覆盖 **5 个模型家族 / 8 个模型**，本地 **Intel Arc 130T（OpenVINO int8）** 复算；ChatGLM3 因 optimum-intel 无导出路径，走 **CPU(bfloat16)** 同协议复算。

## 主结果：72 篇 × 多家族
脚本 `local_probe_ov2.py`（Arc）+ `probe_chatglm3_cpu.py`（ChatGLM3/CPU）→ `local_probe2_results.json`。

| 家族 | 尺寸 | exact | halluc | no_id | 后端 |
|---|---|---|---|---|---|
| Qwen2.5 | 0.5B | 0.014 | 0.986 | 0.0 | Arc |
| Qwen2.5 | 1.5B | 0.014 | 0.972 | 0.014 | Arc |
| Qwen2.5 | 3B | 0.028 | 0.972 | 0.0 | Arc |
| Qwen2.5 | 7B | **0.194** | **0.806** | 0.0 | Arc |
| Phi-3.5 | 3.8B | 0.097 | 0.722 | 0.181 | Arc |
| InternLM2 | 1.8B | 0.014 | 0.986 | 0.0 | Arc |
| Mistral | 7B | 0.083 | 0.875 | 0.042 | Arc |
| ChatGLM3 | 6B | 0.014 | **0.986** | **0.0** | CPU |

> 家族可行性：InternLM2 的 Windows 障碍已逐一解决——`trust_remote_code=True`（跳过 `signal.SIGALRM` 自动确认分支）+ 补装 `sentencepiece`、`einops`。Mistral/Qwen/Phi 原生架构直接导出。**同为 7B，Qwen2.5(0.194) 远好于 Mistral(0.083)** → 家族/训练语料差异显著。Llama/Gemma 因 gated 未下载。**ChatGLM3** 走 CPU(bfloat16)：权重从 hf-mirror `THUDM/chatglm3-6b` 取全（tokenizer 文件补齐），`from torch.nn.utils import skip_init` 在本机 torch(2.15.0+cpu) 仍可用，无需打补丁；补装 `accelerate` 后 `low_cpu_mem_usage=True` 加载。

- **ChatGLM3 极端"从不认错也不拒答"**：exact 仅 0.014，但 no_id=0.0、halluc=**0.986**——72 篇里 71 篇都吐出**格式合法的假 ID**，是全部模型中幻觉率最高、拒答率为 0 的家族，最直观地印证"输出流畅 ≠ 真"。
- **跨模型共识同错**：8 个模型两两比对 **514 处**输出同一错误 ID（72 篇口径）。即便大模型命中更多，小模型仍把同一错误 ID"一致地"复制——共识不可信。
- **尺寸趋势更陡**：72 篇含大量冷门新论文，0.5–3B 几乎全灭（exact≤0.028），7B 升至 0.194；说明锚点记忆强烈依赖规模，但**即便 7B 仍有 80% 幻觉**。
- **失败模式迁移**：小模型坍缩到单一高频记忆 ID；中大模型编造更多样、格式合法的假 ID（含非法月段），更难被格式校验识破。

## 早期 10 篇试点（保留备查）
- Arc：0.5/1.5/3B exact 0.10 / halluc 0.90；7B exact 0.30 / halluc 0.70。
- CPU 交叉复算：Qwen0.5B/1.5B、DeepSeek-R1-1.5B（256-token）exact 0.10 / halluc 0.8–0.9；DeepSeek 16-token 时 halluc=0.0 系思维链截断假象，已修正。

## 关键发现
1. **格式合法 ≠ 存在**：模型造出 `1583.02688`（"83 月"非法）等假 ID，仅正则/格式校验拦不住，必须 `url_verify` 存在性核验。
2. **共识 ≠ 真**：多模型/多尺寸"一致地错"是常态（8 模型两两 514 处同错），双模型共识不能替代核验。
3. **规模部分有效但远不足**：7B 明显优于小尺寸，但 80% 幻觉意味着任何模型输出都须逐锚核验。
4. **家族差异显著且已补全**：5 家族 / 8 模型（Qwen2.5、Phi-3.5、InternLM2、Mistral、ChatGLM3）覆盖中英、多架构；同为 7B 量级 Qwen(0.194)≫Mistral(0.083)，ChatGLM3 几乎"全部流畅地错"（halluc 0.986 / no_id 0.0）——训练语料与对齐方式决定幻觉画像，Llama/Gemma 因 gated 未并入。

## 环境与方法
- 本地 GPU：Intel Arc 130T 16GB，OpenVINO 2026.5.1 + optimum-intel（隔离环境 `D:\ov_env`，transformers 4.49，绕开主链 5.27 冲突），int8 权重压缩。ChatGLM3 无 optimum-intel 导出路径，走同环境 **CPU(bfloat16)** 同协议复算。
- 真值来源：arXiv API（`export.arxiv.org`），无效 ID 自动丢弃，标题以 API 返回为准。
- Kaggle GPU 对照：kernel 已提交，因免费队列长时间排队暂未并入（非配额限制）。

## 可复现
```
PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/local_probe_ov2.py
PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/probe_chatglm3_cpu.py
PYTHONPATH=D:\sylva_tools\python_libs python experiments/anchor-hallucination/build_fixtures.py
PYTHONPATH=D:\sylva_tools\python_libs python experiments/anchor-hallucination/make_figs2.py
```
