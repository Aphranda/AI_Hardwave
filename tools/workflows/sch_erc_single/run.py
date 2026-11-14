"""工作流 wf.sch.erc-single-node：单点网分类（POWER / TESTPOINT / NC / SIGNAL）。

s1 前置 → s2 分类 → s3 凭证。产物：findings.json / report.md / receipt.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "common"))
import pst_netlist  # noqa: E402

WF_ID, WF_VERSION = "wf.sch.erc-single-node", 1
RAIL = re.compile(r"(VDD|VCC|3V3|5V0|1V8|1V2|2V5|VREF|AVDD|DVDD|PVDD|VIN)", re.I)
NC = re.compile(r"(^NC$|^N/C|NO_CONNECT|UNCONNECTED|DNU|DNI)", re.I)
TP = re.compile(r"(^TP\d|TEST_?POINT|^TP$)", re.I)


def classify(net: dict) -> tuple[str, str]:
    name = net.get("name") or ""
    node = net["nodes"][0]
    pin_name = (node.get("pin_name") or "").upper()
    if NC.search(name):
        return "NC", "网络名标记为不连接"
    if TP.search(name):
        return "TESTPOINT", "测试点网络，单点属预期"
    if RAIL.search(name):
        return "POWER", f"电源类网络仅 1 个节点（{node['refdes']}.{node['pin']}），疑似未供电/未连接"
    if pin_name in ("NC", "DNC", "N/C"):
        return "NC", "引脚名标记 NC"
    return "SIGNAL", f"信号网络仅 1 个节点（{node['refdes']}.{node['pin']}），疑似悬空"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "erc-single"))
    ap.add_argument("--project", default="")
    args = ap.parse_args(argv)

    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000)))
    os.makedirs(run, exist_ok=True)
    steps = []
    counts = {"POWER": 0, "TESTPOINT": 0, "NC": 0, "SIGNAL": 0}

    if not os.path.exists(args.netlist):
        steps.append({"id": "s1_precheck", "status": "FAIL"})
        rows, verdict = [], "FAIL"
    else:
        steps.append({"id": "s1_precheck", "status": "DONE"})
        d = pst_netlist.load(args.netlist)
        rows = []
        for net in d["nets"]:
            if len(net["nodes"]) != 1:
                continue
            kind, why = classify(net)
            counts[kind] += 1
            node = net["nodes"][0]
            rows.append({"net": net.get("name", ""), "kind": kind, "reason": why,
                         "refdes": node["refdes"], "pin": node["pin"],
                         "pin_name": node.get("pin_name", ""),
                         "sch_loc": node.get("sch_loc", "")})
        steps.append({"id": "s2_classify", "status": "DONE"})
        verdict = "FAIL" if counts["POWER"] else ("WARN" if (counts["SIGNAL"] or counts["TESTPOINT"]) else "PASS")

    steps.append({"id": "s3_receipt", "status": "DONE"})
    receipt = {"schema": "wf.sch.erc-single-node.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION}, "run": run,
               "inputs": {"netlist": args.netlist, "project": args.project},
               "steps": steps, "counts": counts, "total": len(rows),
               "verdict": verdict, "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "unverified_scope": ["未解析 pstchip 的 pin use，分类基于网名/引脚名启发式",
                                    "测试点与 NC 判据为命名约定，需项目规范确认"]}
    json.dump({"schema": "sch.erc.single-node.v1", "rows": rows},
              open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    lines = ["# 单点网分类", "",
             f"- 网表：`{args.netlist}`",
             f"- 单点网：{len(rows)}（POWER {counts['POWER']} / TESTPOINT {counts['TESTPOINT']} / "
             f"NC {counts['NC']} / SIGNAL {counts['SIGNAL']}）",
             f"- verdict：{verdict}", "",
             "| 分类 | 网络 | 元件.引脚 | 说明 |", "|---|---|---|---|"]
    for r in rows[:200]:
        lines.append(f"| {r['kind']} | {r['net'][:60]} | {r['refdes']}.{r['pin']} | {r['reason'][:50]} |")
    open(os.path.join(run, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"verdict={verdict} single={len(rows)} counts={counts} run={run}")
    return 0 if verdict != "FAIL" else 4


if __name__ == "__main__":
    raise SystemExit(main())
