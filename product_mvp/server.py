"""本地 Web 服务：零第三方依赖，仅用 http.server + 标准库。

  python -m product_mvp.server --port 8765
  浏览器打开 http://127.0.0.1:8765

接口
----
  GET  /               表单页
  GET  /api/health     健康检查
  POST /api/analyze    JSON 参数 → 完整结果 JSON
  GET  /scan           默认设计空间扫描报告（HTML）
  POST /api/scan       批量扫描 + 敏感度诊断
  GET  /batch          示例批量候选对比（HTML）
  POST /api/batch      任意候选数组 → 对比 JSON
  POST /run            form 参数 → 单文件 HTML 报告
  GET  /api/schema     参数契约
"""
from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict
from urllib.parse import parse_qs

try:
    from .core import analyze
    from .report import build as build_report
    from .schema import DEFAULTS, SPEC, ValidationError
    from .scan import run_scan, build_scan_report, ScanError
    from .batch import run_batch, build_batch_report, BatchError
except ImportError:  # 直接运行 python server.py
    from core import analyze
    from report import build as build_report
    from schema import DEFAULTS, SPEC, ValidationError
    from scan import run_scan, build_scan_report, ScanError
    from batch import run_batch, build_batch_report, BatchError

BATCH_DEMO = [
    {"label": "基准", "params": {}},
    {"label": "缩短周期", "params": {"dt": 0.05}},
    {"label": "放宽限幅", "params": {"du_eff": 0.80}},
    {"label": "细量化", "params": {"Q": 0.10}},
    {"label": "大周期", "params": {"dt": 0.30}},
]

_HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(_HERE, "_runs")

FORM = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>量化控制回路速率约束体检 · MVP</title><style>
body{margin:0;background:#faf9f6;color:#22262c;font:14px/1.7 -apple-system,
 "PingFang SC","Microsoft YaHei",sans-serif}.w{max-width:820px;margin:0 auto;
 padding:36px 24px 70px}h1{font-size:24px;margin:0 0 4px}
.k{font-size:11px;letter-spacing:.14em;color:#1d4e6f;text-transform:uppercase}
.lead{color:#5f6772;font-size:13px;margin-bottom:22px}
fieldset{border:1px solid #dcd8cf;background:#f2f0ea;padding:16px 20px;margin:0 0 18px}
legend{font-weight:700;padding:0 8px;color:#1d4e6f}
.g{display:grid;grid-template-columns:repeat(2,1fr);gap:10px 20px}
label{display:block;font-size:12.5px}label b{display:block;color:#5f6772;
 font-weight:600;font-size:11.5px}
input{width:100%;padding:7px 9px;border:1px solid #dcd8cf;background:#fff;
 font:13px ui-monospace,Menlo,monospace;box-sizing:border-box}
button{background:#1d4e6f;color:#fff;border:0;padding:11px 26px;font-size:14px;
 cursor:pointer}button:hover{background:#163d57}
.err{color:#98472e;font-size:13px;margin:10px 0;white-space:pre-wrap}
.disc{border:1px dashed #98472e;padding:10px 14px;color:#5f6772;
 font-size:12px;margin-top:22px}
@media(max-width:600px){.g{grid-template-columns:1fr}}
</style></head><body><div class="w"><p class="k">Quantized-loop rate-constraint check</p>
<h1>量化控制回路速率约束体检</h1>
<p class="lead">输入你的定点/量化控制器参数，离线判断速率约束在最坏扰动下
站不站得住，以及「上界超界」到底是真实违反还是外逼近保守性。
<a href="/scan">查看默认设计空间扫描 →</a> ·
<a href="/batch">查看批量候选对比 →</a></p>
<form method="post" action="/run"><fieldset><legend>被控对象参数</legend><div class="g">
__FIELDS__</div></fieldset><p><button type="submit">开始体检</button></p></form>
<div id="err" class="err">__ERR__</div>
<div class="disc"><b>免责</b>：离线数值体检，不是形式化证明或安全认证材料。
参数为用户输入，未做实测标定；w 为合成 ±W 端点；闭环为数值仿真、非硬件在环。
支持 API：<code>POST /api/analyze</code> 返回 JSON。</div>
</div></body></html>"""


def form_html(err: str = "") -> str:
    rows = ""
    for k, (_, lo, hi, desc) in SPEC.items():
        rows += (f'<label><b>{k} · {desc} [{lo}, {hi}]</b>'
                 f'<input name="{k}" value="{DEFAULTS[k]}"></label>')
    return FORM.replace("__FIELDS__", rows).replace("__ERR__", err)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: Any):
        self._send(code, json.dumps(obj, ensure_ascii=False,
                                    indent=2).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, form_html().encode("utf-8"),
                       "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._json(200, {"status": "ok", "product": "rate-check-mvp",
                             "version": "0.1.0"})
        elif self.path == "/scan":
            try:
                d = run_scan({}, "dt")
                pth = os.path.join(OUT, f"scan_{d['digest']}.html")
                os.makedirs(OUT, exist_ok=True)
                build_scan_report(d, pth)
                with open(pth, "rb") as fh:
                    return self._send(200, fh.read(),
                                      "text/html; charset=utf-8")
            except ScanError as ex:
                return self._json(400, {"error": ex.code,
                                        "message": ex.message})
        elif self.path == "/batch":
            try:
                d = run_batch(BATCH_DEMO)
                pth = os.path.join(OUT, f"batch_{d['digest']}.html")
                os.makedirs(OUT, exist_ok=True)
                build_batch_report(d, pth)
                with open(pth, "rb") as fh:
                    return self._send(200, fh.read(),
                                      "text/html; charset=utf-8")
            except BatchError as ex:
                return self._json(400, {"error": ex.code,
                                        "message": ex.message})
        elif self.path == "/api/schema":
            self._json(200, {k: {"range": [lo, hi], "desc": desc,
                                 "default": DEFAULTS[k]}
                             for k, (_, lo, hi, desc) in SPEC.items()})
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n)
        if self.path == "/api/analyze":
            try:
                params = json.loads(raw or b"{}")
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"error": "E_BAD_JSON"})
            try:
                return self._json(200, analyze(params))
            except ValidationError as ex:
                return self._json(400, {"error": ex.code,
                                        "message": ex.message})
        if self.path == "/api/batch":
            try:
                obj = json.loads(raw or b"{}")
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"error": "E_BAD_JSON"})
            cfgs = obj if isinstance(obj, list) else obj.get("configs", [])
            try:
                return self._json(200, run_batch(cfgs))
            except BatchError as ex:
                return self._json(400, {"error": ex.code,
                                        "message": ex.message})
        if self.path == "/api/scan":
            try:
                obj = json.loads(raw or b"{}")
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"error": "E_BAD_JSON"})
            try:
                d = run_scan(obj.get("params", {}),
                             obj.get("field", "dt"),
                             obj.get("values"),
                             with_sensitivity=obj.get("sensitivity", True),
                             frac=obj.get("frac", 0.10))
                return self._json(200, d)
            except ScanError as ex:
                return self._json(400, {"error": ex.code,
                                        "message": ex.message})
        if self.path == "/run":
            qs = parse_qs(raw.decode("utf-8", "replace"))
            params = {k: v[0] for k, v in qs.items() if k in SPEC}
            # 表单输入是字符串，转数值后再交给契约校验
            conv = {}
            for k, v in params.items():
                try:
                    conv[k] = float(v)
                except ValueError:
                    return self._send(200, form_html(
                        f"[E_FIELD_TYPE] {k} 必须是数字").encode("utf-8"),
                        "text/html; charset=utf-8")
            try:
                d = analyze(conv)
            except ValidationError as ex:
                return self._send(200, form_html(
                    f"[{ex.code}] {ex.message}").encode("utf-8"),
                    "text/html; charset=utf-8")
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, f"report_{d['digest']}.html")
            build_report(d, path)
            with open(path, "rb") as fh:
                return self._send(200, fh.read(), "text/html; charset=utf-8")
        self._json(404, {"error": "not_found"})


def main():
    ap = argparse.ArgumentParser(description="速率约束体检本地服务")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--bind", default="127.0.0.1")
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.bind, a.port), Handler)
    print(f"服务已启动：http://{a.bind}:{a.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
