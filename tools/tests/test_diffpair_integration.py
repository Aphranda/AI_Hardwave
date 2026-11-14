"""集成用例：跑完整工作流（无 DSN），断言 verdict/receipt/state/evidence。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.abspath(os.path.join(HERE, "..", "workflows", "sch_diffpair", "run.py"))

XNET = """FILE_TYPE = EXPANDEDNETLIST;
NET_NAME
 'USB2_D_P_2_MODULE_X'
NODE_NAME\tU59 7
 '@u59.7':
 'D_P':
;
NET_NAME
 'USB2_D_N_2_MODULE_X'
NODE_NAME\tU59 8
 '@u59.8':
 'D_N':
;
END.
"""
XPRT = """FILE_TYPE = EXPANDEDPARTLIST;
PART_NAME
 U59 'FT2232HQ_QFN_32HQ-REEL_FTD':;
SECTION_NUMBER 1
 '@u59':
 SECTION='';
END.
"""
CHIP = """FILE_TYPE=LIBRARY_PARTS;
primitive 'FT2232HQ_QFN_32HQ-REEL_FTD';
  pin
    '7':
      PIN_NUMBER='(7)';
    '8':
      PIN_NUMBER='(8)';
  end_pin;
end_primitive;
"""


class IntegrationTest(unittest.TestCase):
    def test_full_workflow_without_dsn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in (("pstxnet.dat", XNET), ("pstxprt.dat", XPRT),
                               ("pstchip.dat", CHIP)):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)
            out_root = os.path.join(tmp, "out")
            env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
            proc = subprocess.run(
                [sys.executable, WF, "--netlist", os.path.join(tmp, "pstxnet.dat"),
                 "--out-root", out_root],
                capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            run = os.path.join(out_root, os.listdir(out_root)[0])
            state = json.load(open(os.path.join(run, "state.json"), encoding="utf-8"))
            receipt = json.load(open(os.path.join(run, "receipt.json"), encoding="utf-8"))
            self.assertEqual(state["state"], "SUCCEEDED")
            self.assertEqual(len(state["steps"]), 6)
            self.assertEqual(len(receipt["steps"]), 6)
            self.assertEqual(receipt["verdict"], "FAIL")
            for name in ("command.txt", "summary.json", "environment.json",
                         "findings.json", "report.md"):
                self.assertTrue(os.path.exists(os.path.join(run, name)), name)


if __name__ == "__main__":
    unittest.main()
