# 感知编程模块 · 可运行代码

R2「10 个独立组件」+ R4「验证与保证」+ R5「在线保证」+ R6「闭环完整性」+ R7「工程边界」+ R8「鲁棒可达性」+ R9「可达性数值可信度」+ R10「自适应可达性」+ R12「连续安全证书」+ R13「连续不变性 SDP 证书」+ R14「工程约束 SDP 证书」+ R15「证书类别的边界」+ R16「审查与改进」+ R17「非单调 Lyapunov 与证书保守性」+ R11「完整研究与实现（总装）」的十五层合并发行版。**R2–R12 零第三方依赖；R13/R14/R15/R16/R17 需 cvxpy + Clarabel/SCS，Python ≥ 3.9。**

## 一条命令

```bash
cd 感知编程模块_可运行代码
python run.py
```

默认执行 5 步：文件完整性 → R4~R17 各层实验 + R11 整合实验 → **879 项**单元测试（29 组）→ **二十八份** HTML 报告的 **342 个**数字校验 → 生成 `manifest.json`。脚本自己设置模块搜索路径，不需要配置 `PYTHONPATH`；R2–R12 不需要 `pip install`，R13/R14/R15/R16/R17 需 `pip install -r requirements-sdp.txt`。

> R9 的收敛曲线要跑 9 个网格 × 2 口径 × 7 次二分，单独重算约 2 分钟；`run.py all` 会包含这一步。

## 子命令

| 命令 | 作用 |
|---|---|
| `python run.py` | 全部（= `all`） |
| `python run.py experiments` | 重跑全部实验，刷新各层 `results*.json` |
| `python run.py test` | 只跑 879 项测试（29 组 discover：11+12+21+29+33+28+44+36+30+8+26+28+29+26+26+75+23+19+23+24+25+27+26+32+34+33+36+26+31+26+32） |
| `python run.py demo` | 十七层演示 |
| `python run.py mvp` | 跑一次产品 MVP 速率约束体检并生成报告 |
| `python run.py mvp-scan` | 设计空间扫描 + 参数敏感度诊断 |
| `python run.py mvp-batch` | 批量候选对比与择优（JSON/CSV） |
| `python run.py verify` | 比对二十八份 HTML 的 342 个数字与实跑结果 |
| `python run.py manifest` | 生成文件清单 + SHA-256 + 运行摘要 |

也可以单独运行各层脚本：

```bash
python perception_components/demo.py
python perception_validation/demo.py
python perception_assurance/demo_r5.py
python perception_resilience/demo_r6.py
python perception_boundary/demo_r7.py
python perception_robust/demo_r8.py
python perception_credibility/experiments_r9.py   # 重算 R9
python perception_credibility/demo_r9.py          # 读结果展示
python -m unittest discover -s perception_credibility -p 'test_*.py' -v
python perception_adaptive/demo_r10.py
python -m unittest discover -s perception_adaptive -p 'test_*.py' -v
python perception_certificate/experiments_r12.py      # 重建 R12 报告
python perception_sdp/experiments_r13.py              # 真实 SDP 合成 + 独立复核
python perception_sdp_engineering/experiments_r14.py  # 工程约束增广 SDP + 消融
python perception_switching/experiments_r15.py        # 三方向证伪 + 归因 + 完整搜索
python perception_review/experiments_r16.py           # 复核 R15 + 收敛验证 + 切换枚举
python perception_multistep/experiments_r17.py        # N 步 SOS + 凸松弛 + 独立复核
python perception_module/experiments_r11.py          # 重建完整研究总报告
python perception_module/demo_r11.py
python -m unittest discover -s perception_module -p 'test_*.py' -v
```

## 目录

```
run.py                            唯一入口
manifest.json                     由 run.py 生成
requirements.txt                  无第三方依赖
感知组合的验证与保证.html          R4 定稿（单文件，内嵌 SVG）
感知在线保证_R5.html              R5 定稿
感知闭环完整性_R6.html            R6 定稿
感知工程边界_R7.html              R7 定稿
感知鲁棒可达性_R8.html            R8 定稿（含 R9 校订注记）
感知可达性数值可信度_R9.html      R9 定稿
感知自适应可达性_R10.html        R10 定稿
感知连续安全证书_R12.html        R12 定稿
感知连续不变性_SDP证书_R13.html  R13 定稿
感知工程约束下的SDP证书_R14.html R14 定稿
感知证书类别的边界_R15.html       R15 定稿
审查与改进_口径收敛与切换枚举_R16.html R16 定稿
非单调Lyapunov与证书保守性_R17.html R17 定稿
感知编程模块_完整研究与实现.html  R11 总报告（十五层收口）

perception_components/            R2：独立组件层（10 个组件 / 11 项测试）
perception_validation/            R4：验证与保证层（12 项测试）
perception_assurance/             R5：在线保证层（21 项测试）
perception_resilience/            R6：闭环完整性层（29 项测试）
perception_boundary/              R7：工程边界层（33 项测试）
├── reachability.py               网格化 viability kernel + 可恢复集 + ramp 检查
├── human_review.py               复核者疲劳/锚定/盲化 + kappa + 预算扫描
├── process_isolation.py          三架构 / 六类共模故障 / 独立心跳与重启
└── experiments_r7.py / demo_r7.py / test_r7.py / results_r7.json

perception_robust/                R8：鲁棒可达性层（28 项测试）
├── interval_reach.py             连续扰动区间传播 / 鲁棒核与可恢复集 / 辨识误差
├── experiments_r8.py / demo_r8.py / test_r8.py / results_r8.json
└── README.md

perception_credibility/           R9：可达性数值可信度层（44 项测试）
├── credibility.py                零宽修正 / 内外夹逼 / 9 网格收敛曲线 / 误差带
├── distributions.py              参数分布化的概率鲁棒不变核
├── extensions.py                 未建模动态敏感度 / 非线性传导
├── experiments_r9.py             六组实验 → results_r9.json
├── demo_r9.py / test_r9.py
├── results_r9.json
└── README.md

perception_adaptive/              R10：自适应可达性层（36 项测试）
├── adaptive_mesh.py              相位网格 / 分层加密判据 / 边界局部细化
├── uncertainty.py               分位数 / bootstrap / Wilson / Clopper–Pearson
├── invariant_proof.py            四条归纳 lemma / 浮点敏感性 / 证明证书
├── middleware_bridge.py          ROS 2 / Cyber RT 契约适配 + 7 类故障
├── joint_verifier.py             A→D→C 联合放行决策
├── experiments_r10.py            五组实验 → results_r10.json
├── demo_r10.py / test_r10.py
├── results_r10.json
└── README.md

perception_certificate/           R12：连续集合证书 / 混合剖分 / 误差上界（8 项测试）
perception_sdp/                   R13：真实 SDP 后端 / SOS 证书（26 项测试）
perception_sdp_engineering/       R14：工程约束 SDP / 消融 / 域量化（28 项测试）
perception_switching/             R15：三方向证伪 / 归因 / 可信可行性判定（29 项测试）
perception_review/                R16：复核与收敛 / 切换枚举 / 降级参数化（26 项测试）
perception_multistep/             R17：N 步 SOS / 凸包分析 / 独立复核（26 项测试）
perception_module/                R11：总装层（30 项测试）
├── facade.py                     统一门面 / 67 个指标 / 52 条跨层断言 / 24 条校订
├── experiments_r11.py            整合 → results_full.json + 完整研究总报告
├── build_report.py               文献去重 + 单文件 HTML 生成（内嵌 5 张 SVG）
├── demo_r11.py / test_r11.py
├── results_full.json             总报告全部图表的唯一数据来源
└── README.md
```

## 会看到什么

**R4**
```
α=0.10  经验界 0.7188 → 全局 conformal 0.8973 / 分组 0.8973
        组间覆盖极差 0.2863 → 0.0689
漂移    0.8966 → 0.7076 → 重校准 0.8954
故障    基线拦截 0.1250 → 加三层监视器 0.8750
降级    旁路告警 0.2500 → 接入强制降级 1.0000
```

**R5**
```
证书    35/35 判定正确，7 类原因码全部命中
传播    原生 0.9857（模态缺失分支丢证书）→ 强制补齐 1.0
语义    R4 数值层 0/20；R5 反证 15/15，冷启动注册内替换 5/5 诚实报告盲区
在线    静态长期覆盖 0.8517 / 漂移段 0.7300 / 恢复 176 帧
        ACI 0.9017 / 0.8900 / 恢复 10 帧，代价是最大宽度 3.4045
规范    5 条 → 15 个自动生成测试，原因码六字段完整 15/15
回归    20 节点 / 36 边 / 48 用例；局部 4 类减少 0.0625–0.4583，全量兜底 6 类
回放    一致性 1.0，篡改检出 1.0
```

**R6**
```
闭环    600 帧，标签缺失率 0.6450；5 种控制器观测覆盖全部虚高 0.0438–0.0749
        最坏连续未覆盖 15–16 帧（R5 开环仅 2–4），ACI 恢复 10 帧 / 静态 129 帧
语义    100 个四类 swap；F1 最优净收益 -50.66，漏报最优 -80.15
        净收益最优在中间 θ=0.45（-31.15）；7 个阈值净收益全为负
Monitor 七类故障 × 3 次：裸 0/21 → 故障容器 21/21
        差分 80/80 一致，重放 3 次摘要唯一
回切    8 类场景 8/8 正确；耦合 15 次回切 → 分轨 9 次，减少 0.4000
图自愈  v1 20/36/48 → 捕获抽象缺陷 → v2 22/44/56，最小回归 45 → 53
迁移    影子漏斗 168 → 96 → 31 → 12，反事实缺失率 0.9286
        7 类机制中 4 类未被受控实车覆盖
```

**R7**
```
可达性  816 硬安全格 → 不变核 645（0.7904）/ 可恢复集 736（0.9020）
        布尔门假阳性放行率 0.0980；16 个切换场景两种门判定不一致 8 个
临界    w_max 0→1.2 缓慢收缩，1.5 塌空；临界扰动界 1.3125–1.3281
离散化  nearest 0.9020 / envelope 0.6973；nw=3/5/7 结论完全相同
人在环  盲化准确率 0.8191 vs 非盲化 0.7553；原始一致率虚高 0.1915
预算    边际发现率 0.7 → 0；净收益倒 U，最优预算 200.0 → 359.36
进程    六类共模故障 × 3 次：0/18 → 9/18 → 18/18；重放 3 次摘要唯一
```

**R8**（对 R7 的四项自查；数字保留为历史记录，R9 有校订）
```
三档谱  0.9020（采样+标称）→ 0.7218（连续∀w+标称）→ 0.6250（连续∀w+鲁棒）
        严格档下 R 退化为 K（510=510 格）
临界界  采样 1.3193 vs 连续∀w 0.6006，比值 2.1966
伪影    5 个网格上临界界极差 0.8594，判为「不收敛」
辨识    W=0.60 时 1% 扰动界低估即塌空
传导    预算 120 下降 181.85；预算 200 下降 0.00
```

**R9**（复核并修正 R8）
```
零宽缺陷  W=0 时两口径本应重合，R8 报 590 vs 748 格，凭空多丢 0.1936
          修正后完全一致；三档谱中间档 0.7218 → 0.8824（+0.1605）
收敛曲线  网格 4941 → 30351 格点：outer 临界 0.6016 → 1.3984、
          sampled → 1.4922，夹逼带 0.7187 → 0.0938，经验收敛 = True
          R8 的「不收敛」是停得太早；2.1966 倍是粗网格伪影
工作点    W≈0.9161 在 41×31 塌空，81×61 起 outer_K 恢复到 0.5159–0.6165
误差带    纯相位平移极差 0.0；外逼近 pad 0→0.5 让临界从 0.6016 挪到 0.1016
分布化    平均 K 平滑 0.6999→0.5570，但 p≥0.95 面积在 spread≈0.08 整体塌空
          R8 贴临界的 W=0.60 设计点平均 K 只有 0.2812
动态      W=0.60 下 6/6 个未建模变体在 41×31 全塌空（设计点选在临界上的后果）
传导      容量 220 / 300 / 420 → 预算 200 下降 237.22 / 117.22 / 0.00
          R8 的「预算够就免费」依赖无限容量队列
```

**R10**（A 概率临界界 / C 中间件契约 / D 证明辅助；建立在 R9 修正结论之上）
```
有限网格  5 层临界 0.3969 / 0.2344 / 0.6031 / 1.0531 / 1.1031，极差 0.8687
          按 R9 判定属粗网格漂移，不再作为「不收敛」证据
方案 A    全 7 层 W05/W50/W95 = 0.0302 / 0.6016 / 1.1339（展宽 1.1037）
          细网格 5 层 0.6016 / 1.0031 / 1.1016；固定 41×31 仅相位展宽 0.0000
          n=24 全成功时 CP 下界仅 0.8575，不能用 CP≥0.95 定义安全界
方案 D    四条归纳 lemma 全过（K=510）；格点间漏洞 349；等价浮点写法
          让 17/240 判定翻转（0.0708），box 数值不等率 0.6684；无连续 barrier
方案 C    2 适配器 × 7 故障 × 3 seed：裸下游 6/42 → 门禁 42/42，各自命中原因码
联合      8 场景 release 0.1250 / 保留 0.1250 / 降级 0.1250 / hold 0.6250
          门禁全过仍只能 release_with_reservation（连续不变式未证明）
```

**R12**（连续状态集合上的区间归纳，零第三方依赖）
```
混合矩形剖分 + 精确区间像集 → cell 证书临界 0.6953（格点 1.8984）
554 个 rect 连续集合归纳零违例，格点误判为安全的连续点比例 0.7662
误差上界 O(h)；1499 个 rect 达到全细 4941 cell 的结论，省 69.7%
barrier 是分段常数集合指示函数：sos_constructed=False
```

**R13**（真实 SDP 后端验证连续不变性；唯一需要第三方依赖的层）
```
pip install -r requirements-sdp.txt      # cvxpy + clarabel/scs
cvxpy + Clarabel 解 LMI → 椭球二次 barrier B(y)=yᵀPy−1 + 显式 SOS Gram
主证书 W=0.60：LMI min 0.074168，40000 点一步采样 0 违例，proved=True
W_sdp = 1.037841；接回联合决策首次出现有证书支撑的 release
边界：只覆盖小椭球 E、固定线性反馈、无 du_max、离散时间动力学
```

**R14**（工程约束写进 SDP，量化证书红利）
```
增广状态 y=(p−2, v, u_prev)；u=Q(u*)=u*+q，nu=9 格点，|q|≤0.20
6×6 双扰动 SOS Gram（μ_w, μ_q）+ 7 组 Schur 补 LMI（含 du_max=0.55）
格点差结构紧化：|Δu*|≤0.55 ⟹ |Δu|≤0.40，无需额外预留量化裕度
W_sdp 1.037841 → 0.138281（−86.68%）；R13 的 W=0.60 工作点不可行
消融：无约束 0.846094 / 仅速率 0.728906 / 仅量化 0.457031 / 完整 0.138281
真实量化闭环速率/幅值/量化误差/H 违例全 0；解析椭球仅占 H 的 8.8%
边界：q 被当作对抗扰动（实为确定性锯齿），S-procedure 为充分条件
```

**R15**（证书类别的边界：证伪、归因与可信可行性判定）
```
三方向证伪  A 分区精确 q：单椭球同时容纳连续 u_prev 与离散 9 格点，几何矛盾
            B 切片切换 barrier：cell 内 u=g_i 为常数，A₂ 谱半径=1，无单步二次 Lyapunov
            C 椭球中心偏移：约束关于原点对称，c=0 已最优
方法论修复  λ·P 双线性导致的 DCP 违规曾被 except 伪装成「不可行」；
            classify_sdp_failure 拆成 dcp_violation / solver_error / infeasible / feasible，
            CLARABEL + SCS 交叉复验
敏感度      W_sdp(Q) 斜率 −2.9813；每 0.01 Q 吃掉 0.0298；du_max 放松后饱和于 0.4887
完整搜索    6 组 K × 19 点 λ → W_sdp 0.138281 → 0.160546（+16.1%），W=0.60 仍不可行
归因        86.68% 降幅只回收 2.48%；瓶颈是证书类别，不是网格密度
```

**R16**（审查与改进：复核 R15，只补它未覆盖的增量）
```
复核        三方向证伪、DCP 诊断、Q 敏感度、完整搜索界 0.160546 全部独立复现，不重复记账
收敛验证    9 / 19 / 37 点 λ：0.158203 → 0.160546 → 0.160546，末档差 0（R15 未验证）
切换枚举    81 种组合里只有 25 种可达（2×2+(nu−2)×3）；56 种不可达排除出通过率分母
            结构性 25/25 通过 + 12000 点 E 内采样 + 400 步真实量化闭环
模态可达    Schur 补 sup_E|u*|，证书域内只有 5 个格点可达，不是 9 个分区
降级策略    0.8W_sdp 固定阈值改成 α 参数化扫描，接 R10 分位数 / R4 conformal 上界
交付修复    run.py 已十三层而 facade / 总报告 / test_r11 仍十二层；本版统一为十四层
```

**R17**（非单调 Lyapunov：换验证范式，先钉死旧类别上界再实测新范式）
```
旧类别    凸包新增面 |u*+q|≤u_max 的 μ_s≈0 不活跃、分区代入 A_sw 谱半径=1；
          确认 0.160546 是单步二次椭球 + S-procedure 的结构性上界
换范式    N 步 SOS：只要求 V(y_N)≤1，Gram 维度 3+2N+1，N=1 严格退化回 6×6
结果      W_sdp(N)=0.159961/0.166992/0.175195/0.190430/0.204492/0.218555；
          较 R15 +36.13%，N≤6 未观察到饱和
代价      中间步 max V 升到 1.2162（越出 E）但顶点枚举零越 H、N 步末全部回 E；
          物理一致且 ∈E 初态下真实量化闭环采样零违例，但 LMI 未覆盖中间步速率约束
复核纠正  上一轮把「y3 强改格点却让初态跑出 E」的不物理构造误记成速率违例，
          本层补上初态筛选后纠正；采样全绿不等于形式化证明，仍是口径对照
```

**R11**（十五层收口，不新增算法、不重算、不改写历史数字）
```
统一门面  PerceptionModule：15 个阶段 / 67 个统一指标（带 source 路径）
跨层断言  30 条可失败断言全部通过；A08 验证 R10 与 R8 同网格口径一致，
          A10 禁止用有限网格结果否定 R9 的 201×151 收敛结论，
          A23–A26 校验 R15/R16 与统一门面的同源性，A27–A30 校验 R17 与十五层门面
校订链    13 条：R7→R8 收窄 / R8→R9 三条推翻一条收窄 / R9→R10 继承 /
          R11→R10 修正实现 / R14→R15 推翻两条改进方向 / R15→R16 复核并补入 /
          R16→R17 换范式并记账代价
文献去重  43 条，由脚本从各阶段报告自动提取（R15/R16/R17 不新增外部文献）
集成修复  R10 的 max_iter 40→50、二分上界 1.60→2.0 与 R7/R8 对齐；
          R16 把 R15/R16 一起纳入 facade / 总报告 / 断言 / 交付清单；
          R17 把新增层并入 run.py / facade / 总报告 / 校验链
交付      28 份校验报告 / 28 个代码包 + 1 个产品包（含 3 层）/ 879 项测试 / 342 项数字校验 / 逐文件 SHA-256
```

`verify` 逐项确认二十八份 HTML 里的 342 个数字与 `results*.json` 一致；所有随机过程使用固定 seed，重复运行结果确定。R9 的 `demo_r9.py` 与 `test_r9.py` 读结果文件，不重复执行耗时的收敛曲线。

## 研究充分性审查（R20）

`perception_sufficiency/` 首次离开单一合成配置，做 36 配置 × 5 结论的横向检验。
结论：**结构性代数结论跨配置稳健，机制性结论依赖证书与增益配套**；
21 条边界声明按证据分为 L1 已闭合 / L2 采样证据 / L3 开放，并给出停止判据。
配套报告为 `研究充分性审查与外部效度.html`（单文件、4 张内嵌 SVG）。

```bash
python perception_sufficiency/external_validity.py
python perception_sufficiency/build_sufficiency_report.py
```

该层留下的「回查 R19 达峰顶点诊断口径」已在 R21 闭合：四因子消融确认
两份口径与检验点定义都不同，R19 结论已改写为带成立域的条件陈述。
详见该层 README 与下方 R21 段。

## 口径冲突消解（R21）

R20 留下的待办「回查 R19 达峰顶点诊断的 P/W 口径」已闭合。
`perception_reconciliation/` 把 R19 与 R20 的 T3 冲突拆成四个可独立切换的因子
（P/W、y0、j 范围、d 构造），逐位复现 R19 四行诊断后做单因子与累计消融：

- **两者都不需要被推翻**：R19 检验盒子顶点（y0=0），R20 检验含 y0* 的完整达峰点。
- 主因是证书/工作点与检验点定义；`j_range`、`d_mode` 单独切换不改变结论。
- 额外解析事实：R19_like 口径下 min m_k 与 P 严格无关，是 W 的一维阈值现象，
  临界 W≈0.171370。
- 「结构性零兑现」已改写为带成立域的条件陈述，不再作为普适负结果引用。

```bash
python perception_reconciliation/reconcile.py
python perception_reconciliation/build_reconciliation_report.py
```

配套报告：`口径冲突消解_R21.html`（单文件、3 张内嵌 SVG）。详见该层 README。

## ZF 乘子可证性检验（R22）

按研究充分性审查的停止判据，第一次真正去推 R19/R21 两次点名的 L3 开放项
「完整 Zames–Falb 动态乘子」。`perception_zf/` 不跑 SDP、不扫描 W_sdp，
只检验 14 个 ℓ1 可采纳抽头配置在真实量化闭环上的合法性与达峰点切割能力：

- **仅 `h=0` 物理合法**（14 配置 × 400 轨迹 × j=2..6 = 2000 次检验），
  恰好退化为 R19 已有的一阶单调性 IQC；最坏违例 −0.12374927。
- 合法配置切割达峰点 **0/5**；horizon 从 6 扫到 20 违例率不趋零，
  **排除有限 horizon 边界伪影**。
- 根因：阶梯量化器单调但斜率无界，不满足 ZF 乘子定理的
  slope-restricted / bounded 条件。0.089687 头寸仍未回收。
- L3 清单中该路线由「开放」改为「已检验/证伪」，开放域收窄为
  精确多面体传播，并新增「量化器斜率松弛后重谈乘子」方向。

```bash
python perception_zf/zf_multiplier.py
python perception_zf/build_zf_report.py
```

配套报告：`ZF动态乘子可证性检验_R22.html`（单文件、3 张内嵌 SVG）。详见该层 README。

## 精确多面体可达集传播（R23）

R22 之后 L3 清单剩下的最后一条主路线。`perception_polytope/` 把量化残差
从「独立对抗扰动」还原为分区内确定性仿射函数，系统变成分段仿射（PWA），
凸多面体单元的一步像仍可精确传播；不跑 SDP、不扫描 W_sdp、不产出新证书。

- 主传播 N=6：单元 **5 → 235**、顶点 1880、累积速率峰值 0.36197116；
  R20 原条目写的「面数指数增长」第一次有了具体数字。
- 同方向集/同 W/同 N 对照：区间包络 0.42869093 → PWA 0.3835565，
  收益 **10.53%**；W 扫描有 2 点触发 MAX_CELLS=400 截断，截断一律不作证据。
- 方向集 |D|=26/38/50 峰值单调不增、展宽 0.00422271，说明外逼近方向集
  已接近饱和、不是主导保守性来源。
- 真实量化闭环佐证：2000 物理一致初态 × 20 步 **0 条越出 E**，
  max yᵀP_E y=0.94856754 —— 外逼近顶点出域不等于真实可达，
  **精确传播没有回收 0.089687 头寸**。

```bash
python perception_polytope/polytope_reachability.py
python perception_polytope/build_polytope_report.py
```

配套报告：`精确多面体可达传播_R23.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## ZF 乘子根因校准（R24）

复核 R22「完整 ZF 动态乘子已证伪」的归因：**负结果数值成立，但解释错了**。
`perception_zf_audit/` 用三次校准与一次干预实验把真因钉住：

- 阶梯量化器**属于** monotone bounded / sector [0,2] 类
  （单调违例 0、输出界 1.6、扇区比 1.997132）；ZF 定理不要求处处可微。
- R22 把 ℓ1 条件加在 `M_ZF` 上而漏掉固定因子 `(1−z⁻¹)`；
  等价点 `h=0 ↔ h'=(1.0,)` 逐位验证通过（Gram 差 1.67e-16）。
- 干预实验：把初态强制置零，标准 ZF 类 **14/14 全合法**；
  非零初态仅 **1/14**。真因是有限 horizon 齐次口径的**非零初态边界项**。

**根因改了，数值结论没变**：合法乘子仍只有 M=1−z⁻¹，达峰点切割 0/5，
**0.089687 头寸依旧未回收**。L3 条目由「证伪」重开为「条件可用」，
准入条件是补边界项修正或迁到 ℓ2 频域口径；新增开放项「边界项修正的解析闭合」。

```bash
python perception_zf_audit/zf_boundary.py
python perception_zf_audit/build_zf_boundary_report.py
```

配套报告：`ZF乘子根因校准_R24.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 信号配对的静态性判据（R25）

收口 R22→R24 的口径翻案链。`perception_signal_pair/` 用三次诊断把真因钉住：

- **R24 干预是退化**：零初态 `f≠0` 仅 4/2400 步、`mean|⟨Mv,Δf⟩|` 1.66e-04
  （基准 5.82e-02），所谓「14/14 全合法」是平凡解。
- **去退化干预反驳边界项**：`uprev0` 活跃度 0.510 却仍 2/14 合法，
  最坏 −0.560388（基准 −0.460849）。`v0zero` 合法升到 7/14 但活跃度掉到 0.226，
  说明退化会伪造合法性。
- **解析判据**：ZF 定理要求静态非线性；水平值对 45 箱极差全 0（静态），
  增量对 17 箱中 15 箱多值（均值 0.512262、最大 3.108462），逐点 sector 违例 0。
  R19 速率约束天然落在增量对上 → 只有 `h=0`（`M=1−z⁻¹`）成立。

R22 的 `(1−z⁻¹)` 因子是增量配对所必需（不是漏项）；R24 的「边界项」证据无效。
L3 由「条件可用」收敛为**结构性闭合**，准入条件改为「速率约束的水平值重述」。
**数值结论没变**：合法乘子只有 h=0、切割 0/5、0.089687 头寸未回收。

```bash
python perception_signal_pair/signal_pair.py
python perception_signal_pair/build_signal_pair_report.py
```

配套报告：`信号配对的静态性判据_R25.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 速率约束的水平值重述（R26）

实现 R25 给出的唯一有效准入条件。`perception_horizontal/` 把 ZF 乘子与
静态非线性对 `(v,f)` 全水平值配对，构造 `Q_h(z)=⟨M_hv,f⟩` 并写进
R18-SR 的 S-procedure：

- **准入确实实现**：400 轨迹 × j=1..6 下 **14/14 全合法**
  （R24 混合配对 1/14），活跃度 **0.512**，不是退化。
- **红利未兑现**：精确达峰点 **0/56 次切割**，Q_h 全 ≥0；
  ν 扫描给出**乘子无关性**（`g_ν(z*)` −0.046450 → −20.152093，
  Gram 最小特征值同步单调变负）。
- 由紧性引理 `g(z*)=β−bound<0` 与 `Q_h(z*)≥0`，`∀ν≥0` 仍不可证：
  精确上界 **0.596450** 不变、SR 界 **0.124727** 不变、
  **0.089687 头寸仍未回收**。

L3 的「速率约束的水平值重述」由新开放变为**已实现并闭合**；
R22→R24→R25→R26 四次口径翻案彻底收口。

```bash
python perception_horizontal/horizontal_restatement.py
python perception_horizontal/build_horizontal_report.py
```

配套报告：`速率约束的水平值重述_R26.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 产品 MVP：量化控制回路速率约束体检（0.3.0）

研究链已收敛为一个**可复用工具**，独立放在 `product_mvp/`，
不依赖 SDP 后端，仅 numpy + 标准库，一次体检约 2.3 秒。

- **输入**：12 项参数契约（dt / du_eff / Q / W / u_max / 增益 K / 迭代与采样配置），
  带范围、中文说明与错误码。
- **输出**：四档判定 `PASS / REVIEW / VIOLATION / RECALIBRATE`、
  依据数字、建议动作、JSON 与单文件 HTML 报告、可进 CI 的退出码
  （0 / 2 / 3 / 4）。
- **关键设计**：判定同时读 sound 上界与一步真实闭环 —— R32 已证明
  「上界超界 ≠ 真实违反」不是普遍规律（8/12），只报上界会误判。
- **0.2 增量**：`scan` 单维度扫描 + 单因素 ±10% 敏感度排序，
  输出档位迁移点、上界区间、最敏感参数与调整方向；
  `dt` 四点扫描逐位复现 R32（PASS/PASS/REVIEW/VIOLATION）。
- **0.3 增量**：`batch` 批量候选对比（JSON/CSV），分层择优与推荐方案；
  统一报归一化裕度并标注「跨 du_eff 绝对裕度不可比」；
  `--fail-on-worst` / `--require-pass` 可作 CI 门禁。
- **回归锚点**：默认参数逐位复现 R32 基准（上界 0.571259、
  一步真实 0.526189）；12 个配置的上界全部与 `results_external.json` 对齐。

```bash
python run.py mvp
python run.py mvp-scan                  # 设计空间扫描 + 敏感度
python run.py mvp-batch                 # 批量候选对比 + 择优
# 或
python -m product_mvp.cli run --params product_mvp/params.example.json --out out/
python -m product_mvp.cli scan --field dt --out out/
python -m product_mvp.cli batch --configs product_mvp/configs.example.json --out out/
python -m product_mvp.server --port 8765     # 本地表单 + JSON API + /scan
```

产品定义、范围取舍、验收指标与路线图：`产品MVP定义与验收.html`；
使用说明：`product_mvp/README.md`；89 项测试在 `product_mvp/tests/`。

**边界**：离线数值体检，不是形式化证明或安全认证材料；参数未做实测标定，
闭环为数值仿真、非硬件在环。

## 参数迁移带与外部效度检验（R32）

把上一轮「最小落地路径」的第一步做完：12 个参数配置上区分
结构性结论（可移植）与机制性数值结论（不可移植）。

- **迁移**：`Ap = A_A − outer(B_DU,e3)` 与 K 无关、PWA 上界 soundness，
  均 **12/12** 成立。
- **不迁移**：cap 版 rate± 恒截断 5/12、K3 闭合窗口 8/12；
  任何具体临界数、体积、闭合窗口位置都须按参数重跑。
- **收窄**：「上界超界 ≠ 真实违反」只在 8/12 成立；
  `dt=0.30 / du_eff=0.35 / Q=0.40 / W=0.50` 四个配置上确定性锯齿闭环
  **一步就真的越出 du_eff**。
- **自查修掉三处缺陷**（QSTEP 未随配置、上界只取单侧、格点吸附越出 β 域），
  soundness 从 9/12 变为 12/12。

```bash
python perception_external/external_validity.py
python perception_external/build_external_report.py
```

配套报告：`参数迁移带与外部效度检验_R32.html`（单文件、4 张内嵌 SVG）。
参数是典型工程设定而非实测标定，不是安全认证材料；详见该层 README。

## 控制律重构与约束松弛的等效代价（R30）

把 R29 写下的两条工程方向第一次真正做完，此前所有层 K 固定为 LQR3。

- **解析事实（本轮自查）**：`B_DU` 与 `H` 同向量，`u*=(e3−K)y` 使
  `Ap = A_A − outer(B_DU,e3)` **与 K 严格无关**（10 组检查最大差 0）。
  换增益只旋转约束法向、不改变 PWA 动力学，实为**约束几何重参数化**。
- **首个正向闭合窗口**：K3 扫描呈 U 形，`K3∈[0.90,1.00]` 时 cap 版
  `clipped=[]`（du_eff=0.55 下模板首次真正 sound 一步不变）；
  但体积 6.3432 → **1.4233（−77.6%）**，K3=1.05 立刻重新截断。
- **口径校正**：R29 报的「需放宽 +0.1925」是 free 不动点口径；
  cap 口径二分得真实临界 `+0.255762`（du≈0.805762），差 **+0.063262**。
- **头寸翻译**：0.089687 对应「额外速率预算 +0.255762」或
  「域体积 −77.6%」，两者都不免费，仍未回收。

```bash
python perception_gain/gain_reconfiguration.py
python perception_gain/build_gain_report.py
```

配套报告：`控制律重构与约束松弛的等效代价_R30.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 换证书域形状与根因收敛（R29）

把 R27 归因后「最有工程回报的下一步」真正做一遍：11 半空间多面体模板 +
精确顶点像法的不动点迭代。

- **统一缩放 α 证伪**：12 组全违例，α→0 时违例不趋零，趋于 `W|K·G|=0.050128`；
  精确顶点像法与 R23 外逼近法**逐位相同**（方向集含全部法向时外逼近在半空间上紧）。
- **模板不动点**：cap 版 rate± 恒被截断 → `du_eff=0.55` 的模板域不是 sound 一步不变；
  域体积 **6.3432** 反而小于椭球 E 的 **8.4826**（比 **0.7478**）；
  rate 自由时不动点要求放宽 **+0.1925**。
- **W 扫描 0.02→0.30**：需放宽量单调 `+0.132787 → +0.234460`，跨度仅 0.101673，
  W=0.02 时仍需 +0.1328，与扰动大小关系很弱。

**结论**：换形状不能回收头寸；根因由「证书域形状 + 约束本身」收敛为
**「量化反馈动力学与速率约束的结构不相容」**，0.089687 仍未回收。
工程上应转向约束松弛/控制律重构或真实闭环外部效度检验。

```bash
python perception_shape/template_invariance.py
python perception_shape/build_shape_report.py
```

配套报告：`换证书域形状与根因收敛_R29.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 方向分辨率收敛与保守性分离（R28）

把 R27 的开放项「更密方向集会收紧上界」做成能改变结论的检验：

- **解析地基**：E 上 |Ky| 精确支撑 `√(K P⁻¹ Kᵀ) = 0.549874`，
  距 du_eff=0.55 只差 −0.000126 —— 证书椭球贴着速率边界。
- **j=1 分解链闭合**：0.549874 −0.195014 +0.212815 = 0.567674（R18 对抗），
  +0.017508 = 0.585182（PWA），超 du_eff **+0.035182**。
- **方向集 28/40/52 扫描**：全局峰值完全平坦 0.585182，
  耗时 7.3 → 31.4 → 67.0s（**9.161×**），全部无截断；加密只轻微收紧 j≥2。
- **机制**：±K 行决定性给出 `sup|Ky| = |K|·max(hnew[i_+],hnew[i_−])`，
  `hnew(+K)=0.436775` 三档恒定，18 个检查点顶点法 = 支撑法。

结论：**加密在全局量上可回收 0**，R27「仍超 du_eff」不是数值分辨率伪影而是被加强；
|D|=26+±K 已是最优性价比点。顺带修复 R27「零第三方依赖」声明与导入链不符的缺陷。

```bash
python perception_resolution/resolution_bound.py
python perception_resolution/build_resolution_report.py
```

配套报告：`方向分辨率收敛与保守性分离_R28.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 量化一致性缺口与对抗松弛伪影（R27）

追问一个从未被检验的前提：R18 紧性引理的达峰点在真实量化闭环里可达吗？
`perception_quantization/` 给出正反两面：

- **解析上不可达**：`q_k = Q(v_k)−v_k` 是锯齿（单元内 `q=c−v` 线性下降、
  `q=−Q` 只在格点右边界、跨格点跳变 0.4），达峰点要求全取端点 ±0.2 连续 j 次，
  是零测度条件；残差 0.1356~**0.389683**，4 个 j 全部不可行。
- **但违反没消失**：同 P / 同 W / 同 j 的 PWA 传播（初始椭球换为 R17 主证书、
  方向集加 ±K、无截断 329 单元）给 |Ky| sound 上界，全局 **0.585182**
  仍超 du_eff=0.55 达 **+0.035182**；j=2 只回收 **0.020878**（3.50%）。
- **口径澄清**：R23 的「速率」是 |Δu*|（复算 0.489520 < 0.55），
  R18-SR 的 rate± 约束是 |Ky|，两者不同的线性形式，不能据此断言头寸可回收。

于是 0.089687 头寸里：乘子类 0（R26）、对抗松弛上限 0.020878、
剩余归因于证书域形状与约束本身 —— **头寸仍未回收**。

```bash
python perception_quantization/consistency_gap.py
python perception_quantization/build_gap_report.py
```

配套报告：`量化一致性缺口与对抗松弛伪影_R27.html`（单文件、4 张内嵌 SVG）。详见该层 README。

## 全包一致性审计

`run.py verify` 只比对 HTML 报告里的数字与 `results*.json`，看不到交付说明。
`audit_consistency.py` 补上这块：从 `results_full.json` 与 `manifest.json` 取真值，
做三组共 40 项机械化复核 ——

- **当前口径锚点**：README 命令表 / run.py docstring / 生成 HTML / 讲义 / 总装 README
  里的 879 项测试、342 项数字、52 条断言声明逐项对齐真值。
- **陈旧口径扫描**：按正则扫描旧版措辞（避免中文数字前缀造成的子串误报），
  只对明确历史语境的行与一份历史对照 README 豁免，并逐行记录理由。
- **结构完整性**：本地相对链接、目录锚点、内嵌 SVG、讲义讲次与习题编号连续性、
  代码地图重复项与目录存在性、manifest 覆盖与逐文件 SHA-256、
  results*.json 可解析、复现命令路径、代码包 README、交付完整性与跨层断言。

设计原则是**只守护、不改变口径计数**：不新增测试组、verify 锚点或跨层断言，
把 629 / 289 / 46 冻结成输入。审计插在 `run.py all` 末端，也可单独运行，
失败即非零退出。

```bash
python audit_consistency.py          # 输出 results_consistency.json
python build_consistency_report.py   # 重建《全包一致性审计.html》
python run.py audit                 # 同一审计的入口封装
```

## 口径与边界（重要）

- 残差是**合成数据**；模态误差尺度、注册 taxonomy、经验常数界、宽度预算、ACI 步长、约束阈值都是演示设定，不是标定结果。实验里把 `max_uncertainty` 放宽到 5.0、`max_latency_ms` 到 1000，只为让干净基线稳定通过，使「新增违规」只来自注入，**不是生产阈值**。
- conformal 的有限样本**边际覆盖**依赖校准集与留出集可交换；时序相关、场景泄漏、闭环采样与域漂移都会破坏它。R6 实测：闭环下观测覆盖系统性高于真实覆盖 0.0438–0.0749，最坏连续未覆盖 15–16 帧。ACI 保证的是**长期平均**覆盖，不等于单步保证。
- R6 的加权 conformal 前提是倾向得分已知、非负、可归一化且策略不改变条件结果；本仿真**不满足**，加权控制器只作对照，不宣称恢复保证。
- 语义 oracle 是**多源反证器**，不是真相源。R7 补上人在环口径：复核者是合成模型，疲劳/锚定/上下文系数是演示设定；Cohen's kappa 在 75/94 类别不平衡下被压缩，必须同报原始一致率。
- R7 的网格 DP 是**数值近似，不是形式化证明**；扰动只用有限采样点；可恢复集放宽为「标称轨迹收敛到不变核」。演示映射 `w_max = 0.35 × 预测集宽度` 不是标定结果。
- **R8/R9 进一步收紧边界**：区间包络是格点外逼近；「∀w」只相对该离散化与指定动力学族成立。R8 的 0.6006 与 R9 的 1.3984 都只是各自网格下的结果——**R9 证明的是「单点临界数不可信、必须报收敛曲线、夹逼带与判定参数」，不是给出了可信的临界常数**。外逼近判定口径 pad 从 0 到 0.5 就能让临界界挪动 0.5000，而物理系统完全不变。
- 辨识/参数分布是演示设定（R8 标量乘性失配；R9 截断正态+均匀、参数独立、`dt` 固定），不是从真实数据辨识出的后验；`p_K` 是频率估计，不是校准过的概率保证。未建模动态是降阶等效折算，不是完整 `(p,v,u_prev)` 状态扩展。
- 传导链的告警倍数按回切率线性放大（R8），去重率 0.35 / 容量档位 / 10% 升级比例（R9）都是演示设定；真实告警生成、去重与复核排队不是这个形式。R8 的「预算 200 完全吸收」依赖无限容量队列。
- **R10 沿用 R8 未修正的格点判定口径**，只为与 R8 的 510 格不变核逐位对照；绝对数值以 R9 修正为准，不用于工程放行。分辨率是设计选择而非随机变量，W05 是实现族上的保守统计量，不是物理失效概率。离散归纳检查依赖固定浮点契约，未构造连续 barrier function。中间件层是契约级进程内 mock，无 DDS/QoS 实现或跨主机时钟，门禁拦不住同进程崩溃级联。
- R7 的独立时钟用单调逻辑 tick 模拟，真实部署需要硬件单调钟或冗余时间源；进程级隔离不等于形式化验证。
- 最小回归的完备性只相对当前 DAG、抽象与故障模型成立；可达性结论相对动力学、扰动模型、网格分辨率与判定口径成立。
- **R11 总装层只做只读整合与交叉验证**：跨层断言覆盖「口径一致性」，不是「结论正确性」；校订链记录的是本原型内部的结论演进，不是外部同行评议结论。
- 十五层原型都运行在一台机器上：没有真实传感器、DDS/QoS 实现、参数辨识实验、硬件在环或形式化验证。所有覆盖率、净收益与检出率只对这套合成数据、这组故障目录、这份代码版本成立，**不是安全认证材料**。
- 2026 年的引用成果多为预印本或会议当期出版，最终元数据可能变化；资料检索截止 2026-11-18。R9 不新增外部文献，承重引用沿用 R7 的 16 条与 R8 的 12 条已核清单；未核实的报告编号与卷页在 R7/R8 稿内逐条标注。

## 阶段之间的关系

R4–R17 与 R11 收口互为前后阶段。**后稿对前稿的校订都显式列出，不静默改写历史数字**：R8 HTML 保留原数字并加校订注记指向 R9，R9 第 7 节列六条校订，R10 声明绝对数值以 R9 为准，R12 补连续集合证书，R13 接真实 SDP 后端升级为可微 barrier，R14 把 du_max 与 nu=9 写进 SDP，R15 实测证伪三条改进路线，R16 复核 R15 并把两层一起纳入总装，R17 换出 N 步非单调证书类别并记账形式化覆盖缺口；R19 之后的 8 次翻案（R21 成立域限定、R22 ZF 证伪、R24 根因校准、R25 静态性判据、R26 水平值重述、R29 归因收敛与外逼近紧性、R30 临界预算口径校正、R32 外部效度收窄）现已全部进入统一门面的 24 条校订链，由 A51 守护不断链；R2–R9 的源码与结果文件均未改动，R10 仅按 R11 集成结论对齐了迭代上限与二分上界。这样每一版的结论都能连同它的适用条件一起被引用。

## 依赖

R2–R12 仅使用 Python 标准库（`random` / `statistics` / `unittest` / `json` / `hashlib` / `argparse` / `subprocess` / `dataclasses` / `typing` / `math` / `multiprocessing`），无第三方依赖。R13/R14/R15/R16/R17 需真实半定规划后端：`pip install -r requirements-sdp.txt`（`cvxpy` + `clarabel` / `scs`）；缺失时 `run.py` 会跳过这五层的重算，使用随包 `results_r13/r14/r15/r16/r17.json` 继续校验，其余层照常运行。
注意「跳过重算」不等于「跳过测试」：`python run.py test` 的 R13–R18 与 R26 层测试会直接导入 SDP 后端，
缺依赖时这些层会报错；完整 879 项测试需先执行上面的 `pip install -r requirements-sdp.txt`。
这是运行环境前置条件，不是交付物缺陷（本轮在全新环境里先装依赖再跑，27 组全绿）。
