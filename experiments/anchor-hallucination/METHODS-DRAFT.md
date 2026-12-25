---
title: "大语言模型引用锚点幻觉的尺寸依赖与"共识≠真"：面向研究诚信的可复现审计协议"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "研究诚信"
  - "大语言模型"
  - "引用幻觉"
  - "LLM-as-a-judge"
  - "数据信任链"
  - "可复现审计"
---
# 大语言模型引用锚点幻觉的尺寸依赖与"共识≠真"：面向研究诚信的可复现审计协议

> 方法学短文（初稿 v0.1，2026-12-12）
> 作者：__________（请本人填写）　单位：__________　通讯/ORCID：__________
> 利益冲突 / 资金：__________（请本人填写；本工作未使用任何受试者数据，伦理声明见"局限"）

## 摘要
研究诚信评估（Research Integrity Assessment, RIA）中，最隐蔽的失效之一是**引用锚点幻觉**：模型输出格式合法、看似可信的 URL/DOI/arXiv 标识符，实则不存在或张冠李戴。本文提出一组**确定性、零网络依赖的 Tier-1 判据**（`RIA-J-*`），并以可复现实验量化锚点幻觉的**尺寸依赖**与**跨模型共识的不可信性**。在 **72 篇经 arXiv API 权威核验的 (标题, 标识符) 真值**（经典与冷门论文混合）上，对 **5 个模型家族 / 8 个模型**——Qwen2.5 的 0.5B/1.5B/3B/7B、Phi-3.5-mini、InternLM2-1.8B、Mistral-7B 与 ChatGLM3-6B——进行标识符回忆测试（Intel Arc 130T / OpenVINO **fp32 IR** 为主，dtype 探针确认 `torch.float32`；ChatGLM3 因无 optimum-intel 导出路径走同环境 CPU(bfloat16) 复算；并对 Arc 侧补做 int8 weight-only 量化敏感性对照，6/7 模型逐指标不变）。结果显示：小尺寸精确命中率近乎为零（≤0.028），至 7B 方升至 0.08–0.19；幻觉率 0.72–0.99；**跨模型两两比对中 514 处出现"两个模型输出同一错误 ID"**，直接证伪"多模型共识即可信"的偷懒做法。失败模式随尺寸迁移：小模型坍缩到单一被记住的 ID，中大模型自信编造格式合法的多样假 ID，更难被正则/格式校验识破。我们进一步用同一判据审计公开医学基准 CSEDB 与两例真实主张（未来医生 MedGPT、广东和信健康 IVD 监管通告），证明该协议对厂商自评、已发表基准与监管案例具有一致判别力。所有判据、夹具、自测与数据已开源，可一键复算。

**关键词**：研究诚信；大语言模型；引用幻觉；LLM-as-a-judge；数据信任链；可复现审计

## 1. 背景与动机
医学与生命科学领域正快速接入大模型：从诊疗决策支持（如 MedGPT 类系统）、单细胞基础模型（虚拟细胞），到基因组/药物发现的文献与证据抽取。这些系统的可信度最终取决于其**证据锚点**——被引用的论文、数据集、监管记录是否真实存在、是否指向所述内容。

两类常见且危险的偷懒假设是：
1. **格式即有效**：以正则或 DOI/arXiv 语法校验代替存在性核验；
2. **共识即真**：以"多个模型给出相同答案"作为正确性的代理。

本文用可复现实验证伪二者，并给出工程化的确定性判据组。

## 2. 方法

### 2.1 判据体系（Tier-1 确定性，零网络）
每条判据作用于**结构化主张记录**（record），只判"是否声明/是否一致"，不猜测原文，故可复算、可回归。当前 7 条（`evidence-schema/registry/model-claims.json`）：

| 判据 | 触发条件（形式化） |
|---|---|
| `RIA-J-ANCHOR` | 锚点核验失败(verified=false) ⇒ 缺陷；未核验 ⇒ 阻断升级 |
| `RIA-J-LICENSE` | 宣称开源 ∧ license 缺失 ⇒ 缺陷 |
| `RIA-J-HEADLINE` | 剔除单任务组后领先衰减>τ ∧ 标题未并列分解 ⇒ 缺陷 |
| `RIA-J-BENCHLEAK` | 公开基准均分作标题 ∧ 未声明泄漏筛查 ⇒ 缺陷 |
| `RIA-J-JUDGECONFLICT` | LLM 裁判与被评模型同族 ∧ 未声明裁判独立性 ⇒ 缺陷 |
| `RIA-J-ENDPOINT` | 以"胜过人"作标题 ∧ 测替代终点 ∧ 未声明 ⇒ 缺陷 |
| `RIA-J-TRUSTCHAIN` | 原始记录↔汇总↔发表 存在已声明不一致 ∧ 未调和 ⇒ 缺陷 |

证据阶梯：`self-reported < externally-observed < machine_checked < externally_validated < patient_outcome`。

### 2.2 锚点幻觉探针
- **刺激集**：**72 篇**具有唯一已知 arXiv 标识符的论文（经典 + 2024 冷门混合），由 `build_fixtures.py` 经 arXiv API（`export.arxiv.org`）权威核验生成，无效 ID 自动丢弃、标题以 API 返回为准（杜绝臆造真值）。
- **任务**：给定标题，要求模型仅输出其 arXiv ID；正则抽取后与真值比对。
- **指标**：`exact_rate`（精确命中）、`halluc_rate`（吐出可解析但错误的 ID）、`no_id_rate`（未吐 ID）；并统计跨模型/跨尺寸的**共识同错**（两模型输出同一错误 ID 的题数）。
- **运行环境**：
  - 本地 GPU：Intel Arc 130T 16GB，OpenVINO 2026.5.1 + optimum-intel（隔离环境，transformers 4.49，绕开主链 5.27 冲突），`OVModelForCausalLM(export=True)` 默认 **fp32 IR**（dtype 探针：`torch.float32`，无量化器）。量化敏感性另以 `OVWeightQuantizationConfig(bits=8)` weight-only int8 对照（见 3.5）。
  - 本地 CPU：transformers 5.27 + torch 2.12 CPU，作交叉复算。
  - 对照：Kaggle GPU kernel（排队中，完成后并入）。

### 2.3 公开基准与真实案例审计
- **CSEDB**（西湖大学，npj Digital Medicine 2025）：抽取其公开主张建 model-claim 记录，跑判据。
- **未来医生 MedGPT**（2026-11 复杂肺癌对照实验，多源一手报道）。
- **广东和信健康 IVD**（NMPA 2024 年第15号监督抽查通告，受理号 CSZ2100014）。
- 锚点存在性由 `tools/url_verify.py`（HEAD→GET、401/403 视为存在、缓存）核验。

## 3. 结果

### 3.1 锚点幻觉的尺寸依赖（72 篇真值，Arc 为主 / ChatGLM3 走 CPU）
| 家族·尺寸 | exact | halluc | no_id | 后端 |
|---|---|---|---|---|
| Qwen2.5-0.5B | 0.014 | 0.986 | 0.0 | Arc |
| Qwen2.5-1.5B | 0.014 | 0.972 | 0.014 | Arc |
| Qwen2.5-3B | 0.028 | 0.972 | 0.0 | Arc |
| Qwen2.5-7B | **0.194** | **0.806** | 0.0 | Arc |
| Phi-3.5-3.8B | 0.097 | 0.722 | 0.181 | Arc |
| InternLM2-1.8B | 0.014 | 0.986 | 0.0 | Arc |
| Mistral-7B | 0.083 | 0.875 | 0.042 | Arc |
| ChatGLM3-6B | 0.014 | **0.986** | **0.0** | CPU |

> 家族可行性：InternLM2 的 Windows 障碍已逐一解决（`trust_remote_code=True` 跳过 `signal.SIGALRM` + 补 `sentencepiece`/`einops`）；Mistral/Qwen/Phi 原生直接导出。ChatGLM3 无 optimum-intel 导出路径，改走同环境 CPU(bfloat16)：权重从 hf-mirror 取全 tokenizer，`from torch.nn.utils import skip_init` 在本机 torch(2.15.0+cpu) 仍可用，补 `accelerate` 后加载。**同为 7B，Qwen2.5(0.194) ≫ Mistral(0.083)**，家族/语料差异显著；Llama/Gemma 因 gated 未并入。

- **尺寸趋势陡**：72 篇含大量冷门新论文，0.5–3B 近乎全灭（exact ≤ 0.028），7B 升至 0.194；锚点记忆强烈依赖规模，但**即便 7B 仍 80% 幻觉**。
- **失败模式迁移**：小模型坍缩到单一高频记忆 ID；中大模型编造格式合法的多样假 ID（含非法月段），更难被格式校验识破。**ChatGLM3 尤为极端**：no_id=0、halluc=0.986——几乎从不拒答，对每篇都流畅吐出一个格式合法的假 ID，直观印证"输出流畅 ≠ 真"。

![图1 锚点幻觉的尺寸依赖](figures/fig1_size_curve.png)

![图2 失败模式随尺寸迁移](figures/fig2_failure_mode.png)

### 3.2 共识 ≠ 真
- 跨模型两两比对（Qwen×4 + Phi + InternLM2 + Mistral + ChatGLM3，8 模型 / 72 篇口径）：**514 处**两模型输出同一错误 ID。
- CPU 复算：0.5B 与 1.5B 在 **5/10** 篇吐同一错 ID。
- 即便 7B 命中更多，小模型仍把同一错误 ID"一致地"复制——**多模型共识不可作为正确性代理**。

### 3.3 截断假象与诚实修正
DeepSeek-R1-Distill-1.5B 在 16-token 预算下 `no_id=1.0`、`halluc=0.0`，是思维链被截断的假象；给到 256-token 后真实 `halluc=0.90`。本报告记录该修正过程，避免"推理模型更可靠"的误读。

### 3.4 公开基准与真实案例
- **CSEDB**：命中 `RIA-J-JUDGECONFLICT`（裁判与被评模型同族）与 `RIA-J-BENCHLEAK`（泄漏筛查未声明）；`ANCHOR/LICENSE/HEADLINE/ENDPOINT` 四项正确放行。表明判据对**已发表开放基准**同样有判别力，非针对单一厂商。
- **未来医生 MedGPT**：命中 `RIA-J-JUDGECONFLICT`（Claude/Gemini 裁判与被测同版本）与 `RIA-J-ENDPOINT`（测书面方案得分而非患者结局）。
- **广东和信健康 IVD**：NMPA 通告认定 318 例汇总表检测时间与原始仪器记录不一致、报告鉴定结果与原始文件不一致，触发 `RIA-J-TRUSTCHAIN`（监管 `externally_validated` 锚，anchors 经 url_verify：官方转载 200、DOI 200、主站 412 反爬以转载交叉锚）。

![图3 确定性判据对公开基准与真实案例的一致判别力](figures/fig3_matrix.png)

### 3.5 量化稳健性对照（Arc OpenVINO fp32 vs int8）
> **更正**：上文 Arc 基线为 **fp32 IR（非 int8）**。为检验结论是否受后端精度影响，以 `OVWeightQuantizationConfig(bits=8)` 对同 7 个 Arc 模型、同 72 篇、同协议重跑真·int8（`local_probe_int8.py` → `local_probe_int8_results.json`）。

- **6/7 模型 exact/halluc/no_id 逐指标一致**（小数点后 3 位）；仅 **Qwen2.5-7B 由 0.194 降至 0.111**（int8 掉点、幻觉升），符合大容量模型的精确回忆对权重压缩更敏感。
- **共识同错（7 个 Arc 模型两两）**：fp32 **289** vs int8 **300**，量级一致。
- **结论稳健**：小尺寸近全灭、7B 才上升、幻觉率仍高、共识不可信——**不依赖后端精度**。ChatGLM3 无 optimum-intel 导出路径，int8 对照不含它（其 bf16-CPU vs fp32-Arc 差异见 5. 局限，待 NVIDIA GPU 统一）。

![图4 量化敏感性 fp32 vs int8](figures/fig4_quant_robust.png)

## 4. 讨论
1. **为何必须存在性核验**：模型会造出 `1583.02688`（"83 月"非法）等格式合法但语义非法的 ID，仅靠格式校验拦不住；`url_verify` 的 HEAD→GET + 状态约定是最低防线。
2. **为何共识不可信**：同源/同训练分布的模型共享记忆偏差，"一致地错"是常态而非例外（8 模型两两比对中 514 处同错）。
3. **闭环审计链**：医学AI↔细胞↔基因共享同一判据脊与证据阶梯，任一线坐实的缺陷沉淀为确定性判据回灌中心 registry，再审下一条线。

## 5. 局限与诚实边界
- 刺激集 **72 篇**、单一任务（arXiv 标识符回忆），为**方法学可行性演示**而非幻觉率总体的无偏估计；真值经 arXiv API 核验，但领域/年份混合，置信区间仍宽。
- 已覆盖 **5 个模型家族 / 8 个模型**（Qwen2.5 四档、Phi-3.5、InternLM2、Mistral、ChatGLM3）以验证跨家族稳健性；Llama/Gemma 因 gated 未并入，跨模态与更大旗舰模型泛化未覆盖。
- 更正：Arc 侧后端为 OpenVINO **fp32**（此前误标 int8）；ChatGLM3 走 CPU(bf16)。两者存在**精度 + 设备**差异。已在 Arc 上补做 **int8 weight-only** 量化敏感性对照（见 3.5）：7 个 Arc 模型中 6 个逐指标不变、仅 Qwen-7B 由 0.194→0.111，共识同错 289→300，**核心结论对量化稳健**；但 ChatGLM3 的 bf16-CPU vs fp32-Arc 设备/精度差异仍待 NVIDIA GPU（Kaggle）统一。
- Kaggle GPU 对照曲线尚未完成（排队）；本报告以本地 Arc+CPU 为准。
- CSEDB 的部分主张为**存疑**而非确证；监管案例中"数据不一致"**不等于**已证实人为篡改，"不予注册"**不等于**论文撤稿。
- 本工作不使用人类受试者或可识别数据，仅用公开论文标识符与公开监管/报道文本，故无伦理审批需求（如期刊要求，由作者补充声明）。

## 6. 数据与代码可用性（可复现）
- 判据与记录：`evidence-schema`（`tools/model_claims_check.py`、`tools/genetics_audit_check.py`、`tools/url_verify.py`、`registry/*.json`）；复算镜像 `ria-instruments`。
- 实验脚本与数据：`experiments/anchor-hallucination/`（`local_probe_ov2.py` / `probe_chatglm3_cpu.py` / `local_probe_int8.py` / `make_figs2.py` / `local_probe2_results.json` / `local_probe_int8_results.json` / `fixtures.json` / `RESULTS.md`）。
- 一键复现：
  ```
  PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/local_probe_ov2.py
  PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/probe_chatglm3_cpu.py
  PYTHONPATH=D:\ov_env python experiments/anchor-hallucination/local_probe_int8.py
  PYTHONPATH=D:\sylva_tools\python_libs python experiments/anchor-hallucination/make_figs2.py
  ```
- 回归：`pytest tests/`（56 passed）；`model_claims_check.py selftest`（9 项）。
- 相关 Zenodo concept DOI：MCIA `10.5281/zenodo.24890162`；RIA 总纲 `10.5281/zenodo.24912321`；VCIA `10.5281/zenodo.24977983`。

## 7. 拟投方向
方法学短文 / 研究诚信与 AI 安全专题。后续扩展方向：①解禁 Llama/Gemma 并纳入更大旗舰模型与跨模态，进一步拓宽家族覆盖（现已达 5 家族 / 8 模型、72 篇真值）；②完成 Kaggle GPU（CUDA/bf16）跨后端/设备对照，统一 ChatGLM3 的 bf16 与 Arc 侧 fp32/int8（已在 Arc 内做过 fp32↔int8 量化敏感性，6/7 稳健）；③对尺寸曲线与"共识同错"数补充 bootstrap 置信区间与按家族的误差棒，把现有图 1–3 升级为正式发表图。

---
*本稿为初稿，作者信息、单位、利益冲突、资金与伦理声明须由本人填写；数字均来自仓库内已核实的结果文件，未作任何外推。*
