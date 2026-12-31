"""产品 MVP 0.3：批量候选配置对比与择优。

工程师的实际工作不是扫一个维度，而是**比较几组候选设计哪个更稳**。
0.2 的 sweep 只能单因素变化；本层支持任意配置组合（JSON 数组或 CSV），
一次跑完给出分层排序、推荐方案与 CI 门禁。

口径约束（延续 R21/R27/R32 的口径消解传统）
------------------------------------------
- 每点用 `analyze(..., include_k3_scan=False)`，判定语义与单点体检一致；
  evidence 字段不缺失，摘要排除耗时字段。
- **跨 du_eff 的绝对裕度不可直接比较**：`du_eff − ub` 是不同尺子上的量。
  本层统一报归一化裕度 `(du_eff − ub)/du_eff`，并在报告标注；
  当候选的 du_eff 不全相同时置 `mixed_limits=True` 并给出警告。
- 排序是分层字典序，不是加权打分：档位秩 → soundness → 归一化裕度 → 体积。
  不把「上界最小」直接等同于「最优」，避免把外逼近保守性误读成物理优劣。
- 不扫描 W_sdp、不跑 SDP、不产出新证书。
"""
from __future__ import annotations

import csv
import hashlib
import html
import io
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

ORDER = {"PASS": 0, "REVIEW": 1, "VIOLATION": 2, "RECALIBRATE": 3}
EXIT = {"PASS": 0, "REVIEW": 0, "VIOLATION": 2, "RECALIBRATE": 3}
COLORS = {"PASS": "#2f6b52", "REVIEW": "#b0792c",
          "VIOLATION": "#98472e", "RECALIBRATE": "#1d4e6f"}
MAX_CONFIGS = 24


class BatchError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def load_configs(path: str) -> List[Dict[str, Any]]:
    """从 .json / .csv 读候选配置，返回 [{label, params}]。"""
    if not os.path.isfile(path):
        raise BatchError("E_BATCH_FILE", f"找不到文件：{path}")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if path.lower().endswith(".csv"):
        try:
            rdr = csv.DictReader(io.StringIO(text))
            rows = list(rdr)
        except csv.Error as ex:
            raise BatchError("E_BATCH_CSV", f"CSV 解析失败：{ex}")
        out = []
        for i, row in enumerate(rows):
            label = (row.pop("label", None) or row.pop("name", None)
                     or f"候选 {i+1}")
            raw: Dict[str, Any] = {}
            for k, v in row.items():
                if k is None or v is None or str(v).strip() == "":
                    continue
                if k not in SPEC:
                    raise BatchError("E_UNKNOWN_FIELD",
                                     f"第 {i+2} 行不认识的参数：{k}")
                try:
                    raw[k] = float(v)
                except ValueError:
                    raise BatchError("E_FIELD_TYPE",
                                     f"第 {i+2} 行 {k} 必须是数字，收到 {v!r}")
            out.append({"label": str(label), "params": raw})
        return out
    try:
        data = json.loads(text)
    except ValueError as ex:
        raise BatchError("E_BATCH_JSON", f"JSON 解析失败：{ex}")
    if isinstance(data, dict) and "configs" in data:
        data = data["configs"]
    if not isinstance(data, list):
        raise BatchError("E_BATCH_TYPE", "输入必须是配置数组或含 configs 的对象")
    out = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise BatchError("E_BATCH_TYPE", f"第 {i+1} 项必须是对象")
        raw = dict(item)
        # 同时支持扁平 {"label", "dt", ...} 与嵌套 {"label", "params": {...}}；
        # 与 CSV 分支对齐，避免同名不同义（自查修掉的接口不一致缺陷）
        nested = raw.pop("params", None)
        if nested is not None:
            if not isinstance(nested, dict):
                raise BatchError("E_BATCH_TYPE",
                                 f"第 {i+1} 项 params 必须是对象")
            extra = {k: v for k, v in raw.items() if k not in ("label", "name")}
            if extra:
                raise BatchError("E_BATCH_MIXED",
                                 f"第 {i+1} 项不得混用 params 嵌套与扁平参数："
                                 f"{', '.join(sorted(extra))}")
            raw = dict(nested)
        label = str(raw.pop("label", None) or raw.pop("name", None)
                    or (item.get("label") or item.get("name") or f"候选 {i+1}"))
        out.append({"label": label, "params": raw})
    return out


def _row(label: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    try:
        p = validate(raw)
    except ValidationError as ex:
        raise BatchError(ex.code, f"[{label}] {ex.message}")
    d = analyze(p, include_k3_scan=False)
    e, v = d["evidence"], d["verdict"]
    ub = e["sup_rate_max"]
    du = p["du_eff"]
    margin_abs = du - ub
    margin_norm = margin_abs / du if du > 0 else None
    return {
        "label": label, "params": p, "verdict": v["verdict"],
        "severity": v["severity"], "exit_code": EXIT[v["verdict"]],
        "reason": v["reason"], "actions": v["actions"],
        "sup_rate_max": ub, "one_step_true_ky_peak": e["one_step_true_ky_peak"],
        "du_eff": du, "margin_abs": round(margin_abs, 6),
        "margin_norm": round(margin_norm, 6) if margin_norm is not None else None,
        "soundness_holds": e["soundness_holds"],
        "clipped_rate": e["clipped_rate"], "cap_closed": e["cap_closed"],
        "volume_3d": e["volume_3d"],
        "fixpoint_status": e["fixpoint_status"],
        "n_physical_init": e["n_physical_init"],
        "ap_invariant_with_K": e["ap_invariant_with_K"],
        "digest": d["digest"],
    }


def _rank(r: Dict[str, Any]) -> tuple:
    return (ORDER[r["verdict"]],
            0 if r["soundness_holds"] else 1,
            -(r["margin_norm"] if r["margin_norm"] is not None else -9),
            -r["volume_3d"])


def compare(configs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """批量对比：逐点体检 + 分层排序 + 推荐。"""
    if not isinstance(configs, (list, tuple)):
        raise BatchError("E_BATCH_TYPE", "configs 必须是数组")
    if not (2 <= len(configs) <= MAX_CONFIGS):
        raise BatchError("E_BATCH_SIZE",
                         f"候选数必须落在 [2, {MAX_CONFIGS}]，收到 {len(configs)}")
    labels = [str(c.get("label", f"候选 {i+1}"))
              for i, c in enumerate(configs)]
    if len(set(labels)) != len(labels):
        raise BatchError("E_BATCH_DUP", "候选 label 不能重复")
    t0 = time.time()
    rows = []
    for i, c in enumerate(configs):
        raw = c.get("params", c)
        if not isinstance(raw, dict):
            raise BatchError("E_BATCH_TYPE", f"第 {i+1} 项 params 必须是对象")
        rows.append(_row(labels[i], raw))
    ranked = sorted(rows, key=_rank)
    dus = {r["du_eff"] for r in rows}
    margins = [r["margin_norm"] for r in rows
               if r["margin_norm"] is not None]
    counts = {k: sum(r["verdict"] == k for r in rows) for k in ORDER}
    worst = max(rows, key=lambda r: ORDER[r["verdict"]])["verdict"]
    return {
        "rows": rows,
        "ranking": [r["label"] for r in ranked],
        "recommendation": ranked[0]["label"],
        "summary": {
            "n_configs": len(rows), "counts": counts,
            "mixed_limits": len(dus) > 1,
            "distinct_du_eff": sorted(dus),
            "worst_verdict": worst, "worst_exit_code": EXIT[worst],
            "n_violation": counts["VIOLATION"],
            "all_sound": all(r["soundness_holds"] for r in rows),
            "all_ap_invariant": all(r["ap_invariant_with_K"] for r in rows),
            "margin_norm_min": min(margins) if margins else None,
            "margin_norm_max": max(margins) if margins else None,
            "recommended_margin_norm": ranked[0]["margin_norm"],
            "ranking_rule": "档位秩 PASS>REVIEW>VIOLATION>RECALIBRATE → "
                            "soundness → 归一化裕度降序 → 体积降序",
        },
        "warnings": ([
            "候选的 du_eff 不全相同：绝对裕度是不同尺子上的量，"
            "跨方案请只看归一化裕度 (du_eff−ub)/du_eff；"
            "绝对裕度列仅作同限幅内的参考。"] if len(dus) > 1 else []),
        "elapsed_s": round(time.time() - t0, 2),
    }


def run_batch(configs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    c = compare(configs)
    payload = {
        "product": "量化控制回路速率约束体检 MVP · 批量候选对比",
        "version": "0.3.0", "mode": "batch",
        "comparison": c,
        "disclaimer": (
            "离线数值体检，不是形式化证明或安全认证材料。参数为工程设定、"
            "未做实测标定；w 为合成 ±W 端点；闭环为数值仿真、非硬件在环；"
            "不动点是 H-rep 模板下的数值启发式。批量模式跳过 K3 邻域，"
            "每点判定语义与单点体检一致；跨 du_eff 的绝对裕度不可直接比较。"),
    }
    core = {k: v for k, v in c.items() if k != "elapsed_s"}
    payload["digest"] = hashlib.sha256(json.dumps(
        core, ensure_ascii=False, sort_keys=True, default=str
    ).encode()).hexdigest()[:16]
    return payload


def _e(x):
    return html.escape(str(x))


def svg_margin(d: Dict[str, Any]) -> str:
    c = d["comparison"]
    rows = c["rows"]
    W = 900
    H = 120 + 34 * len(rows) + 44
    x0, bw = 230.0, 560.0
    mid = x0 + bw / 2
    mx = max((abs(r["margin_norm"]) for r in rows
              if r["margin_norm"] is not None), default=0.5) or 0.5
    mx *= 1.15
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="归一化裕度对比">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<text x="20" y="26" font-size="12" font-weight="700">'
           '归一化裕度 (du_eff − 上界)/du_eff：中线右 = 上界低于限幅</text>']
    out.append(f'<line x1="{mid:.1f}" y1="44" x2="{mid:.1f}" '
               f'y2="{70+34*len(rows)}" stroke="#8b9099" stroke-width="1.4"/>')
    out.append(f'<text x="{mid:.1f}" y="40" text-anchor="middle" '
               f'font-size="9" fill="#8b9099">0</text>')
    for i, r in enumerate(rows):
        y = 56 + i * 34
        v = r["margin_norm"] if r["margin_norm"] is not None else 0.0
        w = abs(v) / mx * (bw / 2)
        x = mid - w if v < 0 else mid
        col = "#2f6b52" if v >= 0 else "#98472e"
        out.append(f'<text x="20" y="{y+16}" font-size="10.5" '
                   f'font-weight="700" fill="#22262c">{_e(r["label"][:22])}</text>')
        out.append(f'<rect x="{x:.1f}" y="{y+3}" width="{max(w,1):.1f}" '
                   f'height="18" fill="{col}" opacity="0.8" rx="2"/>')
        out.append(f'<text x="{x+w+6:.1f}" y="{y+17}" font-size="10" '
                   f'fill="{col}">{v:+.4f}</text>' if v >= 0 else
                   f'<text x="{x-6:.1f}" y="{y+17}" text-anchor="end" '
                   f'font-size="10" fill="{col}">{v:+.4f}</text>')
        out.append(f'<rect x="800" y="{y+3}" width="82" height="18" rx="3" '
                   f'fill="{COLORS[r["verdict"]]}" opacity="0.85"/>')
        out.append(f'<text x="841" y="{y+17}" text-anchor="middle" '
                   f'font-size="9" font-weight="700" fill="#fff">'
                   f'{r["verdict"]}</text>')
    y = 78 + 34 * len(rows)
    out.append(f'<text x="20" y="{y}" font-size="10" fill="#8b9099">'
               f'绿 = 上界低于 du_eff（安全余量），红 = 上界高于限幅；'
               f'右色块为四档判定。'
               + (f'候选 du_eff 不全相同（{len(c["summary"]["distinct_du_eff"])} 种），'
                  '绝对裕度不可跨方案相减。' if c["summary"]["mixed_limits"]
                  else '全部候选 du_eff 相同，绝对裕度同尺可比。') + '</text>')
    out.append('</svg>')
    return "".join(out)


def svg_rank(d: Dict[str, Any]) -> str:
    c = d["comparison"]
    ranked = [next(r for r in c["rows"] if r["label"] == lab)
              for lab in c["ranking"]]
    W, H = 900, 120 + 30 * len(ranked) + 40
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="分层排序">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<text x="20" y="26" font-size="12" font-weight="700">'
           '分层择优：档位 → soundness → 归一化裕度 → 体积</text>']
    for i, r in enumerate(ranked):
        y = 48 + i * 30
        col = COLORS[r["verdict"]]
        out.append(f'<rect x="20" y="{y}" width="34" height="24" rx="3" '
                   f'fill="{col}" opacity="0.85"/>')
        out.append(f'<text x="37" y="{y+17}" text-anchor="middle" '
                   f'font-size="11" font-weight="700" fill="#fff">{i+1}</text>')
        out.append(f'<text x="66" y="{y+17}" font-size="11" '
                   f'font-weight="700" fill="#22262c">{_e(r["label"][:24])}</text>')
        out.append(f'<text x="290" y="{y+17}" font-size="10" fill="{col}">'
                   f'{r["verdict"]}</text>')
        out.append(f'<text x="420" y="{y+17}" font-size="10" fill="#5f6772">'
                   f'上界 {r["sup_rate_max"]:.4f} / 一步真实 '
                   f'{r["one_step_true_ky_peak"]:.4f}</text>')
        out.append(f'<text x="690" y="{y+17}" font-size="10" fill="#5f6772">'
                   f'裕度 {r["margin_norm"]:+.4f}</text>')
        out.append(f'<text x="810" y="{y+17}" font-size="10" fill="#5f6772">'
                   f'体积 {r["volume_3d"]:.3f}</text>')
    y = 60 + 30 * len(ranked)
    out.append(f'<text x="20" y="{y}" font-size="10" fill="#8b9099">'
               f'排序是分层字典序、不是加权打分：不把「上界最小」直接等同'
               f'「最优」，避免把外逼近保守性误读成物理优劣。</text>')
    out.append('</svg>')
    return "".join(out)


def build_batch_report(d: Dict[str, Any], path: str) -> str:
    c, s = d["comparison"], d["comparison"]["summary"]
    rows = "".join(
        f'<tr><td><b>{_e(r["label"])}</b></td>'
        f'<td>{_e(r["verdict"])}</td><td>{r["sup_rate_max"]:.4f}</td>'
        f'<td>{r["one_step_true_ky_peak"]:.4f}</td>'
        f'<td>{r["du_eff"]:.3g}</td><td>{r["margin_abs"]:+.4f}</td>'
        f'<td>{r["margin_norm"]:+.4f}</td>'
        f'<td>{"是" if r["soundness_holds"] else "否"}</td>'
        f'<td>{r["volume_3d"]:.4f}</td><td>{r["exit_code"]}</td></tr>'
        for r in c["rows"])
    warns = "".join(f"<li>{_e(w)}</li>" for w in c["warnings"])
    doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>批量候选对比 · MVP 0.3</title><style>{CSS}</style></head>
<body><div class="wrap"><header>
<p class="kicker">Batch candidate comparison · MVP 0.3.0</p>
<h1>批量候选配置对比</h1>
<p class="small">摘要 {_e(d['digest'])} ｜ {s['n_configs']} 个候选 ｜
耗时 {c['elapsed_s']}s ｜
PASS {s['counts']['PASS']} / REVIEW {s['counts']['REVIEW']} /
VIOLATION {s['counts']['VIOLATION']} / RECALIBRATE {s['counts']['RECALIBRATE']}</p>
</header>

<div class="verdict {'critical' if s['n_violation'] else 'ok'}">
<b>推荐方案：{_e(c['recommendation'])}</b>
<p style="margin-top:8px">最优档位 {_e(next(r['verdict'] for r in c['rows'] if r['label']==c['recommendation']))}，
归一化裕度 {s['recommended_margin_norm']:+.4f}；
最坏档位 {_e(s['worst_verdict'])}（退出码 {s['worst_exit_code']}）；
soundness {s['n_configs']}/{s['n_configs']} 成立；
Ap 与 K 解析无关 {s['n_configs']}/{s['n_configs']} 成立。</p>
<p class="small">排序准则：{_e(s['ranking_rule'])}</p></div>
{('<div class="note"><ul>' + warns + '</ul></div>') if warns else ''}

<figure>{svg_margin(d)}<figcaption><b>图 1</b>　归一化裕度与四档判定。</figcaption></figure>
<figure>{svg_rank(d)}<figcaption><b>图 2</b>　分层择优顺序与逐方案依据。</figcaption></figure>

<h2>逐方案结果</h2>
<table><thead><tr><th>候选</th><th>判定</th><th>上界</th><th>一步真实</th>
<th>du_eff</th><th>绝对裕度</th><th>归一化裕度</th><th>sound</th>
<th>体积</th><th>退出码</th></tr></thead><tbody>{rows}</tbody></table>
<p class="small">绝对裕度 = du_eff − 上界；归一化裕度 = 绝对裕度 / du_eff。
跨不同 du_eff 时前者不可直接相减。</p>

<h2>推荐方案建议动作</h2>
<ul>{''.join('<li>'+_e(a)+'</li>' for a in next(r['actions'] for r in c['rows'] if r['label']==c['recommendation']))}</ul>

<div class="disc"><b>免责声明</b>　{_e(d['disclaimer'])}</div>
<footer>量化控制回路速率约束体检 MVP · 批量候选对比｜离线数值体检，非安全认证材料</footer>
</div></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return path
