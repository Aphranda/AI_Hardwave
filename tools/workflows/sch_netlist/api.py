"""wf.sch.netlist-export 的编程接口。"""

from __future__ import annotations

import importlib.util
import json
import os
import time

_HERE = os.path.dirname(os.path.abspath(__file__))


def run(design: str, run_root: str | None = None, resume: str | None = None) -> dict:
    spec = importlib.util.spec_from_file_location("netlist_run", os.path.join(_HERE, "run.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    argv = ["--run", resume] if resume else ["--design", design]
    if run_root and not resume:
        argv += ["--run-root", run_root]
    rc = mod.main(argv)
    base = run_root or os.path.join(r"D:\Work\AI_Hardwave", "out", "sch", "netlist-wf")
    cands = [os.path.join(base, x) for x in os.listdir(base)] if os.path.isdir(base) else []
    cands.sort(key=os.path.getmtime)
    run_dir = resume or (cands[-1] if cands else base)
    receipt = {}
    p = os.path.join(run_dir, "receipt.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            receipt.update(json.load(f))
    netlist = os.path.join(run_dir, "netlist", "pstxnet.dat")
    return {"rc": rc, "run_dir": run_dir, "receipt": receipt,
            "netlist": netlist if os.path.exists(netlist) else "",
            "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
