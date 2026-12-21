"""Choose an event, then run the registered workflow in the platform runner."""

import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk


def create(parent, ctx):
    root = Path(ctx["repo"])
    default = next(
        (root / "out/sch/illustrated-input").glob("*/*-DSN.review.json"), None
    )
    source = tk.StringVar(
        value=os.environ.get("AW_REVIEW_EVENT", str(default) if default else "")
    )
    status = tk.StringVar(
        value="选择已复核的事件清单。图纸、Logo 和可选端点表由清单引用。"
    )
    parent.columnconfigure(0, weight=1)
    ttk.Label(parent, text="原理图图示评审  /  A4 横向", style="Section.TLabel").grid(
        row=0, column=0, sticky="w"
    )
    ttk.Label(
        parent, text="新增优先，组内按 P1 至 P4 排列。自动略去 Excel 中复核确认的条目。"
    ).grid(row=1, column=0, sticky="w", pady=9)
    ttk.Entry(parent, textvariable=source, width=66).grid(row=2, column=0, sticky="ew")

    def pick():
        p = filedialog.askopenfilename(
            filetypes=[("复核完成事件", "*.review.json"), ("JSON", "*.json")]
        )
        if p:
            source.set(p)

    ttk.Button(parent, text="选择清单", command=pick).grid(row=2, column=1, padx=6)

    def run(designs=()):
        event = Path(designs[0] if designs else source.get())
        if not event.is_file():
            status.set("请选择有效的事件文件")
            return
        out = root / "out/sch/illustrated"
        before = set(out.glob("*/receipt.json"))
        rc = ctx["run_cli"](
            [
                os.environ.get("AW_PYTHON") or sys.executable,
                str(root / "tools/workflows/sch_illustrated/run.py"),
                *(
                    ["--design", *designs]
                    if designs
                    else ["--event", str(event.resolve())]
                ),
            ],
            4,
            "图示评审",
        )
        import json

        for f in sorted(set(out.glob("*/receipt.json")) - before, reverse=True):
            info = json.loads(f.read_text(encoding="utf8"))
            if info["source"] == str(event.resolve()):
                boards = info.get("designs", [])
                checks = {
                    c["verdict"] for board in boards for c in board["checks"].values()
                }
                verdict = info["verdict"]
                if verdict == "PASS" and checks - {"PASS"}:
                    verdict = "出图完成，检查有告警" if not designs else "预检有告警"
                if "error" in info:
                    status.set(info["error"])
                elif designs:
                    status.set(
                        f"已导出 {len(boards)} 份设计的网表、XML 和定位图。请查看运行目录。"
                    )
                else:
                    status.set(
                        f"{info['findings']} 项，{info['pages']} 页  ·  {f.parent.name}"
                    )
                ctx["set_info"](run_dir=str(f.parent), verdict=verdict)
                return
        status.set(f"未收到回执，请检查运行日志和 Python 环境（{rc}）")

    ttk.Button(parent, text="生成图示报告", style="Accent.TButton", command=run).grid(
        row=3, column=0, sticky="w", pady=12
    )
    ttk.Label(parent, textvariable=status, wraplength=580).grid(
        row=4, column=0, sticky="w"
    )

    def inspect():
        paths = filedialog.askopenfilenames(
            title="选择主板或子板原理图", filetypes=[("Capture 设计", "*.dsn")]
        )
        if paths:
            run(paths)

    ttk.Button(parent, text="选择 DSN 预检（可多选）", command=inspect).grid(
        row=3, column=1, padx=6
    )
