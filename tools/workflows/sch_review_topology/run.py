"""工作流 wf.sch.review-topology：核心器件外围拓扑识别（3 步）。

s1 前置 → s2 拓扑抽取（调用 domain 实现）→ s3 汇总/凭证
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DOMAIN = os.path.join(REPO, "tools", "domains", "sch", "review_topology", "run.py")
WF_ID, WF_VERSION = "wf.sch.review-topology", 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="核心拓扑识别工作流")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "review-topology"))
    args = ap.parse_args(argv)

    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run, exist_ok=True)
    steps, counts = [], {}
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

    if not os.path.exists(args.netlist):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": "netlist missing"})
        verdict = "FAIL"
    else:
        steps.append({"id": "s1_precheck", "status": "DONE"})
        proc = subprocess.run([sys.executable, DOMAIN, "--netlist", args.netlist,
                               "--out", os.path.join(run, "topology")],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=env)
        ok = proc.returncode == 0
        steps.append({"id": "s2_topology", "status": "DONE" if ok else "FAIL"})
        tj = os.path.join(run, "topology", "topology.json")
        if os.path.exists(tj):
            d = json.load(open(tj, encoding="utf-8"))
            counts = {"core_devices": d.get("core_devices"),
                      "pins_with_roles": d.get("pins_with_roles"),
                      "roles": d.get("role_counts", {})}
        verdict = "PASS" if ok else "FAIL"

    steps.append({"id": "s3_receipt", "status": "DONE"})
    receipt = {"schema": "wf.sch.review-topology.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "inputs": {"netlist": args.netlist},
               "steps": steps, "counts": counts, "verdict": verdict,
               "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(os.path.join(run, "receipt.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    print(f"verdict={verdict} run={run}")
    return 0 if verdict == "PASS" else 4


if __name__ == "__main__":
    raise SystemExit(main())
