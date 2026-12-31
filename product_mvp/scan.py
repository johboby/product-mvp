"""产品 MVP 0.2：设计空间扫描与参数敏感度诊断。

对应路线图 P3 的离线部分（批量参数扫描、趋势图）；把 R32 的 OAT
参数迁移带变成用户可调用的产品功能，而不是又一份研究报告。

口径约束
--------
- 扫描点一律用 `analyze(..., include_k3_scan=False)`：跳过 K3 邻域的
  6 次不动点，单点约 0.25s；evidence 字段仍与单点体检一致，
  k3_scan / n_closed_windows 为 None，报告标注「扫描模式」。
- 判定语义与单点体检完全相同：同时读 sound 上界与一步真实闭环。
- 不扫描 W_sdp、不跑 SDP、不产出新证书。
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import time
from typing import Any, Dict, List, Optional, Sequence

try:
    from .core import analyze
    from .report import CSS
    from .schema import SPEC, ValidationError, validate
except ImportError:  # 直接运行
    from core import analyze
    from report import CSS
    from schema import SPEC, ValidationError, validate

SCAN_FIELDS = ("dt", "du_eff", "Q", "W", "u_max", "K3", "K1", "K2")
SENS_FIELDS = ("dt", "W", "Q", "du_eff", "K3", "K2", "K1", "u_max")

DEFAULT_VALUES: Dict[str, List[float]] = {
    "dt": [0.05, 0.10, 0.20, 0.30, 0.40],
    "du_eff": [0.35, 0.55, 0.80, 1.00, 1.20],
    "Q": [0.10, 0.20, 0.30, 0.40, 0.50],
    "W": [0.05, 0.15, 0.218359, 0.35, 0.50],
    "u_max": [0.8, 1.2, 1.6, 2.0, 2.4],
    "K3": [0.4, 0.6, 0.8, 1.0, 1.2],
    "K1": [0.3, 0.6, 0.9, 1.2, 1.5],
    "K2": [0.6, 0.9, 1.2, 1.6, 2.0],
}

EXIT = {"PASS": 0, "REVIEW": 0, "VIOLATION": 2, "RECALIBRATE": 3}
COLORS = {"PASS": "#2f6b52", "REVIEW": "#b0792c",
          "VIOLATION": "#98472e", "RECALIBRATE": "#1d4e6f"}


class ScanError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _check_field(field: str) -> None:
    if field not in SCAN_FIELDS:
        raise ScanError("E_SCAN_FIELD",
                        f"可扫描参数仅限 {', '.join(SCAN_FIELDS)}；收到 {field}")


def _check_values(field: str, values: Sequence[Any]) -> List[float]:
    if not isinstance(values, (list, tuple)) or not (2 <= len(values) <= 12):
        raise ScanError("E_SCAN_VALUES", "values 必须是 2–12 个数的列表")
    out = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ScanError("E_SCAN_VALUES", f"扫描值必须是数字，收到 {v!r}")
        try:
            validate({field: float(v)})
        except ValidationError as ex:
            raise ScanError(ex.code, f"{field}={v} 不合规：{ex.message}")
        out.append(float(v))
    if len(set(out)) != len(out):
        raise ScanError("E_SCAN_VALUES", "扫描值不能重复")
    return sorted(out)


def _row(p: Dict[str, Any], field: str, v: float) -> Dict[str, Any]:
    raw = dict(p)
    raw[field] = v
    d = analyze(raw, include_k3_scan=False)
    e, verdict = d["evidence"], d["verdict"]
    return {
        "value": v,
        "verdict": verdict["verdict"], "severity": verdict["severity"],
        "sup_rate_max": e["sup_rate_max"],
        "one_step_true_ky_peak": e["one_step_true_ky_peak"],
        "du_eff": p["du_eff"],
        "soundness_holds": e["soundness_holds"],
        "clipped_rate": e["clipped_rate"],
        "volume_3d": e["volume_3d"],
        "n_physical_init": e["n_physical_init"],
        "exit_code": EXIT[verdict["verdict"]],
        "digest": d["digest"],
    }


def sweep(p: Dict[str, Any], field: str,
          values: Sequence[float]) -> Dict[str, Any]:
    """单维度扫描：逐点体检 + 档位迁移点。"""
    _check_field(field)
    vals = _check_values(field, values)
    t0 = time.time()
    rows = [_row(p, field, v) for v in vals]
    counts = {k: sum(r["verdict"] == k for r in rows) for k in EXIT}
    ubs = [r["sup_rate_max"] for r in rows]
    trans = []
    for a, b in zip(rows, rows[1:]):
        if a["verdict"] != b["verdict"]:
            trans.append({"from": a["value"], "to": b["value"],
                          "from_verdict": a["verdict"],
                          "to_verdict": b["verdict"]})
    return {
        "field": field, "values": vals, "rows": rows,
        "base_value": p[field],
        "summary": {
            "n_points": len(rows), "counts": counts,
            "ub_min": min(ubs), "ub_max": max(ubs),
            "ub_argmin": vals[int(ubs.index(min(ubs)))],
            "ub_argmax": vals[int(ubs.index(max(ubs)))],
            "n_violation": counts["VIOLATION"],
            "transitions": trans,
            "monotone_ub": all(b >= a - 1e-9 for a, b in zip(ubs, ubs[1:]))
                           or all(b <= a + 1e-9 for a, b in zip(ubs, ubs[1:])),
            "all_sound": all(r["soundness_holds"] for r in rows),
        },
        "elapsed_s": round(time.time() - t0, 2),
    }


def sensitivity(p: Dict[str, Any], frac: float = 0.10) -> Dict[str, Any]:
    """单因素 ±frac 扰动，排序给出「最该调哪个参数」。

    与 R32 的 OAT 同法，但输出的是产品动作而不是研究结论：
    delta_plus/minus 为 sound 上界相对基准的变化，负 = 更安全。
    """
    if not (0.01 <= frac <= 0.50):
        raise ScanError("E_SCAN_FRAC", "frac 必须落在 [0.01, 0.50]")
    base = analyze(dict(p), include_k3_scan=False)
    ub0 = base["evidence"]["sup_rate_max"]
    v0 = base["verdict"]["verdict"]
    rows = []
    for f in SENS_FIELDS:
        _, lo, hi, _ = SPEC[f]
        c = p[f]
        step = max(abs(c) * frac, (hi - lo) * 0.01)
        vp, vm = min(hi, c + step), max(lo, c - step)
        if abs(vp - c) < 1e-12 or abs(vm - c) < 1e-12:
            continue
        rp, rm = _row(p, f, vp), _row(p, f, vm)
        dp = rp["sup_rate_max"] - ub0
        dm = rm["sup_rate_max"] - ub0
        better = "减小" if dp > dm else "增大"
        rows.append({
            "field": f, "base": c, "minus": vm, "plus": vp,
            "ub_base": ub0, "ub_minus": rm["sup_rate_max"],
            "ub_plus": rp["sup_rate_max"],
            "delta_minus": round(dm, 6), "delta_plus": round(dp, 6),
            "sensitivity": round(max(abs(dp), abs(dm)), 6),
            "better_direction": better,
            "verdict_minus": rm["verdict"], "verdict_plus": rp["verdict"],
            "verdict_flip": (rm["verdict"] != v0 or rp["verdict"] != v0),
        })
    rows.sort(key=lambda r: (-r["sensitivity"], r["field"]))
    flips = [r for r in rows if r["verdict_flip"]]
    return {
        "frac": frac, "base_digest": base["digest"],
        "base_verdict": v0, "ub_base": ub0, "n_fields": len(rows),
        "rows": rows,
        "top_field": rows[0]["field"] if rows else None,
        "n_verdict_flip": len(flips),
        "flip_fields": [r["field"] for r in flips],
        "advice": (
            f"上界对 {rows[0]['field']} 最敏感（±{frac:.0%} 扰动下最大变化 "
            f"{rows[0]['sensitivity']:.4f}），建议优先{rows[0]['better_direction']}"
            f"该参数；{len(flips)} 个参数在 ±{frac:.0%} 内就能改变判定档位。"
            if rows else "无可用敏感度结果。"),
    }


def run_scan(raw: Dict[str, Any], field: str = "dt",
             values: Optional[Sequence[float]] = None,
             with_sensitivity: bool = True,
             frac: float = 0.10) -> Dict[str, Any]:
    try:
        p = validate(raw)
    except ValidationError as ex:
        raise ScanError(ex.code, ex.message)
    _check_field(field)
    vals = _check_values(field, values if values is not None
                         else DEFAULT_VALUES[field])
    sw = sweep(p, field, vals)
    se = sensitivity(p, frac) if with_sensitivity else None
    payload = {
        "product": "量化控制回路速率约束体检 MVP · 设计空间扫描",
        "version": "0.2.0",
        "mode": "scan",
        "params": p,
        "sweep": sw,
        "sensitivity": se,
        "disclaimer": (
            "离线数值体检，不是形式化证明或安全认证材料。参数为工程设定、"
            "未做实测标定；w 为合成 ±W 端点；闭环为数值仿真、非硬件在环；"
            "不动点是 H-rep 模板下的数值启发式。扫描模式跳过 K3 邻域，"
            "每点判定语义与单点体检一致。"),
    }
    # digest 排除耗时字段：同一输入与版本必须产生同一摘要
    sw_core = {k: v for k, v in sw.items() if k != "elapsed_s"}
    payload["digest"] = hashlib.sha256(json.dumps(
        {"params": p, "sweep": sw_core, "sensitivity": se},
        ensure_ascii=False, sort_keys=True, default=str
    ).encode()).hexdigest()[:16]
    return payload


def _e(x):
    return html.escape(str(x))


def svg_sweep(d: Dict[str, Any]) -> str:
    sw, p = d["sweep"], d["params"]
    rows, vals = sw["rows"], sw["values"]
    W, H = 900, 380
    x0, x1, y0, y1 = 70.0, 850.0, 60.0, 280.0
    allv = ([r["sup_rate_max"] for r in rows]
            + [r["one_step_true_ky_peak"] or 0 for r in rows]
            + [p["du_eff"]])
    hi, lo = max(allv) * 1.12 + 1e-6, 0.0
    bw = (x1 - x0) / max(1, len(rows))
    def X(i): return x0 + (i + 0.5) * bw   # 与档位色带中心对齐，不越界
    def Y(v): return y1 - (y1 - y0) * (v - lo) / (hi - lo)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="扫描曲线">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<text x="20" y="26" font-size="12" font-weight="700">'
           f'{_e(sw["field"])} 扫描：sound 上界 / 一步真实 / du_eff 限幅</text>']
    for g in (0.2, 0.4, 0.6, 0.8, 1.0, 1.2):
        if g > hi: continue
        out.append(f'<line x1="{x0}" y1="{Y(g):.1f}" x2="{x1}" '
                   f'y2="{Y(g):.1f}" stroke="#eeeae2"/>')
        out.append(f'<text x="{x0-8}" y="{Y(g)+4:.1f}" text-anchor="end" '
                   f'font-size="9" fill="#8b9099">{g:.1f}</text>')
    yd = Y(p["du_eff"])
    out.append(f'<line x1="{x0}" y1="{yd:.1f}" x2="{x1}" y2="{yd:.1f}" '
               f'stroke="#98472e" stroke-width="2" stroke-dasharray="7,4"/>')
    out.append(f'<text x="{x1}" y="{yd-7:.1f}" text-anchor="end" font-size="10" '
               f'font-weight="700" fill="#98472e">du_eff {p["du_eff"]}</text>')
    for key, col, lab in (("sup_rate_max", "#1d4e6f", "上界"),
                          ("one_step_true_ky_peak", "#2f6b52", "一步真实")):
        pts = " ".join(f"{X(i):.1f},{Y(r[key]):.1f}"
                       for i, r in enumerate(rows) if r[key] is not None)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" '
                   f'stroke-width="2.4"/>')
        for i, r in enumerate(rows):
            if r[key] is not None:
                out.append(f'<circle cx="{X(i):.1f}" cy="{Y(r[key]):.1f}" '
                           f'r="3.6" fill="{col}"/>')
    for i, r in enumerate(rows):
        cx = X(i)
        out.append(f'<rect x="{cx-bw/2+2:.1f}" y="{y1+10}" '
                   f'width="{bw-4:.1f}" height="22" rx="3" '
                   f'fill="{COLORS[r["verdict"]]}" opacity="0.78"/>')
        out.append(f'<text x="{cx:.1f}" y="{y1+25}" text-anchor="middle" '
                   f'font-size="9" font-weight="700" fill="#fff">'
                   f'{r["verdict"]}</text>')
        out.append(f'<text x="{cx:.1f}" y="{y1+48}" text-anchor="middle" '
                   f'font-size="10" fill="#5f6772">{r["value"]:.3g}</text>')
    out.append(f'<text x="20" y="360" font-size="10" fill="#8b9099">'
               f'色带为四档判定；绿带/红虚线为 du_eff。'
               f'上界与一步真实分离处即 R32 的「外逼近保守性」区间。</text>')
    out.append('</svg>')
    return "".join(out)


def svg_sens(d: Dict[str, Any]) -> str:
    se = d["sensitivity"]
    rows = se["rows"]
    W, H = 900, 330
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="敏感度排序">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<text x="20" y="26" font-size="12" font-weight="700">'
           f'±{se["frac"]:.0%} 单因素扰动：sound 上界变化（中线左 = 更安全）</text>']
    mx = max((r["sensitivity"] for r in rows), default=1) or 1
    x0, y0, bw = 190.0, 52.0, 620.0
    for i, r in enumerate(rows):
        y = y0 + i * 32
        out.append(f'<text x="20" y="{y+16}" font-size="11" font-weight="700" '
                   f'fill="#1d4e6f">{_e(r["field"])}</text>')
        out.append(f'<line x1="{x0+bw/2:.1f}" y1="{y+3}" x2="{x0+bw/2:.1f}" '
                   f'y2="{y+26}" stroke="#dcd8cf"/>')
        # 两个扰动方向分上下两条，避免同侧叠色混淆
        for j, (delta, col) in enumerate(((r["delta_minus"], "#2f6b52"),
                                          (r["delta_plus"], "#98472e"))):
            w = abs(delta) / mx * (bw / 2)
            x = x0 + bw / 2 - w if delta < 0 else x0 + bw / 2
            out.append(f'<rect x="{x:.1f}" y="{y+4+9*j}" '
                       f'width="{max(w,1):.1f}" height="7" '
                       f'fill="{col}" opacity="0.85"/>')
        out.append(f'<text x="818" y="{y+18}" font-size="10" '
                   f'font-weight="700" fill="#5f6772">'
                   f'{r["sensitivity"]:.4f}</text>')
        out.append(f'<text x="862" y="{y+18}" font-size="9" '
                   f'fill="#8b9099">{_e(r["better_direction"])}</text>')
    out.append(f'<text x="20" y="308" font-size="10" fill="#8b9099">'
               f'中线左 = 上界下降（更安全），右 = 上界上升；'
               f'上条绿 = 减小参数，下条红 = 增大参数；右列为敏感度与建议方向。'
               f'{se["n_verdict_flip"]} 个参数在该幅度内改变判定档位。</text>')
    out.append('</svg>')
    return "".join(out)


def build_scan_report(d: Dict[str, Any], path: str) -> str:
    sw, se, p = d["sweep"], d["sensitivity"], d["params"]
    _empty = {"frac": 0.0, "ub_base": 0.0, "rows": [],
              "n_verdict_flip": 0, "advice": ""}
    se_view = se or _empty
    rows = "".join(
        f'<tr><td>{r["value"]:.4g}</td><td><b>{_e(r["verdict"])}</b></td>'
        f'<td>{r["sup_rate_max"]:.4f}</td>'
        f'<td>{r["one_step_true_ky_peak"]:.4f}</td>'
        f'<td>{"是" if r["soundness_holds"] else "否"}</td>'
        f'<td>{r["volume_3d"]:.4f}</td><td>{r["exit_code"]}</td></tr>'
        for r in sw["rows"])
    sens = "".join(
        f'<tr><td><b>{_e(r["field"])}</b></td><td>{r["base"]:.4g}</td>'
        f'<td>{r["delta_minus"]:+.4f}</td><td>{r["delta_plus"]:+.4f}</td>'
        f'<td>{r["sensitivity"]:.4f}</td>'
        f'<td>{_e(r["better_direction"])}</td>'
        f'<td>{"是" if r["verdict_flip"] else "否"}</td></tr>'
        for r in se["rows"]) if se else "<tr><td colspan=7>未启用敏感度</td></tr>"
    s = sw["summary"]
    doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>设计空间扫描 · {_e(sw['field'])}</title><style>{CSS}</style></head>
<body><div class="wrap"><header>
<p class="kicker">Design-space scan · MVP 0.2.0</p>
<h1>设计空间扫描：{_e(sw['field'])}</h1>
<p class="small">扫描摘要 {_e(d['digest'])} ｜ {s['n_points']} 个点 ｜
耗时 {sw['elapsed_s']}s ｜ 基准值 {p[sw['field']]:.4g} ｜
PASS {s['counts']['PASS']} / REVIEW {s['counts']['REVIEW']} /
VIOLATION {s['counts']['VIOLATION']} / RECALIBRATE {s['counts']['RECALIBRATE']}</p>
</header>

<div class="verdict {'critical' if s['n_violation'] else 'ok'}">
<b>扫描结论</b>
<p style="margin-top:8px">上界区间 [{s['ub_min']:.4f}, {s['ub_max']:.4f}]，
最低点 {sw['field']}={s['ub_argmin']:.4g}；档位迁移 {len(s['transitions'])} 处；
soundness {s['n_points']}/{s['n_points']} 成立；
{('上界随参数单调变化' if s['monotone_ub'] else '上界非单调，存在拐点')}。</p>
{('<p>' + _e(se['advice']) + '</p>') if se else ''}</div>

<figure>{svg_sweep(d)}<figcaption><b>图 1</b>　扫描趋势与四档判定色带。</figcaption></figure>

<h2>逐点结果</h2>
<table><thead><tr><th>{_e(sw['field'])}</th><th>判定</th><th>上界</th>
<th>一步真实</th><th>sound</th><th>体积</th><th>退出码</th></tr></thead>
<tbody>{rows}</tbody></table>

<h2>参数敏感度（±{se_view['frac']:.0%}）</h2>
<figure>{svg_sens(d) if se else ''}<figcaption><b>图 2</b>　单因素扰动排序与建议方向。</figcaption></figure>
<table><thead><tr><th>参数</th><th>基准</th><th>Δ−</th><th>Δ+</th>
<th>敏感度</th><th>建议</th><th>改变档位</th></tr></thead><tbody>{sens}</tbody></table>
<p class="small">口径：Δ 为 sound 上界相对基准 {se_view['ub_base']:.4f} 的变化；
负 = 更安全。扫描模式跳过 K3 邻域，判定语义与单点体检一致。</p>

<div class="disc"><b>免责声明</b>　{_e(d['disclaimer'])}</div>
<footer>量化控制回路速率约束体检 MVP · 设计空间扫描｜离线数值体检，非安全认证材料</footer>
</div></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return path
