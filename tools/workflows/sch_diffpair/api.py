"""wf.sch.diffpair-polarity 的稳定编程接口。

GUI / 其它编排方通过本模块调用工作流，不复制其步骤逻辑、不自行拼参数语义。
"""

from __future__ import annotations

import importlib.util
import json
import os
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_RUN = os.path.join(_HERE, "run.py")


def _load():
    spec = importlib.util.spec_from_file_location("diffpair_run", _RUN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(netlist: str, dsn: str | None = None, out_root: str | None = None,
        resume: str | None = None) -> dict:
    """执行工作流；返回 {rc, run_dir, receipt, findings}。"""
    mod = _load()
    argv = []
    if resume:
        argv += ["--run", resume]
    else:
        argv += ["--netlist", netlist]
        if out_root:
            argv += ["--out-root", out_root]
        if dsn:
            argv += ["--dsn", dsn]
    rc = mod.main(argv)

    run_dir = resume
    if not run_dir and out_root:
        cands = [os.path.join(out_root, d) for d in os.listdir(out_root)
                 if os.path.isdir(os.path.join(out_root, d))]
        cands.sort(key=os.path.getmtime)
        run_dir = cands[-1] if cands else out_root
    receipt = {}
    findings = {}
    for name, target in (("receipt.json", receipt), ("findings.json", findings)):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                target.update(json.load(f))
    return {"rc": rc, "run_dir": run_dir, "receipt": receipt, "findings": findings,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
