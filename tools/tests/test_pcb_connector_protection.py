"""wf.pcb.connector-protection 的判据用例（合成数据）。"""

from __future__ import annotations

import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "workflows", "pcb_connector_protection")
_spec = importlib.util.spec_from_file_location("cp_run", os.path.join(WF, "run.py"))
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)


def make_data():
    def n(ref, pin):
        return {"refdes": ref, "pin": pin}
    return {
        "parts": [
            {"refdes": "J1", "primitive": "J-4P"},
            {"refdes": "D1", "primitive": "TVS_D-SMA"},
            {"refdes": "F1", "primitive": "PPTC_F-1206"},
            {"refdes": "D2", "primitive": "TVS_D-SMA"},
            {"refdes": "U1", "primitive": "MCU"},
        ],
        "nets": [
            {"name": "GND", "nodes": [n("D1", "2"), n("D2", "2")]},
            {"name": "SIG", "nodes": [n("J1", "1"), n("D1", "1")]},
            {"name": "VCC_IN", "nodes": [n("J1", "2"), n("F1", "1")]},
            {"name": "VCC", "nodes": [n("F1", "2"), n("D2", "1"), n("U1", "1")]},
            {"name": "OPEN", "nodes": [n("J1", "3"), n("U1", "2")]},
        ],
    }


class ConnectorProtectionTest(unittest.TestCase):
    def test_direct_and_indirect(self):
        res = cp.analyze(make_data())
        j1 = res["connectors"][0]
        by = {s["net"]: s for s in j1["pins"]}
        self.assertTrue(by["SIG"]["protected"])
        self.assertEqual(by["SIG"]["protections"][0]["refdes"], "D1")
        self.assertTrue(by["VCC_IN"]["protected"])          # 经 F1 到 VCC 上的 D2
        self.assertEqual(by["VCC_IN"]["via"], ["F1"])
        self.assertFalse(by["OPEN"]["protected"])

    def test_stats(self):
        res = cp.analyze(make_data())
        self.assertEqual(res["stats"]["signals"], 3)
        self.assertEqual(res["stats"]["unprotected"], 1)

    def test_passive_not_protection(self):
        data = make_data()
        data["parts"].append({"refdes": "C1", "primitive": "CAP_0603"})
        data["nets"].append({"name": "SIG", "nodes": []})  # 不改结构，仅确认 PASSIVE 不误判
        res = cp.analyze(data)
        j1 = res["connectors"][0]
        self.assertTrue(all(p["kind"] != "clamp" for s in j1["pins"] for p in s["protections"]))


if __name__ == "__main__":
    unittest.main()
