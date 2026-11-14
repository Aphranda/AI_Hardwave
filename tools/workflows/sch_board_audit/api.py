"""wf.sch.board-audit 的编程接口。"""

from __future__ import annotations

import importlib.util
import json
import os
import time

_HERE = os.path.dirname(os.path.abspath(__file__))


def run(brd: str, netlist: str, out_root: str | None = None) -> dict:
    spec = importlib.util.spec_from_file_location("board_audit_run", os.path.join(_HERE, "run.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    argv = ["--brd", brd, "--netlist", netlist]
    if out_root:
        argv += ["--out-root", out_root]
    rc = mod.main(argv)
    base = out_root or os.path.join(r"D:\Work\AI_Hardwave", "out", "sch", "board-audit")
    cands = [os.path.join(base, x) for x in os.listdir(base)] if os.path.isdir(base) else []
    cands.sort(key=os.path.getmtime)
    run_dir = cands[-1] if cands else base
    receipt = {}
    p = os.path.join(run_dir, "receipt.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            receipt.update(json.load(f))
    return {"rc": rc, "run_dir": run_dir, "receipt": receipt,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
