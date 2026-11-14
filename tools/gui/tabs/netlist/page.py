"""页签：网表导出（流式调用 wf.sch.netlist-export）。"""

from __future__ import annotations

import glob
import json
import os
import tkinter as tk
from tkinter import filedialog, ttk

workflow = "wf.sch.netlist-export"


def create(parent: ttk.Frame, ctx: dict) -> None:
    repo, info, run_cli = ctx["repo"], ctx["set_info"], ctx["run_cli"]
    p = ctx.get("preset") or {}
    shared = ctx.get("inputs") or {}
    vars_ = {k: shared.get(k) or tk.StringVar() for k in ['dsn']}
    for k, v in vars_.items():
        if not shared.get(k) and p.get(k):
            v.set(p[k])
    ttk.Label(parent, text="网表导出", style="Section.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(parent, text=".DSN → pstxnet/pstxprt/pstchip + read/netlist.json", style="Hint.TLabel").grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 8))
    for i, (label, key, kind) in enumerate([('DSN 原理图', 'dsn', 'dsn')], start=2):
        ttk.Label(parent, text=label).grid(row=i, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=vars_[key], width=52).grid(row=i, column=1, sticky="ew", padx=6)
        ttk.Button(parent, text="选择", command=lambda v=vars_[key], k=kind: _pick(v, k)).grid(row=i, column=2)
    parent.columnconfigure(1, weight=1)
    result = tk.StringVar(value="未运行")
    ttk.Label(parent, textvariable=result, style="Hint.TLabel").grid(
        row=7, column=0, columnspan=3, sticky="w", pady=(8, 0))

    def run() -> None:
        args = _argv(repo, vars_, 'netlist')
        if args is None:
            result.set("缺少输入")
            return
        rc = run_cli(args, 3, "网表导出")
        run_dir = _latest(os.path.join(repo, "out", "gui", 'netlist'))
        verdict = _verdict(run_dir)
        result.set(f"rc={rc} · verdict={verdict} · {run_dir}")
        info(run_dir=run_dir or "-", verdict=verdict)

    ttk.Button(parent, text="▶ 运行", style="Accent.TButton", command=run).grid(
        row=6, column=0, columnspan=2, sticky="w", pady=(12, 0))


def _pick(var: tk.StringVar, kind: str) -> None:
    types = {"dsn": [("OrCAD", "*.DSN")], "netlist": [("netlist", "pstxnet.dat")],
              "brd": [("Allegro", "*.brd")]}
    path = filedialog.askopenfilename(filetypes=types.get(kind) or [("All", "*.*")])
    if path:
        var.set(path)


def _latest(base: str) -> str:
    if not os.path.isdir(base):
        return ""
    dirs = [d for d in glob.glob(os.path.join(base, "*")) if os.path.isdir(d)]
    dirs.sort(key=os.path.getmtime)
    return dirs[-1] if dirs else ""


def _verdict(run_dir: str) -> str:
    for name in ("receipt.json", "findings.json"):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                return d.get("verdict") or (d.get("counts") or {}).get("verdict") or "-"
            except Exception:
                return "-"
    return "-"


def _argv(repo: str, v: dict, sub: str) -> list[str] | None:
    dsn = v["dsn"].get()
    if not os.path.exists(dsn or ""):
        return None
    return [os.sys.executable, os.path.join(repo, "tools", "workflows", "sch_netlist", "run.py"),
            "--design", dsn, "--run-root", os.path.join(repo, "out", "gui", sub)]

