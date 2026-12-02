"""wf.pcb.ground-split 的判据用例（合成数据，不依赖真实设计）。"""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "workflows", "pcb_ground_split")
if WF not in sys.path:
    sys.path.insert(0, WF)

_spec = importlib.util.spec_from_file_location("gs_run", os.path.join(WF, "run.py"))
gs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gs)


def make_data():
    def node(ref, pin):
        return {"refdes": ref, "pin": pin}
    return {
        "parts": [{"refdes": "R1", "primitive": "RES_0603_10K"},
                  {"refdes": "FB1", "primitive": "FB_0805"}],
        "nets": [
            {"name": "AGND", "nodes": [node("U1", "1"), node("FB1", "2")]},
            {"name": "DGND", "nodes": [node("U2", "1"), node("FB1", "1")]},
            {"name": "PGND", "nodes": [node("U3", "1")]},
            {"name": "SIG", "nodes": [node("U1", "2"), node("U2", "2")]},
            {"name": "SER", "nodes": [node("U1", "3"), node("R1", "1")]},
            {"name": "N1", "nodes": [node("R1", "2"), node("U2", "3")]},
            {"name": "STUB", "nodes": [node("U3", "2")]},
        ],
    }


PINS = {
    ("AGND", "U1", "1"): (0.0, 0.0),
    ("DGND", "U2", "1"): (10.0, 0.0),
    ("PGND", "U3", "1"): (20.0, 0.0),
    ("SIG", "U1", "2"): (1.0, 0.0),
    ("SIG", "U2", "2"): (9.0, 0.0),
    ("SER", "U1", "3"): (1.0, 1.0),
    ("SER", "R1", "1"): (2.0, 1.0),
    ("N1", "R1", "2"): (3.0, 1.0),
    ("N1", "U2", "3"): (8.0, 1.0),
    ("DGND", "FB1", "1"): (10.0, 0.5),
    ("AGND", "FB1", "2"): (10.5, 0.5),
}


class GroundSplitTest(unittest.TestCase):
    def test_bridges(self):
        res = gs.analyze(make_data(), PINS)
        self.assertEqual(res["bridges"], ["FB1"])

    def test_crossing_and_series(self):
        res = gs.analyze(make_data(), PINS)
        names = {c["net"] for c in res["crossing"]}
        self.assertIn("SIG", names)          # U1(AGND) ↔ U2(DGND)
        self.assertIn("SER", names)          # 经 R1 到 N1 → U2(DGND)
        self.assertNotIn("N1", names)        # 桩网络去重
        self.assertNotIn("STUB", names)      # 单地

    def test_bridge_distance(self):
        res = gs.analyze(make_data(), PINS)
        sig = [c for c in res["crossing"] if c["net"] == "SIG"][0]
        self.assertEqual(sig["bridge_distance"]["bridge"], "FB1")
        self.assertAlmostEqual(sig["bridge_distance"]["distance_mm"], 1.118, places=3)

    def test_ipc_parse_normalizes_pin_sign(self):
        line = "327DGND             FB14  -1          A01X+057379Y+055932X1400Y1150R090 S1\n"
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.ipc")
            open(p, "w", encoding="utf-8").write(line)
            pins = gs.parse_ipc(p)
        self.assertIn(("DGND", "FB14", "1"), pins)
        self.assertAlmostEqual(pins[("DGND", "FB14", "1")][0], 5.7379, places=4)


if __name__ == "__main__":
    unittest.main()
