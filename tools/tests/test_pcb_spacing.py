"""wf.pcb.spacing-probe 的几何与解析用例（不启动 Allegro）。"""

from __future__ import annotations

import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "workflows", "pcb_spacing_probe")
if WF not in sys.path:
    sys.path.insert(0, WF)

_spec = importlib.util.spec_from_file_location("spacing_run", os.path.join(WF, "run.py"))
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

VERTS = """NET +3.3VD
SHAPE +3.3VD
0 0
0 10
10 10
10 0
END
NET +15V-FIT
SHAPE +15V-FIT
10.5 0
10.5 10
20 10
20 0
END
"""


class SpacingTest(unittest.TestCase):
    def test_parse_verts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "v.txt")
            open(p, "w", encoding="utf-8").write(VERTS)
            sec = sp.parse_verts(p)
        self.assertEqual(len(sec["+3.3VD"]), 1)
        self.assertEqual(len(sec["+3.3VD"][0]), 4)
        self.assertEqual(len(sec["+15V-FIT"]), 1)

    def test_min_gap(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "v.txt")
            open(p, "w", encoding="utf-8").write(VERTS)
            sec = sp.parse_verts(p)
        g = sp.min_gap(sec, "+3.3VD", "+15V-FIT")
        self.assertAlmostEqual(g["distance_mm"], 0.5, places=6)

    def test_seg_dist(self):
        self.assertAlmostEqual(sp.seg_dist((0, 0), (0, 10), (1, 0), (1, 10)), 1.0)
        self.assertAlmostEqual(sp.seg_dist((0, 0), (1, 0), (0, 1), (1, 1)), 1.0)

    def test_marker_skill(self):
        txt = sp.build_marker_skill("PWR03", 0.2032, (65.331, 30.0), 0.1272, "C:/tmp/c.txt")
        self.assertIn("axlDBCreateExternalDRC", txt)
        self.assertIn("0.1272 mm", txt)
        self.assertIn("PWR03", txt)
        self.assertIn("axlSaveDesign", txt)

    def test_tighten_skill(self):
        txt = sp.build_tighten_skill("PWR03", 0.5, "C:/tmp/t.txt")
        self.assertIn("axlCNSGetSpacing", txt)
        self.assertIn("axlCNSSetSpacing", txt)
        self.assertIn("axlDRCUpdate", txt)
        self.assertIn("0.5", txt)

    def test_parse_tighten(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "t.txt")
            open(p, "w", encoding="utf-8").write(
                "before=0.127\nset=t\nupdate=11\ncount=11\n")
            d = sp.parse_tighten(p)
        self.assertEqual(d["before"], "0.127")
        self.assertEqual(d["count"], "11")

    def test_min_gap_closest_points(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "v.txt")
            open(p, "w", encoding="utf-8").write(VERTS)
            sec = sp.parse_verts(p)
        g = sp.min_gap(sec, "+3.3VD", "+15V-FIT")
        self.assertAlmostEqual(g["distance_mm"], 0.5, places=6)
        self.assertAlmostEqual(g["points"]["a"][0], 10.0, places=6)
        self.assertAlmostEqual(g["points"]["b"][0], 10.5, places=6)
        self.assertAlmostEqual(g["points"]["a"][1], g["points"]["b"][1], places=6)

    def test_sweep_gaps(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "v.txt")
            open(p, "w", encoding="utf-8").write(VERTS)
            sec = sp.parse_verts(p)
        pairs = sp.sweep_gaps(sec, 1.0)
        self.assertEqual(len(pairs), 1)
        self.assertAlmostEqual(pairs[0]["distance_mm"], 0.5, places=6)
        self.assertEqual({pairs[0]["a"], pairs[0]["b"]}, {"+3.3VD", "+15V-FIT"})
        self.assertEqual(sp.sweep_gaps(sec, 0.1), [])

    def test_build_skill_all(self):
        txt = sp.build_skill_all("ETCH/PWR03", "C:/tmp/v.txt")
        self.assertIn('axlDBGetShapes("ETCH/PWR03")', txt)
        self.assertIn("axlPolyFromDB", txt)

    def test_voltage_of(self):
        self.assertEqual(sp.voltage_of("+15V-FIT"), "15V")
        self.assertEqual(sp.voltage_of("VCC_IN_15V"), "15V")
        self.assertEqual(sp.voltage_of("N16751257"), "—")

    def test_triage_rows(self):
        pairs = [{"a": "+3.3VD", "b": "+15V-FIT", "distance_mm": 0.1272,
                  "shapes_a": 1, "shapes_b": 1, "points": {}}]
        rows = sp.triage_rows(pairs, {"+3.3VD": ["U1.1"], "+15V-FIT": ["L2.1", "C1.1"]})
        self.assertEqual(rows[0]["voltage_a"], "3.3V")
        self.assertAlmostEqual(rows[0]["deficit_min_mm"], 0.076, places=3)
        self.assertEqual((rows[0]["pins_a"], rows[0]["pins_b"]), (1, 2))
        self.assertIn("外扩", rows[0]["action"])
        md = sp.render_triage(rows, "ETCH/PWR03")
        self.assertIn("分割面处置清单", md)
        self.assertIn("+3.3VD", md)

    def test_layers_parse(self):
        import tempfile
        text = ("LAYER ETCH/GND02\nSHAPE DGND\n0 0\n0 1\n1 1\nEND\n"
                "LAYER ETCH/BOTTOM\nSHAPE +15V-FIT\n5 0\n5 1\n6 1\nEND\n")
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "v.txt")
            open(p, "w", encoding="utf-8").write(text)
            by = sp.parse_verts_by_layer(p)
        self.assertEqual(sorted(by), ["ETCH/BOTTOM", "ETCH/GND02"])
        self.assertIn("DGND", by["ETCH/GND02"])
        self.assertIn("+15V-FIT", by["ETCH/BOTTOM"])

    def test_build_skill_layers(self):
        txt = sp.build_skill_layers(["ETCH/GND02", "ETCH/BOTTOM"], "C:/tmp/v.txt")
        self.assertIn('fprintf(p "LAYER ETCH/GND02', txt)
        self.assertIn('axlDBGetShapes("ETCH/BOTTOM")', txt)

    def test_missing_brd(self):
        rc = sp.main(["--brd", "nope.brd", "--net-a", "A", "--net-b", "B",
                      "--out-root", os.path.join(REPO, "out", "_scratch", "sp-test")])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
