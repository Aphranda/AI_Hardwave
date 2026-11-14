"""差分极性检查工作流的函数级用例（夹具在内存里构造，不依赖真实设计）。"""

from __future__ import annotations

import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.abspath(os.path.join(HERE, "..", "workflows", "sch_diffpair",
                                   "run.py"))


def load():
    spec = importlib.util.spec_from_file_location("diffpair_run", RUN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class DiffpairUnitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = load()

    def test_suffix_and_net_polarity(self) -> None:
        self.assertEqual(self.m.suffix("PROBE1_DCK_P"), ("PROBE1_DCK", "P"))
        self.assertEqual(self.m.suffix("PROBE1_DCK_N"), ("PROBE1_DCK", "N"))
        self.assertEqual(self.m.net_polarity("PROBE1_DCK_N"), ("PROBE1_DCK", "N"))
        # 层级名里极性在中间
        base, pol = self.m.net_polarity("USB2_D_P_2_MODULE_INTERFACE_4_CELL_USB_JTAG")
        self.assertEqual(pol, "P")
        self.assertEqual(base, "USB2_D")

    def test_classify_bridge(self) -> None:
        self.assertEqual(self.m.classify_bridge("R", True), "differential_termination")
        self.assertEqual(self.m.classify_bridge("C", True), "same_pair_bridge")
        self.assertEqual(self.m.classify_bridge("C", False), "unrelated_bridge")
        self.assertEqual(self.m.classify_bridge("L", False), "unrelated_bridge")

    def test_find_crossings_categories(self) -> None:
        nets = {
            "A_P": {("R1", "1"), ("R1", "2")},
            "A_N": {("R1", "2")},
            "X_P": {("C1", "1")},
            "Y_N": {("C1", "2")},
        }
        pins = {("R1", "1"): "A_P", ("R1", "2"): "A_N",
                ("C1", "1"): "X_P", ("C1", "2"): "Y_N"}
        out = self.m.find_crossings(nets, pins)
        cats = {(c["part"], c["category"]) for c in out}
        self.assertIn(("R1", "differential_termination"), cats)
        self.assertIn(("C1", "unrelated_bridge"), cats)

    def test_pathcheck_edge_rules(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pathcheck",
            os.path.join(HERE, "..", "domains", "sch", "diffpair", "pathcheck.py"))
        pc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pc)
        ref_pins = {
            "R1": {"1": "A_P", "2": "B_P"},     # 串联（不同基名）
            "R2": {"1": "C_P", "2": "C_N"},     # 端接（同基名）
            "D1": {"1": "D_P", "2": "GND"},     # 一端无极性 → 不通
            "U1": {"1": "E_P", "2": "F_N", "3": "G_P"},  # 多脚 → terminal
        }
        pt = {"devices": [{"refdes": ["U1"], "pairs": [["1", "2"]]}]}
        adj, terms = pc.build_graph(ref_pins, pt)
        self.assertIn(("B_P", "R1", "series"), adj["A_P"])
        self.assertNotIn("C_P", adj)          # 端接不成边
        self.assertNotIn("D_P", adj)          # ESD/无极性端不成边
        self.assertIn("U1", terms["E_P"])
        self.assertIn(("F_N", "U1", "passthrough:1-2"), adj["E_P"])

    def test_dedupe_paths(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pathcheck2",
            os.path.join(HERE, "..", "domains", "sch", "diffpair", "pathcheck.py"))
        pc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pc)
        paths = [
            {"from": "U70.3", "to": "J57.A10"},
            {"from": "J57.A10", "to": "U70.3"},
        ]
        self.assertEqual(len(pc.dedupe_paths(paths)), 1)

    def test_waiver_id_format(self) -> None:
        self.assertEqual(self.m.waiver_id("pinmap", "U59.7"), "pinmap:u59.7")
        self.assertEqual(self.m.waiver_id("port", "PAGE", "BLOCK", "SFP_RX_P"),
                         "port:page:block:sfp_rx_p")

    def test_baseline_drift_detects_change(self) -> None:
        drift = self.m.baseline_drift({"nets": 1, "pins": 2, "pairs": 3,
                                       "unpaired": 0, "pinmap_mismatch": 0,
                                       "port_rows": 0, "port_crossings": 0})
        # 基线存在时，至少有一项与真实设计不符
        self.assertTrue(isinstance(drift, list))
        if os.path.exists(self.m.BASELINE):
            self.assertGreaterEqual(len(drift), 1)


if __name__ == "__main__":
    unittest.main()
