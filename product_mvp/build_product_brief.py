"""生成《产品MVP定义与验收.html》：从研究链到产品的范围分析。"""
from __future__ import annotations

import json
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(_ROOT, "产品MVP定义与验收.html")

CSS = """
:root{--paper:#faf9f6;--ink:#22262c;--muted:#5f6772;--faint:#8b9099;--line:#dcd8cf;
--accent:#1d4e6f;--ok:#2f6b52;--warn:#b0792c;--critical:#98472e;--panel:#f2f0ea}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei","WenQuanYi Micro Hei",sans-serif;line-height:1.78}
.wrap{max-width:1000px;margin:0 auto;padding:0 34px 76px}
header{padding:50px 0 24px;border-bottom:2px solid var(--ink)}
.kicker{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
h1{font-size:27px;margin:8px 0 8px}h2{font-size:20px;margin:32px 0 11px;padding-bottom:6px;border-bottom:1px solid var(--line)}
h3{font-size:15px;margin:20px 0 7px;color:var(--accent)}
p{margin:0 0 11px}.lead{font-size:15px;color:var(--muted)}
.small{font-size:12.5px;color:var(--muted)}
table{border-collapse:collapse;width:100%;font-size:13px;margin:9px 0 15px}
th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:var(--panel);font-size:12px}
figure{margin:15px 0}figure svg{width:100%;height:auto;display:block;background:#fff;border:1px solid var(--line)}
figcaption{font-size:12px;color:var(--muted);padding:7px 2px}
.note,.caution{border-left:3px solid var(--accent);background:var(--panel);padding:12px 16px;margin:14px 0;font-size:13.5px}
.caution{border-color:var(--critical)}
code{font-family:ui-monospace,Menlo,monospace;font-size:12px;background:var(--panel);padding:1px 4px}
pre{background:var(--panel);padding:14px;overflow-x:auto;font-size:12px;line-height:1.6}
.ok{color:var(--ok)}.no{color:var(--critical)}
nav.toc{background:var(--panel);padding:14px 20px;margin:22px 0;font-size:13px}
nav.toc ol{margin:6px 0;padding-left:22px}nav.toc a{color:var(--accent);text-decoration:none}
footer{margin-top:40px;padding-top:12px;border-top:1px solid var(--line);font-size:11.5px;color:var(--faint)}
@media print{.wrap{padding:0}nav.toc{display:none}}
"""


def svg_scope() -> str:
    W, H = 900, 330
    p = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="MVP 范围取舍">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>',
         '<text x="20" y="26" font-size="12" font-weight="700">'
         '从 30+ 层研究链里挑出唯一可产品化的能力</text>']
    left = ["契约/Envelope（R2）", "分组 conformal（R4）", "预测集证书（R5）",
            "闭环纠偏（R6）", "SDP barrier（R13/R14）", "ZF 乘子（R22–R26）",
            "等距机制图（Anatomy）"]
    right = ["参数契约与校验", "PWA 模板不动点", "一步真实闭环",
             "四档判定 + 建议动作", "单文件报告 / JSON", "CI 退出码"]
    p.append('<text x="30" y="60" font-size="11" font-weight="700" '
             'fill="#8b9099">研究链（保留为背景，不进产品）</text>')
    p.append('<text x="480" y="60" font-size="11" font-weight="700" '
             'fill="#1d4e6f">MVP（单一可复用流程）</text>')
    for i, t in enumerate(left):
        y = 78 + i * 32
        p.append(f'<rect x="30" y="{y}" width="380" height="26" rx="4" '
                 f'fill="#f2f0ea" stroke="#dcd8cf"/>')
        p.append(f'<text x="42" y="{y+18}" font-size="10.5" '
                 f'fill="#8b9099">{t}</text>')
    for i, t in enumerate(right):
        y = 78 + i * 36
        p.append(f'<rect x="480" y="{y}" width="380" height="29" rx="4" '
                 f'fill="#1d4e6f" opacity="0.10" stroke="#1d4e6f" '
                 f'stroke-width="1.3"/>')
        p.append(f'<text x="492" y="{y+20}" font-size="11" '
                 f'fill="#1d4e6f">{t}</text>')
    p.append('<path d="M420 180 L470 180" stroke="#1d4e6f" stroke-width="2" '
             'marker-end="url(#ar)"/>')
    p.append('<defs><marker id="ar" markerWidth="8" markerHeight="8" '
             'refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 z" '
             'fill="#1d4e6f"/></marker></defs>')
    p.append('<text x="20" y="312" font-size="10" fill="#8b9099">'
             '取舍依据：只有「给定参数 → 判断速率约束站不站得住」'
             '不依赖实测数据与形式化证明工具链，可在零依赖环境下离线复现。</text>')
    p.append('</svg>')
    return "".join(p)


def svg_flow() -> str:
    W, H = 900, 260
    p = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="产品数据流">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>',
         '<text x="20" y="26" font-size="12" font-weight="700">'
         '产品数据流与判定分叉</text>']
    nodes = [("参数 JSON/表单", 30), ("契约校验", 200),
             ("动力学重算", 370), ("模板不动点", 540),
             ("一步真实闭环", 710)]
    for i, (t, x) in enumerate(nodes):
        p.append(f'<rect x="{x}" y="70" width="150" height="56" rx="5" '
                 f'fill="#1d4e6f" opacity="0.10" stroke="#1d4e6f"/>')
        p.append(f'<text x="{x+75}" y="103" text-anchor="middle" '
                 f'font-size="11" fill="#1d4e6f">{t}</text>')
        if i < 4:
            p.append(f'<path d="M{x+152} 98 L{x+168} 98" stroke="#8b9099" '
                     f'stroke-width="2"/>')
    for i, (t, c) in enumerate([("PASS", "#2f6b52"), ("REVIEW", "#b0792c"),
                                ("VIOLATION", "#98472e"),
                                ("RECALIBRATE", "#1d4e6f")]):
        x = 40 + i * 215
        p.append(f'<rect x="{x}" y="172" width="190" height="44" rx="5" '
                 f'fill="{c}" opacity="0.12" stroke="{c}"/>')
        p.append(f'<text x="{x+95}" y="199" text-anchor="middle" '
                 f'font-size="12" font-weight="700" fill="{c}">{t}</text>')
    p.append('<path d="M785 128 L785 150 L135 150 L135 170" '
             'stroke="#8b9099" stroke-width="1.6" fill="none"/>')
    p.append('<text x="20" y="246" font-size="10" fill="#8b9099">'
             '判定同时读「上界」与「一步真实」：只报上界会把外逼近保守性'
             '误判成真实违反（R32：方向性仅 8/12 成立）。</text>')
    p.append('</svg>')
    return "".join(p)


def build(path: str = OUT) -> str:
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>产品 MVP 定义与验收</title><style>{CSS}</style></head>
<body><div class="wrap">
<header><p class="kicker">From research chain to product · MVP 0.3.0</p>
<h1>产品 MVP 定义与验收（0.3.0）</h1>
<p class="lead">把 30 余层研究收敛成一个<b>能给别人用</b>的东西：
量化控制回路速率约束体检。不是又一个证书层，而是把研究链里唯一
「给定参数就能离线复现、且不依赖实测数据与 SDP 求解器」的能力产品化。</p>
<p class="small">0.2 增量：设计空间扫描、参数敏感度诊断、批量趋势图与 Web/CLI 接口。
0.3 增量：批量候选配置对比（JSON/CSV）、分层择优、归一化裕度口径与 CI 门禁。
配套代码 <code>product_mvp/</code>；单文件、内嵌 SVG、
可离线打印。合成数据、单解释器、无硬件在环，不是安全认证材料。</p>
</header>

<nav class="toc"><h2>目录</h2><ol>
<li><a href="#s1">01 为什么是这个切口</a></li>
<li><a href="#s2">02 用户、场景与明确不做的部分</a></li>
<li><a href="#s3">03 判定语义与架构</a></li>
<li><a href="#s4">04 验收指标与实测结果</a></li>
<li><a href="#s5">05 路线图与边界</a></li>
</ol></nav>

<section id="s1"><h2><span class="num">01</span>为什么是这个切口</h2>
<p>研究链最终交付的是一条<b>口径链</b>，不是一个可用的工具：
R13–R17 依赖 cvxpy + Clarabel，R19–R26 是负结果与根因归因，
R27–R30 是数值实验，R31 是交付审计，R32 才第一次把结论放到
12 个参数配置上检验。</p>
<p>产品化筛选只有一条硬标准：<b>用户能不能只填自己被控对象的参数，
就在零依赖环境里得到一个可复现、带依据的判断</b>。按这条筛，
能留下的是 R29 的模板不动点、R30 的 Ap 解析恒等式、
R32 的「上界 vs 一步真实」口径分离与参数迁移带。
其余各层保留为背景证据，不进产品运行时。</p>
<figure>{svg_scope()}<figcaption><b>图 1</b>　范围取舍：研究链是背景，MVP 只留单一流程。</figcaption></figure>
<div class="caution"><p><strong>最关键的产品决策</strong>：
产品<b>不能只报上界</b>。R32 实测「上界超界 ≠ 真实违反」只在 8/12
配置成立，4 个配置上确定性锯齿闭环一步就真的越出 du_eff。
所以判定必须同时算 sound 上界与一步真实闭环，再分档。</p></div>
</section>

<section id="s2"><h2><span class="num">02</span>用户、场景与明确不做的部分</h2>
<table><thead><tr><th>维度</th><th>MVP 定义</th></tr></thead><tbody>
<tr><td><b>用户</b></td><td>控制/嵌入式工程师、验证工程师；在定点或量化控制器推向量产前做离线体检</td></tr>
<tr><td><b>输入</b></td><td>dt、du_eff、Q、W、u_max、增益 K（12 项契约，带范围与错误码）</td></tr>
<tr><td><b>输出</b></td><td>四档判定 + 依据数字 + 建议动作 + JSON/单文件 HTML 报告 + CI 退出码</td></tr>
<tr><td><b>原生场景</b></td><td>MCU/DSP/FPGA 定点控制、ADC 量化、执行器速率/幅值受限的伺服与驱动回路</td></tr>
<tr><td><b>适用前提</b></td><td>PWA 分区仿射、均匀量化、有界扰动、11 半空间模板</td></tr>
</tbody></table>
<h3>明确砍掉（避免 MVP 膨胀）</h3>
<p class="small">SDP 求解与 barrier 证书、W_sdp 扫描、ZF/IQC 乘子、
等距机制图、跨层断言与校订链、文献校订、全套 30 层报告体系、
认证证据链、在线/实时验证、真实硬件在环。
这些是研究资产，不是本次产品运行时的一部分。</p>
</section>

<section id="s3"><h2><span class="num">03</span>判定语义与架构</h2>
<figure>{svg_flow()}<figcaption><b>图 2</b>　数据流与四档判定分叉。</figcaption></figure>
<table><thead><tr><th>档位</th><th>条件</th><th>产品含义</th></tr></thead><tbody>
<tr><td><b>PASS</b></td><td>上界 ≤ du_eff</td><td>模板在该参数点一步不变，sound 上界保证成立</td></tr>
<tr><td><b>REVIEW</b></td><td>上界 &gt; du_eff，但一步真实未越限且 soundness 成立</td><td>超界来自外逼近保守性，建议加密方向集/换模板</td></tr>
<tr><td><b>VIOLATION</b></td><td>一步真实 &gt; du_eff</td><td>约束确实不成立，给出参数改进方向</td></tr>
<tr><td><b>RECALIBRATE</b></td><td>物理一致初态为空</td><td>输入互相矛盾，需重新标定</td></tr>
</tbody></table>
<p>退出码契约让工具可直接进 CI：<code>PASS/REVIEW=0</code>、
<code>VIOLATION=2</code>、<code>RECALIBRATE=3</code>、输入错误 <code>4</code>。</p>
<h3>0.3 增量：从设计空间到候选择优</h3>
<p class="small"><code>batch.py</code> 接受任意配置组合（JSON 数组或 CSV，
嵌套 <code>params</code> 与扁平格式均支持），一次跑完输出分层排序、
推荐方案、档位分布与 CI 门禁。核心口径：<b>跨 du_eff 的绝对裕度不可直接比较</b>，
统一报归一化裕度 <code>(du_eff−ub)/du_eff</code> 并标注 mixed_limits；
排序是档位秩 → soundness → 归一化裕度 → 体积的字典序，不是加权打分。
接口：<code>cli batch</code>、<code>GET /batch</code>、<code>POST /api/batch</code>、
<code>run.py mvp-batch</code>；<code>--fail-on-worst</code> / <code>--require-pass</code>
可直接进 CI。</p>

<h3>0.2 增量：从单点体检到设计空间</h3>
<p class="small"><code>scan.py</code> 提供单维度扫描（<code>sweep</code>）与
单因素 ±10% 扰动敏感度排序（<code>sensitivity</code>）：输出档位迁移点、
上界区间、最敏感参数与建议调整方向。扫描点用 <code>include_k3_scan=False</code>
跳过 K3 邻域，单点约 0.25s；判定语义与单点体检完全一致，
evidence 字段不缺失、摘要不含耗时字段以保证可复现。
接口：<code>cli scan</code>、<code>GET /scan</code>、<code>POST /api/scan</code>、
<code>run.py mvp-scan</code>，产物 <code>scan.json</code> + 单文件
<code>scan_report.html</code>（2 张内嵌 SVG）。</p>

<h3>运行时组成</h3>
<p class="small"><code>schema.py</code> 契约 → <code>core.py</code> 引擎
（vendored 3D H-rep 顶点枚举，不依赖其他层模块级全局）→
<code>report.py</code> 单文件报告；<code>cli.py</code> 命令行、<code>scan.py</code> 扫描层、
<code>server.py</code> 本地 Web（<code>http.server</code> + 表单 + JSON API）。
仅 numpy + 标准库，单点体检约 1.6 秒、4 点扫描含敏感度约 4.8 秒、5 候选批量约 1.2 秒。</p>
</section>

<section id="s4"><h2><span class="num">04</span>验收指标与实测结果</h2>
<table><thead><tr><th>验收项</th><th>结果</th></tr></thead><tbody>
<tr><td>与研究链逐位一致</td><td class="ok">默认参数复现 R32 基准：上界 0.571259 / 一步真实 0.526189；12 配置上界全部对齐</td></tr>
<tr><td>四档判定可达</td><td class="ok">PASS、REVIEW、VIOLATION、RECALIBRATE 均有测试覆盖</td></tr>
<tr><td>输入契约</td><td class="ok">12 项参数、6 类错误码、交叉约束</td></tr>
<tr><td>CI 可用</td><td class="ok">退出码 0 / 2 / 3 / 4 实测通过</td></tr>
<tr><td>零第三方依赖</td><td class="ok">仅 numpy + 标准库；无需 cvxpy / Clarabel</td></tr>
<tr><td>报告与服务</td><td class="ok">单文件 HTML 可复现、2 张合法 SVG；表单 + JSON API 实测通过</td></tr>
<tr><td>单元测试</td><td class="ok">89 项全过（体检 31 + 扫描 26 + 批量 32）</td></tr>
<tr><td>批量择优</td><td class="ok">5 候选：推荐「缩短周期」；PASS 3 / REVIEW 1 / VIOLATION 1；JSON 与 CSV 输入摘要一致</td></tr>
<tr><td>口径守护</td><td class="ok">绝对裕度与归一化裕度排序在 PASS 档内翻转，测试显式锁定；mixed_limits 必发警告</td></tr>
<tr><td>扫描逐位复现研究链</td><td class="ok">dt 四点（0.05/0.10/0.20/0.30）上界与一步真实全部对齐 R32；档位 PASS/PASS/REVIEW/VIOLATION、迁移 2 处</td></tr>
<tr><td>敏感度诊断</td><td class="ok">8 字段 ±10% 单因素扰动、按 |Δ上界| 排序、4 字段可改变判定档位；摘要不含耗时字段</td></tr>
</tbody></table>
<pre><code>python -m product_mvp.cli batch --configs product_mvp/configs.example.json --out out/
python run.py mvp-batch
python -m product_mvp.cli scan --field dt --values 0.05,0.10,0.20,0.30 --out out/
python run.py mvp-scan
python -m product_mvp.cli run --params product_mvp/params.example.json --out out/
python -m product_mvp.cli schema
python -m product_mvp.server --port 8765
python -m unittest discover -s product_mvp/tests -p 'test_*.py' -v</code></pre>
</section>

<section id="s5"><h2><span class="num">05</span>路线图与边界</h2>
<table><thead><tr><th>阶段</th><th>内容</th><th>解锁什么</th></tr></thead><tbody>
<tr><td><b>P1</b></td><td>实测标定参数接入、硬件在环闭环对标</td><td>把「参数迁移带」变成真实外部效度</td></tr>
<tr><td><b>P2</b></td><td>方向集自适应加密、多模板/分段不变集</td><td>压缩 REVIEW 档的保守性</td></tr>
<tr><td><b>P3</b></td><td>批量扫描、趋势图（0.2）与候选择优（0.3）已完成；与成熟可达集工具对标的基准套件仍待做</td><td>从单点体检到设计空间探索</td></tr>
<tr><td><b>不做</b></td><td>安全认证出具、实时在线判决、非均匀/时变量化、时延与多维输入</td><td>保持口径诚实</td></tr>
</tbody></table>
<div class="note"><p><strong>边界</strong>：离线数值体检，不是形式化证明或安全认证材料。
参数是用户输入的工程设定、未做实测标定；w 为合成 ±W 端点；
闭环为数值仿真、非硬件在环；不动点是 H-rep 模板下的数值启发式；
上界 sound 但「上界超界」不自动等于真实违反，需与一步真实闭环合看。</p></div>
<footer>量化控制回路速率约束体检 MVP · 产品定义与验收｜研究链收敛为可复用工具</footer>
</section>
</div></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return path


if __name__ == "__main__":
    print(build())
