# 量化控制回路速率约束体检 · MVP 0.3.0

把 30 余层研究链里唯一「给定参数就能离线复现、不依赖实测数据与 SDP
求解器」的能力做成可复用工具：输入你的定点/量化控制器参数，
判断速率约束在最坏扰动下站不站得住，以及「上界超界」到底是真实违反
还是外逼近保守性。

**不是安全认证材料**，是离线数值体检。产品定义与范围取舍见
`../产品MVP定义与验收.html`。

## 快速开始

```bash
# 命令行（默认参数 = 研究基准，可复现 R32 的 0.5713 / 0.526189）
python -m product_mvp.cli example                       # 打印示例参数
python -m product_mvp.cli schema                       # 打印 12 项参数契约
python -m product_mvp.cli run --params product_mvp/params.example.json --out out/

# 本地 Web
python -m product_mvp.server --port 8765
# 打开 http://127.0.0.1:8765 ；JSON API：POST /api/analyze

# 测试
python -m product_mvp.cli scan --field dt --values 0.05,0.10,0.20,0.30 --out out/
python -m unittest discover -s product_mvp/tests -p 'test_*.py' -v   # 89 项
```

从总入口也可一键跑：`python run.py mvp`、`python run.py mvp-scan`、`python run.py mvp-batch`。

## 四档判定

| 档 | 条件 | 含义 | 退出码 |
|---|---|---|---|
| PASS | 上界 ≤ du_eff | 模板一步不变，sound 上界保证成立 | 0 |
| REVIEW | 上界 > du_eff，但一步真实未越限 | 外逼近保守性，建议加密方向集/换模板 | 0 |
| VIOLATION | 一步真实 > du_eff | 速率约束确实不成立，给出参数改进方向 | 2 |
| RECALIBRATE | 物理一致初态为空 | 输入互相矛盾，需重新标定 | 3 |

输入错误返回 4（`E_INPUT_TYPE` / `E_UNKNOWN_FIELD` / `E_FIELD_TYPE` /
`E_FIELD_INTEGER` / `E_FIELD_RANGE` / `E_Q_UMAX` / `E_TOL` / `E_BAD_JSON`）。
退出码契约让工具可直接进 CI。

## 参数契约

`dt` 控制周期、`du_eff` 速率限幅、`Q` 量化半步长、`W` 扰动界、
`u_max` 幅值上限、`K1/K2/K3` 增益、`iters` 迭代上限、`n_traj` 初态数、
`n_steps` 自由演化步数、`tol` 收敛阈值。每项有范围、中文说明与默认值，
见 `python -m product_mvp.cli schema`。

## 判定依据（研究链结论）

1. 换 dt/Q 整体重算动力学；`Ap = A_A − outer(B_DU,e3)` 与 K 解析无关。
2. `F(rate)` 是**一步后**在 rate 法向上的 sound 支撑上界（取双侧
   `max(rate+, rate−)`）；可比的是一步真实 `|KV·y'|`，
   **不是**多步自由演化峰值。
3. 「上界超界 ≠ 真实违反」不是普遍规律（R32：8/12），
   所以产品必须同时算上界与一步真实闭环。
4. 默认参数逐位复现 R32 基准配置：上界 0.571259、
   一步真实 0.526189、闭合窗口 2。

## 文件

| 文件 | 作用 |
|---|---|
| `schema.py` | 输入契约、默认值、错误码 |
| `core.py` | 分析引擎（vendored 3D H-rep 顶点枚举，不依赖其他层全局量） |
| `report.py` | 单文件 HTML 报告（2 张内嵌 SVG） |
| `cli.py` | 命令行与 CI 退出码 |
| `server.py` | 本地 Web 表单 + JSON API（http.server） |
| `scan.py` | 设计空间扫描、敏感度诊断、扫描报告（2 张 SVG） |
| `build_product_brief.py` | 生成产品定义与验收文档 |
| `tests/test_mvp.py` | 31 项体检测试 |
| `tests/test_scan.py` | 26 项扫描测试 |
| `tests/test_batch.py` | 32 项批量测试 |
| `batch.py` | 批量候选对比、分层择优、对比报告（2 张 SVG） |
| `configs.example.json` / `.csv` | 两种候选输入格式示例 |
| `params.example.json` | 示例参数 |

依赖仅 numpy + 标准库；单点体检约 1.6 秒、4 点扫描含敏感度约 4.8 秒。

## 0.2：设计空间扫描与敏感度

- `sweep(field, values)`：逐点体检，输出四档分布、上界区间、档位迁移点；
  扫描点跳过 K3 邻域（`include_k3_scan=False`），判定语义与单点完全一致。
- `sensitivity(frac=0.10)`：8 个字段 ±10% 单因素扰动，按 |Δ上界| 排序，
  给出最敏感参数、建议调整方向与能改变判定档位的字段。
- 接口：`cli scan`、`GET /scan`（HTML 报告）、`POST /api/scan`（JSON）、
  `run.py mvp-scan`；产物 `scan.json` + `scan_report.html`。
- `--fail-on-violation` 可让批量扫描直接进 CI 拦截。

验收锚点：`dt=0.05/0.10/0.20/0.30` 四点扫描的上界、一步真实与
`perception_external/results_external.json` 逐位对齐，档位为
PASS / PASS / REVIEW / VIOLATION，迁移 2 处。

## 边界

参数是用户输入的工程设定、**未做实测标定**；w 为合成 ±W 端点；
闭环为数值仿真、非硬件在环；不动点是 H-rep 模板下的数值启发式，
`cap_closed` 不等于形式化不变性证明；模型为 PWA 分区仿射双积分器，
非线性摩擦、时变量化、网络时延、多维输入均未纳入。
**不是形式化证明或安全认证材料。**

## 0.3：批量候选对比与择优

- `batch` 接受 JSON 数组（扁平 `{"label", "dt", ...}` 或嵌套
  `{"label", "params": {...}}`）、CSV（含 `label` 列）与
  `{"configs": [...]}` 包装，最多 24 个候选。
- 分层排序：**档位秩 → soundness → 归一化裕度 → 体积**（字典序，不是加权打分），
  给出推荐方案、档位分布、最坏档位退出码。
- 口径：跨 `du_eff` 的绝对裕度是不同尺子上的量，统一报归一化裕度
  `(du_eff−ub)/du_eff`；候选限幅不全相同时发出 `mixed_limits` 警告。
  实证：基准演示集里若误用绝对裕度，「放宽限幅」与「细量化」顺序会翻转。
- 接口：`cli batch`、`GET /batch`、`POST /api/batch`、`run.py mvp-batch`；
  产物 `batch.json` + `batch_report.html`（2 张 SVG）。
- CI：`--fail-on-worst` 按最坏档位返回 2/3；`--require-pass` 要求全部 PASS。

下一步：实测标定参数 + 硬件在环闭环对标（P1）。
