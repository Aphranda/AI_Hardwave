"""pst_netlist 解析库的正反用例（用最小合成网表，不依赖真实设计）。"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.abspath(os.path.join(HERE, "..", "common"))
if COMMON not in sys.path:
    sys.path.insert(0, COMMON)

import pst_netlist  # noqa: E402

XNET = """FILE_TYPE = EXPANDEDNETLIST;
NET_NAME
 'N1'
 '@R1.1':
 C_SIGNAL='@n1';
NODE_NAME\tR1 1
 '@R1.1':
 'A':
SCH_LOC='(10,20)'
;
NODE_NAME\tC1 2
 '@C1.2':
 'B':
SCH_LOC='(30,40)'
;
NET_NAME
 'N2'
 '@R1.2':
NODE_NAME\tR1 2
 '@R1.2':
 'A':
SCH_LOC='(10,20)'
;
END.
"""

XPRT = """FILE_TYPE = EXPANDEDPARTLIST;
PART_NAME
 R1 'RES_0603_10K':;

SECTION_NUMBER 1
 '@R1':
 C_PATH='@r1',
 P_PATH='@p1',
 PRIM_FILE='.\\pstchip.dat',
 XY='(10,20)',
 SCH_ORIENT='(0)',
 SCH_MIRROR='(0)',
 SCH_BBOX='(10,20,20,30)',
 SECTION='';

PART_NAME
 C1 'CAP_0603_100N':;

SECTION_NUMBER 1
 '@C1':
 XY='(30,40)',
 SECTION='';
END.
"""

CHIP = """FILE_TYPE=LIBRARY_PARTS;
primitive 'RES_0603_10K';
  pin
    '1':
      PIN_NUMBER='(1)';
      PINUSE='UNSPEC';
    '2':
      PIN_NUMBER='(2)';
      PINUSE='UNSPEC';
  end_pin;
  body
    PART_NAME='RES';
    JEDEC_TYPE='0603';
    VALUE='10K';
  end_body;
end_primitive;
primitive 'CAP_0603_100N';
  pin
    '1':
      PIN_NUMBER='(1)';
      PINUSE='UNSPEC';
  end_pin;
  body
    PART_NAME='CAP';
    JEDEC_TYPE='0603';
    VALUE='100nF';
  end_body;
end_primitive;
"""


class PstNetlistTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        for name, text in (("pstxnet.dat", XNET), ("pstxprt.dat", XPRT),
                           ("pstchip.dat", CHIP)):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
                f.write(text)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_counts(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        self.assertEqual(len(data["nets"]), 2)
        self.assertEqual(sum(len(n["nodes"]) for n in data["nets"]), 3)
        self.assertEqual(len(data["parts"]), 2)
        self.assertEqual(len(data["primitives"]), 2)

    def test_net_names_and_nodes(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        self.assertEqual([n["name"] for n in data["nets"]], ["N1", "N2"])
        first = data["nets"][0]["nodes"]
        self.assertEqual(first[0]["refdes"], "R1")
        self.assertEqual(first[0]["pin"], "1")
        self.assertEqual(first[0]["pin_name"], "A")
        self.assertEqual(first[0]["sch_loc"], "(10,20)")

    def test_part_value_from_chip(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        values = {p["refdes"]: p["value"] for p in data["parts"]}
        self.assertEqual(values, {"R1": "10K", "C1": "100nF"})

    def test_sources_hashed(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        for role in ("netlist", "parts", "chip"):
            self.assertEqual(len(data["sources"][role]["sha256"]), 64)

    def test_bom_value_missing(self) -> None:
        data = {"nets": [], "parts": [{"refdes": "R1", "primitive": "RES", "value": ""}],
                "primitives": {}}
        summary = pst_netlist.summarize(data)
        codes = {c["id"]: c for c in summary["checks"]}
        self.assertEqual(codes["BOM-VALUE-MISSING"]["level"], "INFO")

    def test_bom_value_present_no_flag(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        summary = pst_netlist.summarize(data)
        codes = {c["id"] for c in summary["checks"]}
        self.assertNotIn("BOM-VALUE-MISSING", codes)

    def test_summary_checks(self) -> None:
        data = pst_netlist.load(os.path.join(self.dir, "pstxnet.dat"))
        summary = pst_netlist.summarize(data)
        codes = {c["id"]: c for c in summary["checks"]}
        self.assertEqual(codes["NET-SINGLE-NODE"]["level"], "WARN")
        self.assertEqual(codes["NET-DUP-NAME"]["level"], "INFO")
        self.assertEqual(summary["verdict"], "WARN")


if __name__ == "__main__":
    unittest.main()
