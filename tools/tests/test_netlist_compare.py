"""网表比较工具的正反用例。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.abspath(os.path.join(HERE, "..", "domains", "sch",
                                    "netlist_compare", "run.py"))

NET_TMPL = """FILE_TYPE = EXPANDEDNETLIST;
NET_NAME
 {name}
 '{path}':
NODE_NAME\t{ref1} 1
 '{path}':
 'A':
;
NODE_NAME\t{ref2} 2
 '{path}':
 'B':
;
END.
"""

PRT = """FILE_TYPE = EXPANDEDPARTLIST;
PART_NAME
 R1 'RES_0603_10K':;
SECTION_NUMBER 1
 '@r1':
 SECTION='';
END.
"""


class NetlistCompareTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def make(self, name: str, net_name: str, ref2: str) -> str:
        d = os.path.join(self.root, name)
        os.makedirs(d)
        with open(os.path.join(d, "pstxnet.dat"), "w", encoding="utf-8") as f:
            f.write(NET_TMPL.format(name=net_name, path="@p", ref1="R1",
                                    ref2=ref2))
        with open(os.path.join(d, "pstxprt.dat"), "w", encoding="utf-8") as f:
            f.write(PRT)
        with open(os.path.join(d, "pstchip.dat"), "w", encoding="utf-8") as f:
            f.write("FILE_TYPE=LIBRARY_PARTS;\n")
        return d

    def run_tool(self, a: str, b: str) -> tuple[int, dict]:
        out = os.path.join(self.root, "diff.json")
        proc = subprocess.run([sys.executable, TOOL, "--ref", a, "--cand", b,
                               "--out", out], capture_output=True, text=True,
                              encoding="utf-8")
        payload = {}
        if os.path.exists(out):
            with open(out, encoding="utf-8") as f:
                payload = json.load(f)
        return proc.returncode, payload

    def test_equal(self) -> None:
        a = self.make("a", "'N1'", "C1")
        b = self.make("b", "'N1'", "C1")
        rc, payload = self.run_tool(a, b)
        self.assertEqual(rc, 0)
        self.assertTrue(payload["equal"])

    def test_name_diff(self) -> None:
        a = self.make("a", "'N1'", "C1")
        b = self.make("b", "'N2'", "C1")
        rc, payload = self.run_tool(a, b)
        self.assertEqual(rc, 5)
        self.assertEqual(payload["only_in_ref"], ["N1"])
        self.assertEqual(payload["only_in_cand"], ["N2"])

    def test_connection_diff(self) -> None:
        a = self.make("a", "'N1'", "C1")
        b = self.make("b", "'N1'", "C2")
        rc, payload = self.run_tool(a, b)
        self.assertEqual(rc, 5)
        self.assertEqual(payload["connection_diffs"][0]["net"], "N1")


if __name__ == "__main__":
    unittest.main()
