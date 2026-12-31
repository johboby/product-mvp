"""产品 MVP 结果报告：单文件 HTML，内嵌 SVG，可离线查看/打印。"""
from __future__ import annotations

import html
import os
from typing import Any, Dict

try:
    from .schema import SPEC
except ImportError:
    from schema import SPEC

CSS = """
:root{--paper:#faf9f6;--ink:#22262c;--muted:#5f6772;--faint:#8b9099;--line:#dcd8cf;
--accent:#1d4e6f;--ok:#2f6b52;--warn:#b0792c;--critical:#98472e;--panel:#f2f0ea}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei","WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:960px;margin:0 auto;padding:0 32px 70px}
header{padding:42px 0 22px;border-bottom:2px solid var(--ink)}
.kicker{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
h1{font-size:26px;margin:8px 0 6px}h2{font-size:19px;margin:30px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.small{font-size:12.5px;color:var(--muted)}p{margin:0 0 10px}
.verdict{border-left:5px solid var(--accent);padding:16px 20px;margin:20px 0;background:var(--panel)}
.verdict.ok{border-color:var(--ok)}.verdict.warn{border-color:var(--warn)}
.verdict.critical{border-color:var(--critical)}.verdict.info{border-color:var(--accent)}
.vtag{display:inline-block;font-family:ui-monospace,Menlo,monospace;font-size:12px;
 padding:2px 9px;border:1px solid currentColor;border-radius:10px;margin-right:10px}
.ok{color:var(--ok)}.warn{color:var(--warn)}.critical{color:var(--critical)}.info{color:var(--accent)}
h3{font-size:15px;margin:18px 0 6px;color:var(--accent)}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0 14px}
th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:left}
th{background:var(--panel);font-size:12px}
figure{margin:14px 0}figure svg{width:100%;height:auto;display:block;background:#fff;border:1px solid var(--line)}
figcaption{font-size:12px;color:var(--muted);padding:6px 2px}
ul{margin:6px 0 12px;padding-left:22px}li{margin:3px 0}
code{font-family:ui-monospace,Menlo,monospace;font-size:12px;background:var(--panel);padding:1px 4px}
.disc{border:1px dashed var(--critical);padding:12px 16px;margin:22px 0;font-size:12.5px;color:var(--muted)}
footer{margin-top:36px;padding-top:12px;border-top:1px solid var(--line);font-size:11.5px;color:var(--faint)}
@media print{.wrap{padding:0}}
"""


def _e(x):
    return html.escape(str(x))


def svg_gauge(d: Dict[str, Any]) -> str:
    e, p = d["evidence"], d["params"]
    ub, du, tr = e["sup_rate_max"], p["du_eff"], e["one_step_true_ky_peak"]
    W, H = 900, 200
    hi = max(ub, tr if tr is not None else 0, du) * 1.18 + 1e-6
    x0, x1, y = 70.0, 850.0, 96.0
    def X(v): return x0 + (x1 - x0) * v / hi
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="上界与真实值对照">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<text x="20" y="24" font-size="12" font-weight="700">'
           '一步 sound 上界 / 一步真实峰值 / du_eff</text>']
    for i, (t, v, c) in enumerate((("上界", ub, "#1d4e6f"),
                                   ("真实", tr, "#2f6b52"),
                                   ("限幅", du, "#98472e"))):
        if v is None:
            continue
        x = X(v)
        out.append(f'<line x1="{x:.1f}" y1="{y-34}" x2="{x:.1f}" y2="{y+34}" '
                   f'stroke="{c}" stroke-width="2.4"/>')
        # 三条线在数值接近时会挤在一起，短标签错开高度、数值放独立图例行
        out.append(f'<text x="{x:.1f}" y="{y-42-13*i}" text-anchor="middle" '
                   f'font-size="10" font-weight="700" fill="{c}">{_e(t)}</text>')
    for i, (t, v, c) in enumerate((("上界 F(rate)", ub, "#1d4e6f"),
                                   ("一步真实", tr, "#2f6b52"),
                                   ("du_eff", du, "#98472e"))):
        if v is None:
            continue
        out.append(f'<text x="{20 + i*300}" y="{y+52}" font-size="11" '
                   f'font-weight="700" fill="{c}">{_e(t)}  {v:.4f}</text>')
    out.append(f'<rect x="{x0}" y="{y-6}" width="{x1-x0}" height="12" '
               f'fill="#eeeae2" rx="3"/>')
    out.append(f'<rect x="{x0}" y="{y-6}" width="{X(du)-x0:.1f}" height="12" '
               f'fill="#2f6b52" opacity="0.16" rx="3"/>')
    out.append(f'<text x="20" y="178" font-size="10" fill="#8b9099">'
               f'绿带 = du_eff 允许区；soundness 成立 = 一步真实不越过上界。'
               f'多步自由演化峰值不参与判定。</text>')
    out.append("</svg>")
    return "".join(out)


def svg_windows(d: Dict[str, Any]) -> str:
    wins = d["evidence"]["k3_scan"]
    W, H = 900, 210
    p = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="K3 邻域扫描">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>',
         '<text x="20" y="24" font-size="12" font-weight="700">'
         'K3 邻域：cap 闭合窗口与双侧上界</text>']
    x0, bw = 60.0, 780.0 / len(wins)
    hi = max(w["sup_rate_max"] for w in wins) * 1.15 + 1e-6
    for i, w in enumerate(wins):
        cx = x0 + (i + 0.5) * bw
        h = 92.0 * w["sup_rate_max"] / hi
        col = "#2f6b52" if w["cap_closed"] else "#98472e"
        p.append(f'<rect x="{cx-24:.1f}" y="{140-h:.1f}" width="48" '
                 f'height="{h:.1f}" fill="{col}" opacity="0.78"/>')
        p.append(f'<text x="{cx:.1f}" y="{134-h:.1f}" text-anchor="middle" '
                 f'font-size="9" font-weight="700" fill="{col}">'
                 f'{w["sup_rate_max"]:.3f}</text>')
        p.append(f'<text x="{cx:.1f}" y="158" text-anchor="middle" '
                 f'font-size="9.5" fill="#5f6772">{w["k3"]:.2f}</text>')
        p.append(f'<text x="{cx:.1f}" y="174" text-anchor="middle" '
                 f'font-size="9" fill="{col}">'
                 f'{"闭合" if w["cap_closed"] else "截断"}</text>')
    p.append(f'<line x1="{x0}" y1="140" x2="{x0+780}" y2="140" '
             f'stroke="#8b9099"/>')
    p.append(f'<text x="20" y="200" font-size="10" fill="#8b9099">'
             f'横轴 K3；闭合只来自约束法向旋转（Ap 与 K 解析无关），'
             f'不是动力学改善。</text>')
    p.append("</svg>")
    return "".join(p)


def build(d: Dict[str, Any], path: str) -> str:
    p, v, e = d["params"], d["verdict"], d["evidence"]
    pr = "".join(f"<tr><td><b>{_e(k)}</b></td><td>{_e(x)}</td>"
                 f"<td class='small'>{_e(SPEC[k][3])}</td></tr>"
                 for k, x in p.items())
    ev = "".join(f"<tr><td><b>{_e(k)}</b></td><td>{_e(x)}</td></tr>"
                 for k, x in e.items() if k not in ("beta", "k3_scan"))
    acts = "".join(f"<li>{_e(x)}</li>" for x in v["actions"])
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>速率约束体检 · {_e(v['verdict'])}</title><style>{CSS}</style></head>
<body><div class="wrap">
<header><p class="kicker">Quantized-loop rate-constraint check · MVP 0.1.0</p>
<h1>量化控制回路速率约束体检报告</h1>
<p class="small">结果摘要 {_e(d['digest'])} ｜ 耗时 {d['elapsed_s']}s ｜
产品版本 {_e(d['version'])}</p></header>

<div class="verdict {v['severity']}">
<span class="vtag {v['severity']}">{_e(v['verdict'])}</span>
<b>{_e(v['title'])}</b>
<p style="margin-top:8px">{_e(v['reason'])}</p></div>

<figure>{svg_gauge(d)}<figcaption><b>图 1</b>　判定依据：上界 / 一步真实 /
限幅三线对照。</figcaption></figure>

<h2>建议动作</h2><ul>{acts}</ul>

<h2>证据与口径</h2>
<table><thead><tr><th>字段</th><th>值</th></tr></thead><tbody>{ev}</tbody></table>
<p class="small">口径：F(rate) 为<b>一步后</b>在 rate 法向上的 sound 支撑上界，
取双侧 max(rate+, rate−)；可比的是一步真实 |KV·y′|，
不是多步自由演化峰值。不动点为 H-rep 模板下的数值启发式。</p>

<figure>{svg_windows(d)}<figcaption><b>图 2</b>　K3 邻域闭合窗口。</figcaption></figure>

<h2>本次输入</h2>
<table><thead><tr><th>参数</th><th>值</th><th>含义</th></tr></thead><tbody>{pr}</tbody></table>

<div class="disc"><b>免责声明</b>　{_e(d['disclaimer'])}
<br>结果可复现：同一输入与版本产生同一摘要 {_e(d['digest'])}。</div>
<footer>量化控制回路速率约束体检 MVP · 离线数值体检，非安全认证材料</footer>
</div></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return path
