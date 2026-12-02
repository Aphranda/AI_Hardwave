"""wf.pcb.drc 的日志解析与前置检查用例（不启动 Cadence）。"""

from __future__ import annotations

import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "workflows", "pcb_drc")
if WF not in sys.path:
    sys.path.insert(0, WF)

_spec = importlib.util.spec_from_file_location("pcb_drc_run", os.path.join(WF, "run.py"))
drc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drc)

SAMPLE = """
(    DRC Update                                                       )
 ========= check shapes                       0:00:00
 ========= check nets                         0:00:01

 ..... Total number of DRC errors  0

 ..... DRC update completed, total CPU time   0:00:01
"""


class PcbDrcTest(unittest.TestCase):
    def test_parse_log_zero(self):
        p = drc.parse_log(SAMPLE)
        self.assertEqual(p["errors"], 0)
        self.assertTrue(p["completed"])
        self.assertEqual(len(p["checks"]), 2)
        self.assertEqual(p["checks"][1]["name"], "check nets")

    def test_parse_log_errors(self):
        p = drc.parse_log(SAMPLE.replace("DRC errors  0", "DRC errors  7"))
        self.assertEqual(p["errors"], 7)

    def test_missing_brd_returns_1(self):
        rc = drc.main(["--brd", "nope.brd", "--out-root", os.path.join(REPO, "out", "_scratch", "drc-test")])
        self.assertEqual(rc, 1)

    def test_sha256(self):
        p = os.path.join(REPO, "README.md")
        if os.path.exists(p):
            self.assertEqual(len(drc.sha256(p)), 64)


if __name__ == "__main__":
    unittest.main()
