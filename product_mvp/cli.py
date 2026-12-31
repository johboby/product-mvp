"""命令行入口：可进 CI 的退出码契约。

  python -m product_mvp.cli run --params params.json --out out/
  python -m product_mvp.cli run --params params.json --quiet
  python -m product_mvp.cli schema            # 打印参数契约
  python -m product_mvp.cli example           # 打印示例参数

退出码：PASS/REVIEW=0，VIOLATION=2，RECALIBRATE=3，输入错误=4。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict

try:
    from .core import analyze
    from .report import build
    from .schema import DEFAULTS, SPEC, ValidationError
    from .scan import DEFAULT_VALUES, SCAN_FIELDS, ScanError, run_scan
    from .scan import build_scan_report
    from .batch import (BatchError, build_batch_report, load_configs,
                        run_batch, MAX_CONFIGS)
except ImportError:  # 直接运行 python cli.py
    from core import analyze
    from report import build
    from schema import DEFAULTS, SPEC, ValidationError
    from scan import DEFAULT_VALUES, SCAN_FIELDS, ScanError, run_scan
    from scan import build_scan_report
    from batch import (BatchError, build_batch_report, load_configs,
                       run_batch, MAX_CONFIGS)

EXIT = {"PASS": 0, "REVIEW": 0, "VIOLATION": 2, "RECALIBRATE": 3}


def load_params(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def run(params: Dict[str, Any], out: str | None, quiet: bool) -> int:
    try:
        d = analyze(params)
    except ValidationError as ex:
        print(f"[{ex.code}] {ex.message}", file=sys.stderr)
        return 4
    if out:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "result.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=2)
        build(d, os.path.join(out, "report.html"))
    if not quiet:
        v, e = d["verdict"], d["evidence"]
        print(f"判定 {v['verdict']} · {v['title']}")
        print(f"  {v['reason']}")
        print(f"  上界 {e['sup_rate_max']:.4f} / 一步真实 "
              f"{e['one_step_true_ky_peak']} / du_eff {d['params']['du_eff']}")
        print(f"  soundness={e['soundness_holds']} "
              f"闭合窗口={e['n_closed_windows']} 摘要={d['digest']}")
        for a in v["actions"]:
            print(f"  → {a}")
        if out:
            print(f"  产物：{os.path.join(out, 'result.json')}, "
                  f"{os.path.join(out, 'report.html')}")
    return EXIT.get(d["verdict"]["verdict"], 3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="量化控制回路速率约束体检 MVP")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("run", help="跑一次体检")
    r.add_argument("--params", default=None, help="参数 JSON 文件；省略用默认值")
    r.add_argument("--out", default=None, help="产物目录（result.json + report.html）")
    r.add_argument("--quiet", action="store_true", help="只靠退出码表达结果")
    sub.add_parser("schema", help="打印参数契约")
    sub.add_parser("example", help="打印示例参数")
    sc = sub.add_parser("scan", help="设计空间扫描 + 参数敏感度诊断")
    sc.add_argument("--params", default=None, help="基准参数 JSON")
    sc.add_argument("--field", default="dt",
                    help=f"扫描维度：{', '.join(SCAN_FIELDS)}")
    sc.add_argument("--values", default=None,
                    help="逗号分隔的扫描值；省略用该维度默认值")
    sc.add_argument("--out", default=None,
                    help="产物目录（scan.json + scan_report.html）")
    sc.add_argument("--no-sensitivity", action="store_true",
                    help="跳过敏感度诊断")
    sc.add_argument("--frac", type=float, default=0.10,
                    help="敏感度单因素扰动幅度")
    sc.add_argument("--fail-on-violation", action="store_true",
                    help="扫描中出现 VIOLATION 时返回退出码 2")
    bt = sub.add_parser("batch", help="批量候选配置对比与择优")
    bt.add_argument("--configs", required=True,
                    help="候选配置 .json（数组）或 .csv（含 label 列）")
    bt.add_argument("--out", default=None,
                    help="产物目录（batch.json + batch_report.html）")
    bt.add_argument("--fail-on-worst", action="store_true",
                    help="按最坏档位返回退出码（VIOLATION=2 / RECALIBRATE=3）")
    bt.add_argument("--require-pass", action="store_true",
                    help="要求全部候选为 PASS，否则返回 2")
    a = ap.parse_args(argv)
    if a.cmd == "schema":
        print(json.dumps({k: {"range": [lo, hi], "desc": desc,
                              "default": DEFAULTS[k]}
                          for k, (_, lo, hi, desc) in SPEC.items()},
                         ensure_ascii=False, indent=2))
        return 0
    if a.cmd == "example":
        print(json.dumps(DEFAULTS, ensure_ascii=False, indent=2))
        return 0
    if a.cmd == "run":
        raw = load_params(a.params) if a.params else {}
        return run(raw, a.out, a.quiet)
    if a.cmd == "scan":
        raw = load_params(a.params) if a.params else {}
        values = None
        if a.values:
            try:
                values = [float(x) for x in a.values.split(",") if x.strip()]
            except ValueError:
                print("[E_SCAN_VALUES] --values 必须是逗号分隔的数字",
                      file=sys.stderr)
                return 4
        try:
            d = run_scan(raw, a.field, values,
                         with_sensitivity=not a.no_sensitivity,
                         frac=a.frac)
        except ScanError as ex:
            print(f"[{ex.code}] {ex.message}", file=sys.stderr)
            return 4
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            with open(os.path.join(a.out, "scan.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(d, fh, ensure_ascii=False, indent=2)
            build_scan_report(d, os.path.join(a.out, "scan_report.html"))
        s = d["sweep"]["summary"]
        print(f"扫描 {d['sweep']['field']}：{s['n_points']} 点 · "
              f"PASS {s['counts']['PASS']} / REVIEW {s['counts']['REVIEW']} / "
              f"VIOLATION {s['counts']['VIOLATION']}")
        print(f"  上界 [{s['ub_min']:.4f}, {s['ub_max']:.4f}] · "
              f"档位迁移 {len(s['transitions'])} 处 · 摘要 {d['digest']}")
        if d["sensitivity"]:
            print(f"  {d['sensitivity']['advice']}")
        if a.out:
            print(f"  产物：{os.path.join(a.out, 'scan.json')}, "
                  f"{os.path.join(a.out, 'scan_report.html')}")
        return 2 if a.fail_on_violation and s["n_violation"] else 0
    if a.cmd == "batch":
        try:
            cfgs = load_configs(a.configs)
            d = run_batch(cfgs)
        except BatchError as ex:
            print(f"[{ex.code}] {ex.message}", file=sys.stderr)
            return 4
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            with open(os.path.join(a.out, "batch.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(d, fh, ensure_ascii=False, indent=2)
            build_batch_report(d, os.path.join(a.out, "batch_report.html"))
        c, s = d["comparison"], d["comparison"]["summary"]
        print(f"批量对比：{s['n_configs']} 个候选 · "
              f"PASS {s['counts']['PASS']} / REVIEW {s['counts']['REVIEW']} / "
              f"VIOLATION {s['counts']['VIOLATION']}")
        print(f"  推荐 {c['recommendation']}（归一化裕度 "
              f"{s['recommended_margin_norm']:+.4f}）· 摘要 {d['digest']}")
        print(f"  排序：{' > '.join(c['ranking'])}")
        for w in c["warnings"]:
            print(f"  ⚠ {w}")
        if a.out:
            print(f"  产物：{os.path.join(a.out, 'batch.json')}, "
                  f"{os.path.join(a.out, 'batch_report.html')}")
        if a.require_pass and s["counts"]["PASS"] != s["n_configs"]:
            return 2
        return s["worst_exit_code"] if a.fail_on_worst else 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
