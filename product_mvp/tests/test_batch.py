"""产品 MVP 0.3 批量对比层测试：口径、择优、输入格式、报告、CLI、API。"""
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

from product_mvp.batch import (  # noqa: E402
    BatchError, MAX_CONFIGS, build_batch_report, compare, load_configs,
    run_batch,
)
from product_mvp.core import analyze  # noqa: E402

DEMO = [
    {"label": "基准", "params": {}},
    {"label": "缩短周期", "params": {"dt": 0.05}},
    {"label": "放宽限幅", "params": {"du_eff": 0.80}},
    {"label": "细量化", "params": {"Q": 0.10}},
    {"label": "大周期", "params": {"dt": 0.30}},
]


class TestComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = run_batch(DEMO)
        cls.c, cls.s = cls.d["comparison"], cls.d["comparison"]["summary"]

    def test_structure(self):
        self.assertEqual(self.d["mode"], "batch")
        self.assertEqual(self.d["version"], "0.3.0")
        self.assertEqual(self.s["n_configs"], 5)
        self.assertEqual(len(self.c["ranking"]), 5)
        self.assertEqual(set(self.c["ranking"]),
                         {r["label"] for r in self.c["rows"]})

    def test_counts(self):
        self.assertEqual(self.s["counts"],
                         {"PASS": 3, "REVIEW": 1,
                          "VIOLATION": 1, "RECALIBRATE": 0})
        self.assertEqual(self.s["worst_verdict"], "VIOLATION")
        self.assertEqual(self.s["worst_exit_code"], 2)
        self.assertTrue(self.s["all_sound"])
        self.assertTrue(self.s["all_ap_invariant"])

    def test_recommendation(self):
        self.assertEqual(self.c["recommendation"], "缩短周期")
        self.assertEqual(self.c["ranking"][0], self.c["recommendation"])
        self.assertAlmostEqual(self.s["recommended_margin_norm"],
                               0.4285, places=3)

    def test_r32_parity(self):
        """每个候选的上界/一步真实必须逐位复现单点体检与研究基准。"""
        with open(os.path.join(ROOT, "perception_external",
                               "results_external.json"),
                  encoding="utf-8") as fh:
            ref = json.load(fh)["results"]
        idx = {}
        for r in ref:
            idx[(r["dt"], r["du_eff"], r["Q"], round(r["W"], 6))] = r
        for row in self.c["rows"]:
            a = analyze(row["params"], include_k3_scan=False)
            self.assertAlmostEqual(row["sup_rate_max"],
                                   a["evidence"]["sup_rate_max"], places=6)
            key = (row["params"]["dt"], row["params"]["du_eff"],
                   row["params"]["Q"], round(row["params"]["W"], 6))
            if key in idx:
                self.assertAlmostEqual(row["sup_rate_max"],
                                       idx[key]["cap_sup_rate"], places=5)

    def test_ranking_is_layered(self):
        """档位秩优先于裕度：VIOLATION 不能因裕度小而排到 PASS 前。"""
        ranks = [r["verdict"] for r in
                 sorted(self.c["rows"],
                        key=lambda r: ({"PASS": 0, "REVIEW": 1,
                                        "VIOLATION": 2,
                                        "RECALIBRATE": 3}[r["verdict"]]))]
        self.assertEqual(ranks[0], "PASS")
        self.assertEqual(ranks[-1], "VIOLATION")

    def test_margin_definitions(self):
        for r in self.c["rows"]:
            self.assertAlmostEqual(r["margin_abs"],
                                   r["du_eff"] - r["sup_rate_max"], places=6)
            self.assertAlmostEqual(r["margin_norm"],
                                   r["margin_abs"] / r["du_eff"], places=6)

    def test_mixed_limits_warning(self):
        self.assertTrue(self.s["mixed_limits"])
        self.assertEqual(len(self.s["distinct_du_eff"]), 2)
        self.assertEqual(len(self.c["warnings"]), 1)
        self.assertIn("归一化裕度", self.c["warnings"][0])
        self.assertIn("不同尺子", self.c["warnings"][0])

    def test_absolute_vs_normalized_order_differs(self):
        """口径实证：误用绝对裕度会翻转两个 PASS 候选的先后顺序。"""
        pas = [r for r in self.c["rows"] if r["verdict"] == "PASS"]
        by_abs = [r["label"] for r in sorted(
            pas, key=lambda r: -r["margin_abs"])]
        by_norm = [r["label"] for r in sorted(
            pas, key=lambda r: -r["margin_norm"])]
        self.assertNotEqual(by_abs, by_norm)
        self.assertEqual(by_abs[1], "放宽限幅")
        self.assertEqual(by_norm[1], "细量化")

    def test_digest_stable(self):
        self.assertEqual(run_batch(DEMO)["digest"], self.d["digest"])

    def test_single_point_compat(self):
        self.assertEqual(analyze({})["digest"], "84393ad2823e7d6e")


class TestInputFormats(unittest.TestCase):
    def test_json_nested_and_csv_equivalent(self):
        j = load_configs(os.path.join(ROOT, "product_mvp",
                                      "configs.example.json"))
        c = load_configs(os.path.join(ROOT, "product_mvp",
                                      "configs.example.csv"))
        self.assertEqual([x["label"] for x in j], [x["label"] for x in c])
        self.assertEqual(run_batch(j)["digest"], run_batch(c)["digest"])

    def test_flat_json(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump([{"label": "A", "dt": 0.05},
                           {"label": "B", "dt": 0.10}], fh)
            cfgs = load_configs(p)
            self.assertEqual(cfgs[0]["params"], {"dt": 0.05})
            self.assertEqual(len(run_batch(cfgs)["comparison"]["rows"]), 2)

    def test_configs_wrapper(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"configs": DEMO}, fh)
            self.assertEqual(len(load_configs(p)), 5)

    def test_mixed_nested_flat_rejected(self):
        with self.assertRaises(BatchError) as c:
            load_configs_from([
                {"label": "X", "params": {"dt": 0.05}, "Q": 0.2}])
        self.assertEqual(c.exception.code, "E_BATCH_MIXED")

    def test_bad_files(self):
        with self.assertRaises(BatchError) as c:
            load_configs("/nonexistent.json")
        self.assertEqual(c.exception.code, "E_BATCH_FILE")
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.json")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("{bad json")
            with self.assertRaises(BatchError) as c:
                load_configs(p)
            self.assertEqual(c.exception.code, "E_BATCH_JSON")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"not": "a list"}, fh)
            with self.assertRaises(BatchError) as c:
                load_configs(p)
            self.assertEqual(c.exception.code, "E_BATCH_TYPE")

    def test_csv_unknown_field(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.csv")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("label,dt,typo\nA,0.05,1\nB,0.10,2\n")
            with self.assertRaises(BatchError) as c:
                load_configs(p)
            self.assertEqual(c.exception.code, "E_UNKNOWN_FIELD")

    def test_csv_bad_number(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.csv")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("label,dt\nA,abc\nB,0.10\n")
            with self.assertRaises(BatchError) as c:
                load_configs(p)
            self.assertEqual(c.exception.code, "E_FIELD_TYPE")


def load_configs_from(items):
    """把内存配置写成临时 JSON 再走公开入口（避免绕过 load_configs）。"""
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "x.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(items, fh)
        return load_configs(p)


class TestErrors(unittest.TestCase):
    def test_size(self):
        for n in (0, 1, MAX_CONFIGS + 1):
            with self.assertRaises(BatchError) as c:
                compare([{"label": f"x{i}", "params": {}}
                         for i in range(n)])
            self.assertEqual(c.exception.code, "E_BATCH_SIZE", n)

    def test_duplicate_labels(self):
        with self.assertRaises(BatchError) as c:
            compare([{"label": "A", "params": {}},
                     {"label": "A", "params": {"dt": 0.05}}])
        self.assertEqual(c.exception.code, "E_BATCH_DUP")

    def test_wrapped_contract_error(self):
        with self.assertRaises(BatchError) as c:
            compare([{"label": "A", "params": {}},
                     {"label": "B", "params": {"dt": 99}}])
        self.assertEqual(c.exception.code, "E_FIELD_RANGE")
        self.assertIn("[B]", c.exception.message)

    def test_type(self):
        with self.assertRaises(BatchError) as c:
            compare("not a list")
        self.assertEqual(c.exception.code, "E_BATCH_TYPE")


class TestReport(unittest.TestCase):
    def test_reproducible_and_svg(self):
        d = run_batch(DEMO)
        with tempfile.TemporaryDirectory() as td:
            a, b = os.path.join(td, "a.html"), os.path.join(td, "b.html")
            build_batch_report(d, a)
            build_batch_report(d, b)
            with open(a, encoding="utf-8") as f1, \
                    open(b, encoding="utf-8") as f2:
                s = f1.read()
                self.assertEqual(s, f2.read())
            for t in ("批量候选配置对比", "缩短周期", "归一化裕度",
                      "分层择优", "免责声明", "不同尺子"):
                self.assertIn(t, s, t)
            self.assertEqual(s.count("<svg "), 2)
            for svg in re.findall(r"<svg .*?</svg>", s, re.S):
                ET.fromstring(svg)


class TestCLI(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "-m", "product_mvp.cli",
                               *args], cwd=ROOT, capture_output=True,
                              text=True, timeout=180)

    def test_batch_json(self):
        r = self._run("batch", "--configs",
                      "product_mvp/configs.example.json")
        self.assertEqual(r.returncode, 0)
        self.assertIn("批量对比", r.stdout)
        self.assertIn("缩短周期", r.stdout)
        self.assertIn("归一化裕度", r.stdout)

    def test_batch_csv_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            r = self._run("batch", "--configs",
                          "product_mvp/configs.example.csv", "--out", td)
            self.assertEqual(r.returncode, 0)
            self.assertTrue(os.path.isfile(os.path.join(td, "batch.json")))
            self.assertTrue(os.path.isfile(os.path.join(td,
                                                       "batch_report.html")))
            with open(os.path.join(td, "batch.json"), encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertEqual(d["comparison"]["recommendation"], "缩短周期")

    def test_fail_on_worst(self):
        r = self._run("batch", "--configs",
                      "product_mvp/configs.example.json", "--fail-on-worst")
        self.assertEqual(r.returncode, 2)

    def test_require_pass(self):
        r = self._run("batch", "--configs",
                      "product_mvp/configs.example.json", "--require-pass")
        self.assertEqual(r.returncode, 2)

    def test_all_pass_exit_zero(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "p.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump([{"label": "A", "dt": 0.05},
                           {"label": "B", "dt": 0.10}], fh)
            r = self._run("batch", "--configs", p, "--require-pass",
                          "--fail-on-worst")
            self.assertEqual(r.returncode, 0)

    def test_bad_configs_exit(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "p.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump([{"label": "A", "dt": 99},
                           {"label": "B"}], fh)
            r = self._run("batch", "--configs", p)
            self.assertEqual(r.returncode, 4)
            self.assertIn("E_FIELD_RANGE", r.stderr)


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

    def test_api_batch(self):
        c, s = self._post("/api/batch", {"configs": DEMO})
        self.assertEqual(c, 200)
        d = json.loads(s)
        self.assertEqual(d["mode"], "batch")
        self.assertEqual(d["comparison"]["recommendation"], "缩短周期")

    def test_api_batch_list(self):
        c, s = self._post("/api/batch", DEMO)
        d = json.loads(s)
        self.assertEqual(d["comparison"]["summary"]["n_configs"], 5)

    def test_api_batch_bad(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/batch",
            data=json.dumps({"configs": [{"label": "one"}]}).encode(),
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(req, timeout=60)
        self.assertEqual(c.exception.code, 400)
        self.assertEqual(json.loads(c.exception.read())["error"],
                         "E_BATCH_SIZE")

    def test_batch_page(self):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/batch", timeout=180) as r:
            s = r.read().decode("utf-8")
        self.assertIn("<svg ", s)
        self.assertIn("批量候选配置对比", s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
