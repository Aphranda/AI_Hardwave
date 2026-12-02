"""针对 2026-12-02 MTS-500 评审暴露的工具缺陷的回归用例。

覆盖：
- pst_netlist 引脚名解析（PST 实际格式 `'PE2':;`）
- wf.sch.erc-power 的电源网命名覆盖与 PORT_DRIVEN 分类
- sch_audit 的 N/C 归一化披露
- wf.sch.board-audit 仓库根不再硬编码
"""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(REPO, "tools", "common")
if COMMON not in sys.path:
    sys.path.insert(0, COMMON)

import pst_netlist  # noqa: E402


def load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


XNET_REAL = """FILE_TYPE = EXPANDEDNETLIST;
NET_NAME
 'SC0'
 '@MTS-500.MTS-500(SCH_1):SC0':
 C_SIGNAL='@\\mts-500\\.\\mts-500\\(sch_1):sc0';
NODE_NAME\tU7 1
 '@MTS-500.MTS-500(SCH_1):INS260@U.STM32F103VET6.NORMAL(CHIPS)':
 'PE2':;
NODE_NAME\tR120 1
 '@MTS-500.MTS-500(SCH_1):INS50165@R.R.NORMAL(CHIPS)':
 '1':;
END.
"""


class TestPinNameParse(unittest.TestCase):
    def test_pin_name_with_trailing_semicolon(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "pstxnet.dat"), "w", encoding="utf-8") as f:
                f.write(XNET_REAL)
            with open(os.path.join(td, "pstxprt.dat"), "w", encoding="utf-8") as f:
                f.write("FILE_TYPE = EXPANDEDPARTLIST;\nEND.\n")
            with open(os.path.join(td, "pstchip.dat"), "w", encoding="utf-8") as f:
                f.write("FILE_TYPE=LIBRARY_PARTS;\n")
            d = pst_netlist.load(os.path.join(td, "pstxnet.dat"))
            nodes = {f"{n['refdes']}.{n['pin']}": n for n in d["nets"][0]["nodes"]}
            self.assertEqual(nodes["U7.1"]["pin_name"], "PE2")
            self.assertEqual(nodes["R120.1"]["pin_name"], "1")
            self.assertTrue(all(n["pin_name"] for n in nodes.values()))


class TestErcPowerRails(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module(
            os.path.join(REPO, "tools", "workflows", "sch_erc_power", "run.py"),
            "erc_power_run")

    def test_rail_names_covered(self):
        for name in ("+3.3VD", "+4.5V-FIT1", "+4.5VA5", "+15V", "+15V-FIT",
                     "USB_5V0", "VCC_IN_15V", "DCIN"):
            self.assertIsNotNone(self.mod.RAIL_NAME.search(name), name)

    def test_ground_not_rail(self):
        self.assertIsNone(self.mod.RAIL_NAME.search("DGND"))

    def test_connector_pattern(self):
        self.assertTrue(self.mod.CONNECTOR.match("J5"))
        self.assertFalse(self.mod.CONNECTOR.match("U7"))


class TestAuditNcDisclosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module(
            os.path.join(REPO, "tools", "domains", "sch", "sch_audit", "run.py"),
            "sch_audit_run")

    def test_nc_normalized_reported(self):
        sch_pins = {("U1", "1"): "NC", ("U1", "2"): "VCC"}
        sch_nets = {"NC": {("U1", "1")}, "VCC": {("U1", "2")}}
        brd_pins = {("U1", "1"): "N/C", ("U1", "2"): "+3.3VD"}
        brd_nets = {"N/C": {("U1", "1")}, "+3.3VD": {("U1", "2")}}
        f = self.mod.audit(sch_pins, sch_nets, brd_pins, brd_nets)
        nc = f["nc_normalized"]
        self.assertEqual(nc["sch_nc"], 1)
        self.assertEqual(nc["brd_nc"], 1)
        self.assertEqual(nc["matched"], 1)
        self.assertEqual(nc["only_sch"], 0)
        self.assertEqual(nc["only_brd"], 0)


class TestBoardAuditRepoRoot(unittest.TestCase):
    def test_repo_derived_from_file(self):
        mod = load_module(
            os.path.join(REPO, "tools", "workflows", "sch_board_audit", "run.py"),
            "board_audit_run")
        self.assertTrue(os.path.isdir(os.path.join(mod.REPO, "tools")),
                        mod.REPO)
        self.assertTrue(os.path.exists(
            os.path.join(mod.REPO, "tools", "domains", "sch", "brd_ipc", "run.py")))
        self.assertTrue(os.path.exists(
            os.path.join(mod.REPO, "tools", "domains", "sch", "sch_audit", "run.py")))


if __name__ == "__main__":
    unittest.main()
