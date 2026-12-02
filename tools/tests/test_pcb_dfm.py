"""wf.pcb.dfm-review 的规则与判定用例（不依赖真实 DFM 报告）。"""

from __future__ import annotations

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "workflows", "pcb_dfm_review")
if WF not in sys.path:
    sys.path.insert(0, WF)

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pcb_dfm_run", os.path.join(WF, "run.py"))
dfm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dfm)

try:  # pdf_parse 与 run 同目录
    import pdf_parse  # noqa: E402
except Exception:  # pragma: no cover
    pdf_parse = None


class TestCatalog(unittest.TestCase):
    def test_rules_loaded(self):
        rules = dfm.load_rules()
        self.assertEqual(len(rules["rules"]), 24)
        ids = {r["id"] for r in rules["rules"]}
        self.assertEqual(len(ids), 24)
        for r in rules["rules"]:
            if r["kind"] in ("min", "max"):
                self.assertEqual(len(r["thresholds"]), 3, r["id"])
                self.assertIn(r["ipc"] if r["ipc"] else None,
                              [None, "L1", "L5", "L8", "L10", "L11"])


class TestMatch(unittest.TestCase):
    def test_alias_match(self):
        rules = dfm.load_rules()["rules"]
        self.assertEqual(dfm.match_rule("焊盘间距 Max[1206]", rules)["id"], "H-20")
        self.assertEqual(dfm.match_rule("SMD 到 SMD", rules)["id"], "H-03")
        self.assertEqual(dfm.match_rule("插件孔到板边", rules)["id"], "H-07")
        self.assertIsNone(dfm.match_rule("不存在的项目", rules))


class TestSemantics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = {r["name"]: r for r in dfm.load_rules()["rules"]}

    def _eval(self, name, mm):
        return dfm.eval_item({"measured_mm": mm}, self.rules[name])

    def test_min_danger(self):
        r = self._eval("铜到板边", 0.0)
        self.assertEqual(r["hqdfm_level"], "危险")
        self.assertEqual(r["ipc_verdict"], "不符合")

    def test_min_warn(self):
        # 14.28 mil = 0.3627 mm，低于 t1(15 mil)，高于 t0(10 mil)
        r = self._eval("SMD 到板边", 14.28 * 0.0254)
        self.assertEqual(r["hqdfm_level"], "警告")
        self.assertEqual(r["ipc_verdict"], "不符合")  # IPC L10 0.50 mm

    def test_max_danger(self):
        r = self._eval("Chip 焊盘间距 Max[0603]", 0.86)
        self.assertEqual(r["hqdfm_level"], "危险")

    def test_max_border_warn(self):
        r = self._eval("Chip 焊盘间距 Max[1206]", 2.00)
        self.assertEqual(r["hqdfm_level"], "警告")

    def test_info_needs_review(self):
        r = self._eval("无效过孔", 0.0)
        self.assertEqual(r["hqdfm_level"], "人工复核")

    def test_mil_conversion(self):
        self.assertAlmostEqual(dfm.to_mm(8, "mil"), 0.2032, places=6)


class TestPdfParse(unittest.TestCase):
    def _make_pdf(self, td):
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page(width=600, height=800)
        page.insert_text((40, 100), "EDGE", fontsize=8)
        page.insert_text((105, 100), "8,11,15mil", fontsize=8)
        page.insert_text((150, 100), "0.00mil", fontsize=8)
        page.insert_text((460, 100), "1.00,2.00", fontsize=8)
        page.insert_text((525, 100), "13", fontsize=8)
        page.insert_text((560, 100), "DANGER", fontsize=8)
        page.insert_text((40, 300), "SMDEDGE", fontsize=8)
        page.insert_text((105, 300), "10,15,20mil", fontsize=8)
        page.insert_text((150, 300), "14.28mil", fontsize=8)
        page.insert_text((460, 300), "70.18,0.18", fontsize=8)
        page.insert_text((525, 300), "2", fontsize=8)
        page.insert_text((560, 300), "WARN", fontsize=8)
        path = os.path.join(td, "r.pdf")
        doc.save(path)
        return path

    def test_parse_rows(self):
        import tempfile
        self.assertIsNotNone(pdf_parse, "pdf_parse 未导入")
        with tempfile.TemporaryDirectory() as td:
            pdf = self._make_pdf(td)
            items, meta = pdf_parse.parse_report(pdf)
        self.assertEqual(len(items), 2)
        a = items[0]
        self.assertEqual(a["name"], "EDGE")
        self.assertEqual(a["rule_numbers"], [8.0, 11.0, 15.0])
        self.assertEqual(a["unit"], "mil")
        self.assertAlmostEqual(a["value_mm"], 0.0)
        self.assertEqual(a["count"], "13")
        self.assertEqual(a["level"], "DANGER")
        b = items[1]
        self.assertAlmostEqual(b["value_mm"], 14.28 * 0.0254, places=5)
        self.assertEqual(b["level"], "WARN")


class TestVerdictInput(unittest.TestCase):
    def test_items_schema(self):
        items, schema = dfm.load_items(os.path.join(
            REPO, "out", "review", "MTS-500-pcb", "20261202-153000", "dfm_items.json")) \
            if os.path.exists(os.path.join(REPO, "out", "review", "MTS-500-pcb",
                                          "20261202-153000", "dfm_items.json")) else ([], "")
        if items:
            self.assertEqual(len(items), 20)
            self.assertIn("review.mts500.pcb.v1", schema)


if __name__ == "__main__":
    unittest.main()
