"""产品 MVP 测试：契约、判定、与研究基准逐位一致、CLI/服务/报告。"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PKG)
sys.path.insert(0, ROOT)

from core import analyze, decide  # noqa: E402
from report import build  # noqa: E402
from schema import DEFAULTS, SPEC, ValidationError, validate  # noqa: E402


class TestSchema(unittest.TestCase):
    def test_defaults(self):
        p = validate({})
        self.assertEqual(p, DEFAULTS)
        self.assertEqual(len(SPEC), 12)

    def test_unknown_field(self):
        with self.assertRaises(ValidationError) as c:
            validate({"typo": 1})
        self.assertEqual(c.exception.code, "E_UNKNOWN_FIELD")

    def test_field_type(self):
        with self.assertRaises(ValidationError) as c:
            validate({"dt": "0.2"})
        self.assertEqual(c.exception.code, "E_FIELD_TYPE")
        with self.assertRaises(ValidationError):
            validate({"dt": True})

    def test_range(self):
        with self.assertRaises(ValidationError) as c:
            validate({"dt": 9.9})
        self.assertEqual(c.exception.code, "E_FIELD_RANGE")

    def test_integer(self):
        with self.assertRaises(ValidationError) as c:
            validate({"n_traj": 20.5})
        self.assertEqual(c.exception.code, "E_FIELD_INTEGER")
        self.assertEqual(validate({"iters": 30})["iters"], 30)

    def test_cross_constraints(self):
        with self.assertRaises(ValidationError) as c:
            validate({"Q": 0.50, "u_max": 0.40})
        self.assertEqual(c.exception.code, "E_Q_UMAX")

    def test_non_object(self):
        with self.assertRaises(ValidationError) as c:
            validate([1, 2])
        self.assertEqual(c.exception.code, "E_INPUT_TYPE")


class TestBaselineParity(unittest.TestCase):
    """产品默认参数必须逐位复现 R32 基准配置（外部效度锚点）。"""
    @classmethod
    def setUpClass(cls):
        cls.d = analyze({})

    def test_baseline_numbers(self):
        e = self.d["evidence"]
        self.assertAlmostEqual(e["sup_rate_max"], 0.571259, places=5)
        self.assertAlmostEqual(e["one_step_true_ky_peak"], 0.526189, places=5)
        self.assertAlmostEqual(e["multi_step_free_ky_peak"], 0.55, places=5)
        self.assertEqual(e["nu"], 9)
        self.assertEqual(e["n_closed_windows"], 2)
        self.assertEqual(e["clipped"], ["rate+", "rate-"])
        self.assertTrue(e["ap_invariant_with_K"])
        self.assertEqual(e["ap_max_abs_diff"], 0.0)
        self.assertTrue(e["soundness_holds"])

    def test_baseline_verdict(self):
        self.assertEqual(self.d["verdict"]["verdict"], "REVIEW")

    def test_parity_with_research_results(self):
        """直接读 R32 的 results_external.json 对照，不靠记忆写死。"""
        fp = os.path.join(ROOT, "perception_external", "results_external.json")
        with open(fp, encoding="utf-8") as fh:
            ref = json.load(fh)["results"][0]
        e = self.d["evidence"]
        self.assertAlmostEqual(e["sup_rate_max"], ref["cap_sup_rate"], places=5)
        self.assertAlmostEqual(e["one_step_true_ky_peak"],
                               ref["true_closed_loop"]["one_step_true_ky_peak"],
                               places=5)
        self.assertEqual(e["n_closed_windows"], ref["n_closed"])

    def test_digest_stable(self):
        self.assertEqual(analyze({})["digest"], self.d["digest"])


class TestVerdicts(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(analyze({"dt": 0.05})["verdict"]["verdict"], "PASS")
        self.assertEqual(analyze({"du_eff": 0.80})["verdict"]["verdict"], "PASS")

    def test_violation(self):
        for p in ({"dt": 0.30}, {"du_eff": 0.35},
                  {"Q": 0.40}, {"W": 0.50}):
            d = analyze(p)
            self.assertEqual(d["verdict"]["verdict"], "VIOLATION", p)
            self.assertTrue(d["evidence"]["soundness_holds"], p)

    def test_review(self):
        self.assertEqual(analyze({})["verdict"]["verdict"], "REVIEW")

    def test_recalibrate(self):
        d = decide({"du_eff": 0.55},
                   {"sup_rate_max": 0.7},
                   {"physical_init_empty": True, "n_physical_init": 0})
        self.assertEqual(d["verdict"], "RECALIBRATE")

    def test_soundness_all_configs(self):
        with open(os.path.join(ROOT, "perception_external",
                               "results_external.json"),
                  encoding="utf-8") as fh:
            ref_rows = json.load(fh)["results"]
        for d in ref_rows:
            p = {"dt": d["dt"], "du_eff": d["du_eff"], "Q": d["Q"],
                 "W": d["W"]}
            e = analyze(p)["evidence"]
            self.assertTrue(e["soundness_holds"], p)
            self.assertAlmostEqual(e["sup_rate_max"], d["cap_sup_rate"],
                                   places=5, msg=str(p))

    def test_actions_are_actionable(self):
        d = analyze({"dt": 0.30})
        self.assertGreater(len(d["verdict"]["actions"]), 1)
        self.assertTrue(any("控制周期" in a for a in d["verdict"]["actions"]))

    def test_disclaimer(self):
        self.assertIn("不是形式化证明或安全认证材料", analyze({})["disclaimer"])


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = analyze({})

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = os.path.join(td, "a.html"), os.path.join(td, "b.html")
            build(self.d, a)
            build(self.d, b)
            with open(a, encoding="utf-8") as f1, \
                    open(b, encoding="utf-8") as f2:
                self.assertEqual(f1.read(), f2.read())

    def test_content_and_svg(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "r.html")
            build(self.d, p)
            with open(p, encoding="utf-8") as fh:
                s = fh.read()
            for t in ("REVIEW", "免责声明", "0.5713", "K3", "sound",
                      "建议动作", "本次输入"):
                self.assertIn(t, s, t)
            self.assertEqual(s.count("<svg "), 2)
            for svg in re.findall(r"<svg .*?</svg>", s, re.S):
                ET.fromstring(svg)


class TestCLI(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "-m", "product_mvp.cli",
                               *args], cwd=ROOT, capture_output=True,
                              text=True, timeout=120)

    def test_example_and_schema(self):
        self.assertEqual(self._run("example").returncode, 0)
        s = json.loads(self._run("schema").stdout)
        self.assertEqual(len(s), 12)
        self.assertIn("dt", s)

    def test_run_default(self):
        r = self._run("run", "--quiet")
        self.assertEqual(r.returncode, 0)       # REVIEW → 0

    def test_run_violation_exitcode(self):
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "p.json")
            with open(fp, "w", encoding="utf-8") as fh:
                json.dump({"dt": 0.30}, fh)
            r = self._run("run", "--params", fp, "--quiet")
            self.assertEqual(r.returncode, 2)   # VIOLATION → 2

    def test_run_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            r = self._run("run", "--out", td)
            self.assertEqual(r.returncode, 0)
            self.assertTrue(os.path.isfile(os.path.join(td, "result.json")))
            self.assertTrue(os.path.isfile(os.path.join(td, "report.html")))
            with open(os.path.join(td, "result.json"),
                      encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertEqual(d["verdict"]["verdict"], "REVIEW")

    def test_bad_input_exitcode(self):
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "p.json")
            with open(fp, "w", encoding="utf-8") as fh:
                json.dump({"dt": 99}, fh)
            r = self._run("run", "--params", fp)
            self.assertEqual(r.returncode, 4)
            self.assertIn("E_FIELD_RANGE", r.stderr)


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer
        import server
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.srv.server_address[1]
        cls.th = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.th.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def _get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as r:
            return r.status, r.read().decode("utf-8")

    def _post(self, path, obj, ctype="application/json"):
        data = (json.dumps(obj).encode() if ctype == "application/json"
                else str(obj).encode())
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",
                                     data=data,
                                     headers={"Content-Type": ctype})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8")

    def test_health(self):
        c, s = self._get("/api/health")
        self.assertEqual(c, 200)
        self.assertEqual(json.loads(s)["status"], "ok")

    def test_form(self):
        c, s = self._get("/")
        self.assertEqual(c, 200)
        self.assertIn("<form", s)
        self.assertIn("du_eff", s)
        self.assertIn("免责", s)

    def test_schema_endpoint(self):
        c, s = self._get("/api/schema")
        self.assertEqual(c, 200)
        self.assertEqual(len(json.loads(s)), 12)

    def test_api_analyze(self):
        c, s = self._post("/api/analyze", {})
        self.assertEqual(c, 200)
        d = json.loads(s)
        self.assertEqual(d["verdict"]["verdict"], "REVIEW")
        self.assertIn("digest", d)

    def test_api_bad_range(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/analyze",
            data=json.dumps({"dt": 99}).encode(),
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(req, timeout=30)
        self.assertEqual(c.exception.code, 400)
        self.assertEqual(json.loads(c.exception.read())["error"],
                         "E_FIELD_RANGE")

    def test_run_form(self):
        from urllib.parse import urlencode
        vals = {k: DEFAULTS[k] for k in SPEC}
        c, s = self._post("/run", urlencode(vals),
                          "application/x-www-form-urlencoded")
        self.assertEqual(c, 200)
        self.assertIn("<svg ", s)
        self.assertIn("免责声明", s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
