# 44 · 内核盘点：RIA/Lean 之外能辅助仿真的验证语言与工具（2026-12）

> 目的：为 docs/43 的 `registry/kernels.json` 提供选型依据。回答的问题很具体——
> **"除了 Lean 判结构、RIA 判统计，还有什么语言/工具能对我的仿真与数值工作给出机器可验的判定？"**
> 状态标注：✅=2026-12 联网核实；📚=稳定知识（版本细节从略）；决策列 = adopt（现在接）/ evaluate（试点）/ defer（观望）/ skip。

## 1. 数值验证核（仿真误差、浮点正确性——你被 α 拟合与 19% b₁ 咬过的地方）

| 工具 | 家族 | 能判什么 | 仿真适配 | 状态 | 决策 |
|---|---|---|---|---|---|
| **FloatSpec**（Lean 4） | Flocq 的 Lean 移植 | IEEE-754 算术、舍入、误差界；Hoare 三元组规格；VCFloat 式误差界层 | **同栈**：你的 Lean 4.37 基座直接长出新数值核；v0.7.0 无 sorry/项目公理（依赖 Mathlib） | ✅ 2026-12 | **adopt**（M1 首选） |
| Flocq 4.0 + Gappa + CoqInterval | Rocq（原 Coq） | 同上 + 自动区间证明；Rocq Platform 9.x 一键装 | 生态最成熟（CompCert 用的就是这套） | ✅ Rocq 9.1/平台 2025-08 | evaluate（多语言策略时再上） |
| **VerificationWithJulia**（SciML 系） | Julia 区间/仿射算术 | 数值算法（ODE 求解器、优化）的可靠性证明 | 若仿真走 Julia 栈，这是唯一"验证即库"路线 | 📚 | evaluate |
| MetaGappa / Sollya | 独立 | 多项式近似误差界自动证明 | 定点/查找表设计 | 📚 | defer |

## 2. 混合系统/物理核（ODE、控制、"仿真的物理部分"）

| 工具 | 家族 | 能判什么 | 仿真适配 | 状态 | 决策 |
|---|---|---|---|---|---|
| **KeYmaera X**（CMU LSL） | 微分动态逻辑 dL | 混合程序（离散+连续）的安全/活性；ODE 不变式、微分切割 | **直接对口**：2026 年 SEFM 有 Autoware 控制器验证、TUM "Zonotope→Proof Certificate" 把**数值可达集算出的紧凑见证交给 dL 内核验证**——衡证据模式已被独立实现；PyPI `keymaerax` 提供 agent 用 REST 封装（Docker，~2min 启动开销） | ✅ 2026-12 | **adopt**（M2，Docker） |
| Isabelle/HOL | 高阶逻辑 | 完备实闭量消（2023 形式化）、Pegasus 连续不变式、ACAS X 碰撞回避先例 | 数学库深度仅次于 mathlib；QE 完备性是硬实力 | ✅ 论文族 2025-26 | evaluate |
| dReach / C2E2 | 混合系统 BMC/可达 | 数值反例搜索（找 bug 不证安全） | 与 KeYmaera 互补（找 vs 证） | 📚 | defer |

## 3. 概率/随机核（你的流行病学仿真、urban-rural-cluster-sim、随机过程）

| 工具 | 家族 | 能判什么 | 仿真适配 | 状态 | 决策 |
|---|---|---|---|---|---|
| **Storm** | 概率模型检查 | CTMC/MDP/POMDP 的概率有界时序性质（"感染概率 ≤0.3 @t=30"） | **直接对口 RIA 流行病学层**：把"仿真跑出来 0.29"升级为"模型上可证 ≤0.3" | 📚（活跃维护） | **adopt**（M2 试点 SIR 小模型） |
| PRISM | 概率模型检查 | 同上（老牌，生态大） | 与 Storm 二选一即可 | 📚 | evaluate |
| QuickChick | Rocq | 定理级随机测试（反例搜索） | 轻量补充 | ✅ 平台内 | defer |

## 4. 过程/并发核（调度、协议、无死锁——含设备协议适配）

| 工具 | 家族 | 能判什么 | 仿真适配 | 状态 | 决策 |
|---|---|---|---|---|---|
| **TLA+ / TLC / Apalache** | 时序逻辑模型检查 | 并发/分布式算法规约（无死锁、不变式、精化） | 你的 dry_run→真机投递状态机、JobReceipt 五态、审批票据协议——**都是该被规约的对象** | 📚（AWS/微软工业级使用） | **adopt**（协议层，纸面小模型） |
| UPPAAL | 时限自动机 | 实时约束（"打印任务 30s 内必超时响应"） | 设备协议时限验证 | 📚 | evaluate |
| SPIN/Promela | 经典模型检查 | 同上较老 | 新工程不建议 | 📚 | skip |

## 5. 程序验证核（仿真代码本体的正确性）

| 工具 | 家族 | 能判什么 | 仿真适配 | 状态 | 决策 |
|---|---|---|---|---|---|
| **Dafny** | 验证型编程语言 | 函数级规约（前置/后置/不变式），编译到 C#/Go/JS/Python | **学习曲线最低的"写即证"**；roundtrip.py/ir_import 这类关键纯函数适合先迁 | 📚（MSR 活跃） | **adopt**（关键纯函数试点） |
| Why3 + Alt-Ergo/Z3 | WP 平台 | 分离验证条件→SMT | 算法级（有 SPARK 后端可到 Ada/C） | 📚 | evaluate |
| CBMC / ESP | C 有界模型检查 | C 代码内存安全+断言 | enclosure/嵌入式 C | 📚 | evaluate |
| F*/VeriFast | 依赖类型程序验证 | 高阶规约 | 强但重 | 📚 | defer |

## 6. 硬件/RTL 核（garden-enclosure、固件）

| 工具 | 能判什么 | 状态 | 决策 |
|---|---|---|---|
| **SymbiYosys**（Yosys 系） | Verilog 断言/等价性（形式验证，开源综合栈同源） | 📚 | **adopt**（有 RTL 时） |
| Pono / AVR | 硬件模型检查（IC3/BMC） | 📚 | evaluate |

## 7. 建模仿真标准栈（Modelica/Simulink 一侧）

| 工具 | 能判什么 | 状态 | 决策 |
|---|---|---|---|
| OpenModelica | 多域物理建模（方程即仿真），开源 | 📚 | evaluate（若做具身/孪生线） |
| Design-Verifier | Simulink/Modelica 混合系统模型检查 | 📚 | defer |

## 8. 多内核互操作（"衡"的技术底座）

| 工具 | 作用 | 状态 | 决策 |
|---|---|---|---|
| **Dedukti / LF 框架** | 把不同证明助手（Coq/Lean/…）的形式化翻译到公共逻辑 | 📚（学术活跃，工程脆弱） | defer（MEL-0 用"平行回执"绕开翻译，不赌互操作） |
| proof-bridge / Hammer 系（coq-hammer、lean-auto） | 内核间引理互借、SMT 代理 | ✅ Rocq 平台含 coq-hammer(z3/e) | evaluate |
| SMT-LIB / Z3 / cvc5 | 所有核的公共有界底层——你的预筛器已是此模式 | 📚 | **adopt**（已有） |

## 9. 结论（三句话）

1. **有，而且不缺**——RIA/Lean 之外至少有 6 类成熟判定核能辅助仿真；其中 **FloatSpec（Lean 原生数值验证）、KeYmaera X（混合系统）、Storm（概率模型检查）、TLA+（协议）、Dafny（代码）** 五个与你的既有资产同构度最高。
2. **关键判断：不要翻译，要平行**。多内核最脆的路线是"统一逻辑互操作"（Dedukti 类），最稳的路线是 MEL-0 的"同一主张、多核独立出回执、格上融合"——TUM 的 zonotope→certificate 管线证明了这个模式在顶级实验室已经这么干了。
3. **每个新核都扩大可判定面，没有一个核能抬天花板**——这正是 docs/42 反谱系第 3 条和 tb_aggregation 的语言学后果：内核数量与外部验证之间，不存在加法。
