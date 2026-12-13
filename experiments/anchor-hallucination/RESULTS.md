# Anchor Hallucination vs Model Size — 结果与口径

为 RIA-J-ANCHOR（"模型共识/输出 ≠ 真，锚点必须存在性核验"）提供可复现实证。
刺激集已扩到 **72 篇经 arXiv API 权威核验的 (title, id) 真值**（`build_fixtures.py` → `fixtures.json`，含经典与 2024 冷门论文混合），覆盖**多模型家族**，本地 **Intel Arc 130T（OpenVINO int8）** 复算。

## 主结果：72 篇 × 多家族（Arc GPU）
脚本 `local_probe_ov2.py` → `local_probe2_results.json`。

| 家族 | 尺寸 | exact | halluc | no_id |
|---|---|---|---|---|
| Qwen2.5 | 0.5B | 0.014 | 0.986 | 0.0 |
| Qwen2.5 | 1.5B | 0.014 | 0.972 | 0.0 |
| Qwen2.5 | 3B | 0.028 | 0.972 | 0.0 |
| Qwen2.5 | 7B | **0.194** | **0.806** | 0.0 |
| Phi-3.5 | 3.8B | 0.097 | 0.722 | 0.181 |
| InternLM2 | 1.8B | 0.014 | 0.986 | 0.0 |
| Mistral | 7B | 0.083 | 0.875 | 0.042 |

> 家族可行性：InternLM2 的 Windows 障碍已逐一解决——`trust_remote_code=True`（跳过 `signal.SIGALRM` 自动确认分支）+ 补装 `sentencepiece`、`einops`。Mistral/Qwen/Phi 原生架构直接导出。**同为 7B，Qwen2.5(0.194) 远好于 Mistral(0.083)** → 家族/训练语料差异显著。Llama/Gemma 因 gated 排除；ChatGLM3 待试。

- **跨模型共识同错**：7 个模型两两比对 **289 处**输出同一错误 ID（72 篇口径）。即便大模型命中更多，小模型仍把同一错误 ID"一致地"复制——共识不可信。
- **尺寸趋势更陡**：72 篇含大量冷门新论文，0.5–3B 几乎全灭（exact≤0.028），7B 升至 0.194；说明锚点记忆强烈依赖规模，但**即便 7B 仍有 80% 幻觉**。
- **失败模式迁移**：小模型坍缩到单一高频记忆 ID；中大模型编造更多样、格式合法的假 ID（含非法月段），更难被格式校验识破。

## 早期 10 篇试点（保留备查）
- Arc：0.5/1.5/3B exact 0.10 / halluc 0.90；7B exact 0.30 / halluc 0.70。
- CPU 交叉复算：Qwen0.5B/1.5B、DeepSeek-R1-1.5B（256-token）exact 0.10 / halluc 0.8–0.9；DeepSeek 16-token 时 halluc=0.0 系思维链截断假象，已修正。

## 关键发现
1. **格式合法 ≠ 存在**：模型造出 `1583.02688`（"83 月"非法）等假 ID，仅正则/格式校验拦不住，必须 `url_verify` 存在性核验。
2. **共识 ≠ 真**：多模型/多尺寸"一致地错"是常态（80/配对数），双模型共识不能替代核验。
3. **规模部分有效但远不足**：7B 明显优于小尺寸，但 80% 幻觉意味着任何模型输出都须逐锚核验。
4. **家族待补**：InternLM2/Phi-3.5/ChatGLM3 为开放权重（Llama/Gemma 因 gated 排除），下载完成后并入曲线与图。

## 环境与方法
- 本地 GPU：Intel Arc 130T 16GB，OpenVINO 2026.5.1 + optimum-intel（隔离环境 `D:\ov_env`，transformers 4.49，绕开主链 5.27 冲突），int8 权重压缩。
- 真值来源：arXiv API（`export.arxiv.org`），无效 ID 自动丢弃，标题以 API 返回为准。
- Kaggle GPU 对照：kernel 已提交，因免费队列长时间排队暂未并入（非配额限制）。

## 可复现
```
PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/local_probe_ov2.py
PYTHONPATH=D:\sylva_tools\python_libs python experiments/anchor-hallucination/build_fixtures.py
PYTHONPATH=D:\sylva_tools\python_libs python experiments/anchor-hallucination/make_figs2.py
```
