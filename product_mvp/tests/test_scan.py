"""产品 MVP 0.2 扫描层测试：R32 锚点、判定、敏感度、报告、CLI、API。"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "product_mvp"))

from product_mvp.scan import (  # noqa: E402
    DEFAULT_VALUES, SCAN_FIELDS, ScanError, build_scan_report, run_scan,
)
from product_mvp.core import analyze  # noqa: E402
from product_mvp.cli import EXIT  # noqa: E402

DT4 = [0.05, 0.10, 0.20, 0.30]


class TestScanBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = run_scan({}, "dt", DT4)

    def test_r32_dt_parity(self):
        """4 个 dt 点逐位复现 R32 外部效度基准。"""
        with open(os.path.join(ROOT, "perception_external",
                               "results_external.json"),
                  encoding="utf-8") as fh:
            ref = json.load(fh)["results"]
        idx = {r["dt"]: r for r in ref
               if r["name"].startswith("dt=") or r["name"] == "基准 R30"}
        for r in self.d["sweep"]["rows"]:
            refrow = idx[r["value"]]
            self.assertAlmostEqual(r["sup_rate_max"],
                                   refrow["cap_sup_rate"], places=5)
            self.assertAlmostEqual(
                r["one_step_true_ky_peak"],
                refrow["true_closed_loop"]["one_step_true_ky_peak"], places=5)

    def test_counts_and_transitions(self):
        s = self.d["sweep"]["summary"]
        self.assertEqual(s["counts"],
                         {"PASS": 2, "REVIEW": 1,
                          "VIOLATION": 1, "RECALIBRATE": 0})
        self.assertEqual(len(s["transitions"]), 2)
        self.assertEqual(s["transitions"][0]["from_verdict"], "PASS")
        self.assertEqual(s["transitions"][1]["to_verdict"], "VIOLATION")
        self.assertTrue(s["monotone_ub"])
        self.assertTrue(s["all_sound"])
        self.assertAlmostEqual(s["ub_argmin"], 0.05)

    def test_mode_and_digest(self):
        self.assertEqual(self.d["mode"], "scan")
        self.assertEqual(self.d["version"], "0.2.0")
        self.assertEqual(self.d["digest"],
                         run_scan({}, "dt", DT4)["digest"])
        for r in self.d["sweep"]["rows"]:
            self.assertIsNotNone(r["digest"])

    def test_scan_mode_skips_k3(self):
        d = analyze({"dt": 0.10}, include_k3_scan=False)
        self.assertTrue(d["scan_mode"])
        self.assertIsNone(d["evidence"]["k3_scan"])
        self.assertEqual(set(analyze({})["evidence"]), set(d["evidence"]))

    def test_default_single_point_digest_unchanged(self):
        """0.2 不得破坏 0.1 的单点结果摘要。"""
        self.assertEqual(analyze({})["digest"], "84393ad2823e7d6e")


class TestSensitivity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.se = run_scan({}, "dt", DT4)["sensitivity"]

    def test_structure(self):
        self.assertEqual(self.se["frac"], 0.10)
        self.assertEqual(self.se["base_verdict"], "REVIEW")
        self.assertAlmostEqual(self.se["ub_base"], 0.571259, places=5)
        self.assertGreaterEqual(self.se["n_fields"], 6)
        self.assertEqual(len(self.se["rows"]), self.se["n_fields"])

    def test_sorted(self):
        v = [r["sensitivity"] for r in self.se["rows"]]
        self.assertEqual(v, sorted(v, reverse=True))
        self.assertEqual(self.se["top_field"], self.se["rows"][0]["field"])

    def test_flip_consistency(self):
        flips = [r["field"] for r in self.se["rows"] if r["verdict_flip"]]
        self.assertEqual(flips, self.se["flip_fields"])
        self.assertEqual(len(flips), self.se["n_verdict_flip"])

    def test_advice(self):
        self.assertIn("最敏感", self.se["advice"])
        self.assertIn(self.se["top_field"], self.se["advice"])

    def test_no_sensitivity(self):
        d = run_scan({}, "dt", DT4, with_sensitivity=False)
        self.assertIsNone(d["sensitivity"])
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "s.html")
            build_scan_report(d, path)
            with open(path, encoding="utf-8") as fh:
                self.assertIn("未启用敏感度", fh.read())


class TestErrors(unittest.TestCase):
    def test_bad_field(self):
        with self.assertRaises(ScanError) as c:
            run_scan({}, "nope", DT4)
        self.assertEqual(c.exception.code, "E_SCAN_FIELD")

    def test_bad_values(self):
        for vals in ([0.2], [0.2] * 13, [0.2, 0.2], [0.2, "x"], 99):
            with self.assertRaises(ScanError) as c:
                run_scan({}, "dt", vals)
            self.assertEqual(c.exception.code, "E_SCAN_VALUES", vals)

    def test_out_of_range(self):
        with self.assertRaises(ScanError) as c:
            run_scan({}, "dt", [0.2, 99])
        self.assertEqual(c.exception.code, "E_FIELD_RANGE")

    def test_bad_frac(self):
        with self.assertRaises(ScanError) as c:
            run_scan({}, "dt", DT4, frac=0.9)
        self.assertEqual(c.exception.code, "E_SCAN_FRAC")

    def test_wrapped_contract_error(self):
        with self.assertRaises(ScanError) as c:
            run_scan({"dt": 99}, "dt", DT4)
        self.assertEqual(c.exception.code, "E_FIELD_RANGE")

    def test_defaults_for_all_fields(self):
        self.assertEqual(set(DEFAULT_VALUES), set(SCAN_FIELDS))
        for f, vals in DEFAULT_VALUES.items():
            self.assertGreaterEqual(len(vals), 2)
            self.assertEqual(len(vals), len(set(vals)))


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = run_scan({}, "dt", DT4)

    def test_reproducible_and_svg(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = os.path.join(td, "a.html"), os.path.join(td, "b.html")
            build_scan_report(self.d, a)
            build_scan_report(self.d, b)
            with open(a, encoding="utf-8") as f1, \
                    open(b, encoding="utf-8") as f2:
                s = f1.read()
                self.assertEqual(s, f2.read())
            self.assertIn("设计空间扫描", s)
            self.assertIn("0.7106", s)
            self.assertIn("免责声明", s)
            self.assertEqual(s.count("<svg "), 2)
            for svg in re.findall(r"<svg .*?</svg>", s, re.S):
                ET.fromstring(svg)


class TestCLI(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "-m", "product_mvp.cli",
                               *args], cwd=ROOT, capture_output=True,
                              text=True, timeout=180)

    def test_scan_default(self):
        r = self._run("scan")
        self.assertEqual(r.returncode, 0)
        self.assertIn("扫描 dt", r.stdout)
        self.assertIn("上界", r.stdout)

    def test_scan_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            r = self._run("scan", "--field", "dt", "--values",
                          "0.05,0.10,0.20,0.30", "--out", td)
            self.assertEqual(r.returncode, 0)
            self.assertTrue(os.path.isfile(os.path.join(td, "scan.json")))
            self.assertTrue(os.path.isfile(os.path.join(td,
                                                       "scan_report.html")))
            with open(os.path.join(td, "scan.json"), encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertEqual(d["sweep"]["summary"]["counts"]["VIOLATION"], 1)

    def test_fail_on_violation(self):
        r = self._run("scan", "--field", "dt", "--values",
                      "0.05,0.10,0.20,0.30", "--fail-on-violation",
                      "--no-sensitivity")
        self.assertEqual(r.returncode, 2)

    def test_bad_field_exit(self):
        r = self._run("scan", "--field", "nope")
        self.assertEqual(r.returncode, 4)
        self.assertIn("E_SCAN_FIELD", r.stderr)

    def test_no_sensitivity(self):
        r = self._run("scan", "--no-sensitivity")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("最敏感", r.stdout)


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer
        from product_mvp import server
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.srv.server_address[1]
        import threading
        cls.th = threading.Thread(target=cls.srv.serve_forever,
                                  daemon=True)
        cls.th.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def _post(self, path, obj):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(obj).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.read().decode("utf-8")

    def test_api_scan(self):
        c, s = self._post("/api/scan", {})
        self.assertEqual(c, 200)
        d = json.loads(s)
        self.assertEqual(d["mode"], "scan")
        self.assertIn("digest", d)
        self.assertIn("sensitivity", d)

    def test_api_scan_custom(self):
        c, s = self._post("/api/scan",
                          {"field": "dt", "values": DT4,
                           "sensitivity": False})
        d = json.loads(s)
        self.assertEqual(len(d["sweep"]["rows"]), 4)
        self.assertIsNone(d["sensitivity"])

    def test_api_scan_bad(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/scan",
            data=json.dumps({"field": "nope"}).encode(),
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(req, timeout=60)
        self.assertEqual(c.exception.code, 400)
        self.assertEqual(json.loads(c.exception.read())["error"],
                         "E_SCAN_FIELD")

    def test_scan_page(self):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/scan", timeout=180) as r:
            s = r.read().decode("utf-8")
        self.assertIn("<svg ", s)
        self.assertIn("设计空间扫描", s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
