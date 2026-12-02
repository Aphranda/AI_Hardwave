"""wf.sch.board-audit：brd -> IPC -> 图↔板一致性审计。"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WF_ID, WF_VERSION = "wf.sch.board-audit", "1"
DEFAULT_CDSROOT = os.environ.get("CDSROOT") or r"D:\Hardware\Cadence\SPB_24.1"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="brd IPC + 图↔板审计")
    ap.add_argument("--brd", required=True)
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--cdsroot", default=DEFAULT_CDSROOT)
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "board-audit"))
    args = ap.parse_args(argv)
    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    steps = []

    ipc = os.path.join(run, "board.ipc")
    p1 = subprocess.run([sys.executable, os.path.join(REPO, r"tools\domains\sch\brd_ipc\run.py"),
                         "--brd", args.brd, "--out", ipc, "--cdsroot", args.cdsroot],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    steps.append({"id": "s1_ipc", "status": "DONE" if os.path.exists(ipc) else "FAIL"})

    p2 = subprocess.run([sys.executable, os.path.join(REPO, r"tools\domains\sch\sch_audit\run.py"),
                         "--netlist", args.netlist, "--ipc", ipc,
                         "--out", os.path.join(run, "audit")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    steps.append({"id": "s2_audit", "status": "DONE" if p2.returncode == 0 else "FAIL"})

    verdict = "PASS" if all(s["status"] == "DONE" for s in steps) else "FAIL"
    receipt = {"schema": "wf.sch.board-audit.receipt.v1", "workflow": WF_ID,
               "version": WF_VERSION, "run": run, "brd": args.brd,
               "netlist": args.netlist, "steps": steps, "verdict": verdict,
               "audit_tail": (p2.stdout or "").strip()[-500:],
               "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(os.path.join(run, "receipt.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    print(f"verdict={verdict} run={run}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
