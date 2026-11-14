"""页签：版本审图（双层判定；流式调用 wf.sch.review-diff）。"""

from __future__ import annotations

import glob
import json
import os
import subprocess
import tkinter as tk
from tkinter import filedialog, ttk

workflow = "wf.sch.review-diff"


def create(parent: ttk.Frame, ctx: dict) -> None:
    repo, info, run_cli = ctx["repo"], ctx["set_info"], ctx["run_cli"]
    p = ctx.get("preset") or {}
    shared = ctx.get("inputs") or {}
    keys = ["old_topology", "new_topology", "old_metrics", "new_metrics", "baseline"]
    vars_ = {k: shared.get(k) or tk.StringVar() for k in keys}
    for k, v in vars_.items():
        if not shared.get(k) and p.get(k):
            v.set(p[k])

    ttk.Label(parent, text="版本审图（双层判定）", style="Section.TLabel").grid(
        row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(parent, text="输入两版拓扑基础件；可选同族基线与指标，输出结构层 + 统计层结论",
              style="Hint.TLabel").grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 8))

    rows = [("旧版 topology.json", "old_topology", "json"),
            ("新版 topology.json", "new_topology", "json"),
            ("旧版 metrics.json（可选）", "old_metrics", "json"),
            ("新版 metrics.json（可选）", "new_metrics", "json"),
            ("同族基线（可选）", "baseline", "json")]
    for i, (label, key, kind) in enumerate(rows, start=2):
        ttk.Label(parent, text=label).grid(row=i, column=0, sticky="w", pady=3)
        ttk.Entry(parent, textvariable=vars_[key], width=56).grid(row=i, column=1, sticky="ew", padx=6)
        ttk.Button(parent, text="选择", command=lambda v=vars_[key], k=kind: _pick(v, k)).grid(row=i, column=2)
    parent.columnconfigure(1, weight=1)

    result = tk.StringVar(value="未运行")
    ttk.Label(parent, textvariable=result, style="Hint.TLabel").grid(
        row=8, column=0, columnspan=3, sticky="w", pady=(8, 0))

    def run() -> None:
        args = _argv(repo, vars_)
        if args is None:
            result.set("缺少输入：至少需要两版 topology.json")
            return
        rc = run_cli(args, 4, "版本审图")
        run_dir = _latest(os.path.join(repo, "out", "gui", "versiondiff"))
        report = _write_report(repo, run_dir)
        counts = _counts(run_dir)
        result.set(f"rc={rc} · 核心改动={counts.get('core_change', 0)} · "
                   f"设计修订={counts.get('design_revision', 0)} · "
                   f"统计显著={counts.get('upper_shift', '-')} · {report or run_dir}")
        info(run_dir=run_dir or "-", verdict=str(counts.get("core_change", 0)))

    ttk.Button(parent, text="▶ 运行", style="Accent.TButton", command=run).grid(
        row=7, column=0, columnspan=2, sticky="w", pady=(12, 0))


def _pick(var: tk.StringVar, kind: str) -> None:
    path = filedialog.askopenfilename(filetypes=[("JSON", "*.json"), ("All", "*.*")])
    if path:
        var.set(path)


def _latest(base: str) -> str:
    if not os.path.isdir(base):
        return ""
    dirs = [d for d in glob.glob(os.path.join(base, "*")) if os.path.isdir(d)]
    dirs.sort(key=os.path.getmtime)
    return dirs[-1] if dirs else ""


def _counts(run_dir: str) -> dict:
    p = os.path.join(run_dir, "receipt.json")
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f).get("counts", {})
    except Exception:
        return {}


def _write_report(repo: str, run_dir: str) -> str:
    if not run_dir:
        return ""
    script = os.path.join(repo, "tools", "workflows", "sch_review_diff", "report.py")
    try:
        subprocess.run([os.sys.executable, script, "--run", run_dir],
                       capture_output=True, timeout=120)
    except Exception:
        return ""
    p = os.path.join(repo, "out", "reports", os.path.basename(run_dir), "report.html")
    return p if os.path.exists(p) else ""


def _argv(repo: str, v: dict) -> list[str] | None:
    old, new = v["old_topology"].get(), v["new_topology"].get()
    if not (os.path.exists(old or "") and os.path.exists(new or "")):
        return None
    args = [os.sys.executable, os.path.join(repo, "tools", "workflows", "sch_review_diff", "run.py"),
            "--old-topology", old, "--new-topology", new,
            "--out-root", os.path.join(repo, "out", "gui", "versiondiff")]
    if v["old_metrics"].get() and v["new_metrics"].get() and v["baseline"].get():
        args += ["--metrics-old", v["old_metrics"].get(), "--metrics-new", v["new_metrics"].get(),
                 "--stats-baseline", v["baseline"].get()]
    return args
