"""AI_Hardwave GUI 平台（页签式，带运行状态面板与分级日志）。"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABS = os.path.join(REPO, "tools", "gui", "tabs")


class _Tip:
    """轻量 tooltip：悬停显示说明，2 秒后自动消失。"""

    def __init__(self, widget, text: str) -> None:
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")

    def show(self, _evt=None) -> None:
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, background="#111827", foreground="#ffffff",
                 padx=6, pady=2, font=("Microsoft YaHei UI", 8)).pack()

    def hide(self, _evt=None) -> None:
        if self.tip:
            self.tip.destroy()
            self.tip = None


class Shell(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("AI_Hardwave 工具平台")
        self.geometry("1120x760")
        self.minsize(900, 640)
        self.configure(bg="#f3f4f6")
        self._style()

        self.info = {k: tk.StringVar(value="-") for k in
                     ("tab", "workflow", "state", "run_dir", "verdict", "elapsed", "metrics")}
        self.progress = tk.BooleanVar(value=False)
        self.pct = tk.StringVar(value="")
        preset = {k: os.environ.get(v, "")
                  for k, v in (("dsn", "AW_DSN"), ("netlist", "AW_NETLIST"),
                              ("brd", "AW_BRD"))}
        saved = self._load_settings()
        self.inputs = {k: tk.StringVar(value=preset.get(k) or saved.get(k, ""))
                       for k in ("dsn", "netlist", "brd")}
        self.ctx = {"repo": REPO, "log": self.log, "status": self._status,
                    "preset": preset,
                    "set_info": self.set_info, "progress": self.set_progress,
                    "run_cli": self.run_cli, "inputs": self.inputs}

        self._header()
        self.book = ttk.Notebook(self)
        self.book.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        self.book.bind("<<NotebookTabChanged>>", self._on_tab)
        self._status_panel()
        self._recent_panel()
        self._log_panel()
        self._footer()
        self._load_tabs()
        self.set_info(metrics=self._metrics_of(self.info["run_dir"].get()))
        self._refresh_recent()

    # ---------- 布局 ----------
    def _header(self) -> None:
        head = ttk.Frame(self, style="App.TFrame", padding=(14, 10))
        head.pack(fill="x")
        left = ttk.Frame(head, style="App.TFrame")
        left.pack(side="left")
        ttk.Label(left, text="AI_Hardwave 工具平台", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left, text="页签式工作台 · 每个页签调用一条已登记工作流",
                  style="Hint.TLabel").pack(anchor="w")
        right = ttk.Frame(head, style="App.TFrame")
        right.pack(side="right")
        ttk.Label(right, text="Cadence SPB 24.1", style="Badge.TLabel").pack(side="left", padx=4)
        ttk.Label(right, text="wf.sch.diffpair-polarity", style="Badge.TLabel").pack(side="left", padx=4)

    def _status_panel(self) -> None:
        box = ttk.Frame(self, style="Panel.TFrame", padding=(12, 8))
        box.pack(fill="x", padx=14, pady=(0, 6))
        ttk.Label(box, text="运行状态", style="Section.TLabel").grid(row=0, column=0, columnspan=6, sticky="w")
        cols = [("页签", "tab"), ("工作流", "workflow"), ("状态", "state"),
                ("verdict", "verdict"), ("运行目录", "run_dir"), ("耗时", "elapsed"),
                ("指标", "metrics")]
        for i, (label, key) in enumerate(cols):
            r, c = 1 + i // 3, (i % 3) * 2
            ttk.Label(box, text=label, style="Field.TLabel").grid(row=r, column=c, sticky="w", padx=(0, 4), pady=3)
            ttk.Label(box, textvariable=self.info[key], style="Value.TLabel",
                      width=34 if key == "run_dir" else 18, anchor="w").grid(
                row=r, column=c + 1, sticky="w", padx=(0, 16))
        self.pbar = ttk.Progressbar(box, mode="determinate", maximum=100, length=240,
                                    style="Thin.Horizontal.TProgressbar")
        self.pbar.grid(row=3, column=3, sticky="e")
        ttk.Label(box, textvariable=self.pct, style="Field.TLabel").grid(
            row=3, column=4, sticky="w", padx=(6, 0))
        ttk.Button(box, text="打开运行目录", style="Secondary.TButton",
                   command=self._open_run).grid(row=3, column=5, sticky="e")

    def _recent_panel(self) -> None:
        box = ttk.Frame(self, style="Panel.TFrame", padding=(12, 8))
        box.pack(fill="x", padx=14, pady=(0, 6))
        head = ttk.Frame(box, style="Panel.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="最近运行", style="Section.TLabel").pack(side="left")
        ttk.Button(head, text="刷新", style="Secondary.TButton",
                   command=self._refresh_recent).pack(side="right", padx=4)
        ttk.Button(head, text="打开目录", style="Secondary.TButton",
                   command=self._open_recent).pack(side="right", padx=4)
        rerun_btn = ttk.Button(head, text="复跑", style="Secondary.TButton",
                               command=self._rerun_recent)
        rerun_btn.pack(side="right", padx=4)
        _Tip(rerun_btn, "按该 run 的类型重跑一次（使用当前共享输入）")
        cols = ("time", "workflow", "verdict")
        self.recent = ttk.Treeview(box, columns=cols, show="headings", height=4)
        for c, t, w in (("time", "时间", 150), ("workflow", "工作流", 220), ("verdict", "verdict", 90)):
            self.recent.heading(c, text=t)
            self.recent.column(c, width=w, anchor="w")
        self.recent.pack(fill="x", pady=(4, 0))
        self._recent_map = {}

    @staticmethod
    def _metrics_of(run_dir: str) -> str:
        if not run_dir or not os.path.isdir(run_dir):
            return "-"
        fj = os.path.join(run_dir, "findings.json")
        if os.path.exists(fj):
            try:
                with open(fj, encoding="utf-8") as f:
                    c = json.load(f).get("counts", {})
                return f"对 {c.get('pairs', '-')} · 冲突 {c.get('pinmap_mismatch', '-')} · 反相 {c.get('path_inverted', '-')}"
            except Exception:
                pass
        nj = os.path.join(run_dir, "read", "netlist.json")
        if os.path.exists(nj):
            try:
                with open(nj, encoding="utf-8") as f:
                    d = json.load(f).get("data", {})
                return f"网 {len(d.get('nets', []))} · 件 {len(d.get('parts', []))}"
            except Exception:
                pass
        return "-"

    def _refresh_recent(self) -> None:
        if not hasattr(self, "recent"):
            return
        self.recent.delete(*self.recent.get_children())
        self._recent_map.clear()
        items = []
        for sub in ("netlist", "diffpair", "audit"):
            base = os.path.join(REPO, "out", "gui", sub)
            if not os.path.isdir(base):
                continue
            for name in os.listdir(base):
                d = os.path.join(base, name)
                if not os.path.isdir(d):
                    continue
                verdict = "-"
                rp = os.path.join(d, "receipt.json")
                if os.path.exists(rp):
                    try:
                        with open(rp, encoding="utf-8") as f:
                            verdict = json.load(f).get("verdict", "-")
                    except Exception:
                        pass
                items.append((os.path.getmtime(d), name, sub, verdict, d))
        items.sort(reverse=True)
        if not items:
            self.recent.insert("", "end", values=("（暂无运行记录）", "-", "-"))
        for _, name, sub, verdict, d in items[:8]:
            iid = self.recent.insert("", "end", values=(name, sub, verdict))
            self._recent_map[iid] = d

    def _selected_recent(self) -> str:
        sel = self.recent.selection()
        return self._recent_map.get(sel[0], "") if sel else ""

    def _open_recent(self) -> None:
        d = self._selected_recent()
        if d and os.path.isdir(d):
            os.startfile(d)
        else:
            self.log("未选择运行记录", "WARN")

    def _rerun_recent(self) -> None:
        d = self._selected_recent()
        if not d:
            self.log("未选择运行记录", "WARN")
            return
        sub = os.path.basename(os.path.dirname(d))
        tab = {"netlist": "netlist", "diffpair": "diffpair", "audit": "board_audit"}.get(sub)
        if not tab:
            self.log(f"无法识别的运行类型：{sub}", "WARN")
            return

        # 从该 run 的 receipt 恢复输入（存在才覆盖），实现“按原输入复跑”
        rp = os.path.join(d, "receipt.json")
        restored = {}
        if os.path.exists(rp):
            try:
                with open(rp, encoding="utf-8") as f:
                    rec = json.load(f)
                inputs = rec.get("inputs") or {}
                if isinstance(inputs, dict):
                    restored["dsn"] = inputs.get("design") or inputs.get("dsn") or ""
                    restored["netlist"] = inputs.get("netlist") or ""
                restored["brd"] = rec.get("brd") or ""
                restored["netlist"] = restored.get("netlist") or rec.get("netlist") or ""
            except Exception as exc:
                self.log(f"读取 {rp} 失败：{exc}", "WARN")
        for k, v in restored.items():
            if v and not os.path.exists(v):
                self.log(f"原输入已不存在，保留当前值：{v}", "WARN")
                continue
            if v and k in self.inputs:
                self.inputs[k].set(v)
                self.log(f"恢复输入 {k} = {v}")
        self._refresh_recent()

        for i in range(self.book.index("end")):
            if self.book.tab(i, "text") == {"netlist": "网表导出", "diffpair": "差分极性检查",
                                            "board_audit": "图↔板审计"}[tab]:
                self.book.select(i)
                self.update()
                frame = self.nametowidget(self.book.tabs()[i])
                for w in self._walk(frame):
                    if isinstance(w, ttk.Button) and str(w.cget("style")) == "Accent.TButton":
                        w.invoke()
                        return
        self.log("对应页签未找到运行按钮", "WARN")

    def _log_panel(self) -> None:
        wrap = ttk.Frame(self, style="Panel.TFrame", padding=(12, 8))
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        bar = ttk.Frame(wrap, style="Panel.TFrame")
        bar.pack(fill="x")
        ttk.Label(bar, text="运行日志", style="Section.TLabel").pack(side="left")
        ttk.Button(bar, text="清空", style="Secondary.TButton",
                   command=lambda: self.logbox.delete("1.0", "end")).pack(side="right")
        self.logbox = ScrolledText(wrap, height=12, font=("Consolas", 9), relief="flat",
                                   bg="#ffffff", fg="#111827", insertbackground="#111827")
        self.logbox.pack(fill="both", expand=True, pady=(4, 0))
        self.logbox.tag_config("TIME", foreground="#9ca3af")
        self.logbox.tag_config("INFO", foreground="#111827")
        self.logbox.tag_config("OK", foreground="#15803d")
        self.logbox.tag_config("WARN", foreground="#b45309")
        self.logbox.tag_config("ERROR", foreground="#b91c1c")

    def _footer(self) -> None:
        bar = ttk.Frame(self, style="App.TFrame", padding=(14, 6))
        bar.pack(fill="x")
        ttk.Label(bar, text="结果以工作流 receipt/findings 为准", style="Hint.TLabel").pack(side="left")
        ttk.Label(bar, text="AI_Hardwave · 内部", style="Hint.TLabel").pack(side="right")

    # ---------- 服务 ----------
    def _style(self) -> None:
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure(".", font=("Microsoft YaHei UI", 9), background="#f3f4f6", foreground="#111827")
        st.configure("App.TFrame", background="#f3f4f6")
        st.configure("Panel.TFrame", background="#ffffff")
        st.configure("Title.TLabel", background="#f3f4f6", foreground="#111827",
                     font=("Microsoft YaHei UI", 13, "bold"))
        st.configure("Section.TLabel", background="#ffffff", foreground="#111827",
                     font=("Microsoft YaHei UI", 10, "bold"))
        st.configure("Field.TLabel", background="#ffffff", foreground="#6b7280")
        st.configure("Value.TLabel", background="#ffffff", foreground="#111827",
                     font=("Microsoft YaHei UI", 9, "bold"))
        st.configure("Hint.TLabel", background="#f3f4f6", foreground="#0f766e")
        st.configure("Badge.TLabel", background="#e5e7eb", foreground="#374151", padding=(8, 3))
        st.configure("TEntry", fieldbackground="#ffffff", padding=6, borderwidth=1, relief="flat")
        st.configure("Accent.TButton", background="#0f766e", foreground="#ffffff",
                     borderwidth=0, padding=(12, 7))
        st.map("Accent.TButton", background=[("active", "#115e59")])
        st.configure("Secondary.TButton", background="#e5e7eb", foreground="#111827",
                     borderwidth=0, padding=(10, 6))
        st.map("Secondary.TButton", background=[("active", "#d1d5db")])
        st.configure("Thin.Horizontal.TProgressbar", thickness=10,
                     background="#0f766e", troughcolor="#e5e7eb",
                     bordercolor="#e5e7eb", lightcolor="#0f766e",
                     darkcolor="#0f766e")
        st.configure("TNotebook", background="#f3f4f6", borderwidth=0)
        st.configure("TNotebook.Tab", font=("Microsoft YaHei UI", 10, "bold"), padding=(14, 7))

    def log(self, msg: str, level: str = "INFO") -> None:
        stamp = time.strftime("%H:%M:%S")
        self.logbox.insert("end", f"[{stamp}] ", "TIME")
        self.logbox.insert("end", f"{level:<5}", level if level in ("OK", "WARN", "ERROR") else "INFO")
        self.logbox.insert("end", f" {msg}\n")
        self.logbox.see("end")
        self.update_idletasks()

    def _status(self, *a, **k) -> None:
        if a and not k:
            self.set_info(state=a[0])
        else:
            self.set_info(**k)

    def set_info(self, **kw) -> None:
        if "state" in kw:
            st = str(kw["state"])
            if "运行中" in st and not getattr(self, '_running', False):
                self._running, self._t0 = True, time.time()
                self._tick_elapsed()
            elif "运行中" not in st and getattr(self, '_running', False):
                self._running = False
                if getattr(self, '_t0', None):
                    self.info['elapsed'].set(f"{time.time() - self._t0:.1f}s")
        for k, v in kw.items():
            if k in self.info:
                self.info[k].set(str(v))
        self.update_idletasks()

    def run_cli(self, argv: list[str], total: int, label: str) -> int:
        """流式执行命令：按 [k/n] 行推进进度条，逐行写日志。"""
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                   PYTHONUNBUFFERED="1")
        t0 = time.time()
        self._running = True
        self._t0 = t0
        self.pbar.configure(value=0)
        self.set_info(state=f"{label}：运行中 0/{total}", tab=self.info["tab"].get())
        self.log(f"{label} 启动：{' '.join(argv)}")
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", env=env)
        assert proc.stdout is not None
        for line in proc.stdout:
            self.log(line.rstrip())
            m = re.search(r"\[(\d+)/(\d+)\]\s*(\S*)", line)
            if m:
                k, n, step = int(m.group(1)), int(m.group(2)), m.group(3)
                pct = int(k / max(n, 1) * 100)
                self.pbar.configure(value=pct)
                self.pct.set(str(pct) + "% " + step)
                self.set_info(state=f"{label}：运行中 {k}/{n} {step}")
                self.info["elapsed"].set(f"{time.time() - t0:.1f}s")
        rc = proc.wait()
        self.pbar.configure(value=100 if rc == 0 else 0)
        self.pct.set("100% 完成" if rc == 0 else "0% 失败")
        self._running = False
        self.set_info(state=f"{label}：{'完成' if rc == 0 else f'失败(rc={rc})'}",
                      elapsed=f"{time.time() - t0:.1f}s")
        self._refresh_recent()
        return rc

    def _tick_elapsed(self) -> None:
        t0 = getattr(self, '_t0', None)
        if not t0 or not getattr(self, '_running', False):
            return
        self.info['elapsed'].set(f"{time.time() - t0:.1f}s")
        self.after(200, self._tick_elapsed)

    def set_progress(self, active: bool) -> None:
        self.progress.set(active)
        self.update_idletasks()

    def _settings_path(self) -> str:
        return os.path.join(REPO, "out", "gui", "settings.json")

    def _load_settings(self) -> dict:
        p = self._settings_path()
        if not os.path.exists(p):
            return {}
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_settings(self) -> None:
        p = self._settings_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({k: v.get() for k, v in self.inputs.items()}, f,
                      ensure_ascii=False, indent=1)

    def _open_run(self) -> None:
        p = self.info['run_dir'].get()
        if p and os.path.isdir(p):
            os.startfile(p)
        else:
            self.log(f'运行目录不存在：{p}', 'WARN')

    def _selfcheck(self, light: bool = False, write: bool = True) -> int:
        """无人值守：对每个页签触发主按钮，等待状态离开“运行中”，收集结果。"""
        import time as _t
        from tkinter import messagebox as _mb
        _mb.showwarning = lambda *a, **k: self.log(f"[selfcheck] 校验拦截", 'WARN')
        _mb.showerror = _mb.showwarning
        out = {"tabs": [], "ok": True}
        n = self.book.index("end")
        for i in range(n):
            title = self.book.tab(i, "text")
            frame = self.nametowidget(self.book.tabs()[i])
            btns = [w for w in self._walk(frame)
                    if isinstance(w, ttk.Button) and str(w.cget("style")) == "Accent.TButton"]
            item = {"tab": title, "buttons": [b.cget("text") for b in btns]}
            if not btns:
                item["result"] = "no-primary-button"
                out["ok"] = False
                out["tabs"].append(item)
                continue
            if not light:
                btns[0].invoke()
            deadline = _t.time() + (0 if light else 120)
            while (not light) and _t.time() < deadline:
                self.update()
                st = self.info["state"].get()
                if "运行中" not in st:
                    break
                _t.sleep(0.2)
            item.update({"timeout": "运行中" in self.info['state'].get(),
                         "state": self.info["state"].get(),
                         "run_dir": self.info["run_dir"].get(),
                         "verdict": self.info["verdict"].get()})
            if "失败" in item["state"]:
                out["ok"] = False
            out["tabs"].append(item)
        if write:
            run_id = os.environ.get("AW_RUN_ID") or time.strftime("%Y%m%d-%H%M%S")
            path = os.environ.get("AW_SELFCHECK_OUT") or os.path.join(
                REPO, "out", "gui_verify", run_id, "selfcheck.json")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=1)
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out["ok"] else 1

    @staticmethod
    def _walk(w):
        yield w
        for c in w.winfo_children():
            yield from Shell._walk(c)

    def _on_tab(self, _evt=None) -> None:
        try:
            idx = self.book.index(self.book.select())
            title = self.book.tab(idx, "text")
            self.set_info(tab=title)
        except Exception:
            pass

    def _load_tabs(self) -> None:
        if not os.path.isdir(TABS):
            return
        metas = []
        for name in os.listdir(TABS):
            mp = os.path.join(TABS, name, "tab.json")
            if os.path.isfile(mp):
                with open(mp, encoding="utf-8") as f:
                    metas.append((json.load(f).get("order", 99), name))
        for _, name in sorted(metas):
            tdir = os.path.join(TABS, name)
            meta = os.path.join(tdir, "tab.json")
            if not os.path.isfile(meta):
                continue
            with open(meta, encoding="utf-8") as f:
                info = json.load(f)
            sys.path.insert(0, tdir)
            try:
                import importlib.util as _iu
                _spec = _iu.spec_from_file_location(
                    f"tab_{name}", os.path.join(tdir, info["module"] + ".py"))
                mod = _iu.module_from_spec(_spec)
                _spec.loader.exec_module(mod)
                frame = ttk.Frame(self.book, style="Panel.TFrame", padding=14)
                mod.create(frame, self.ctx)
                self.book.add(frame, text=info["title"])
                self.info["workflow"].set(info.get("workflow", "-"))
            except Exception as exc:
                self.log(f"页签 {name} 加载失败：{exc}", "ERROR")
            finally:
                if tdir in sys.path:
                    sys.path.remove(tdir)


def main() -> int:
    shell = Shell()
    shell.protocol("WM_DELETE_WINDOW", lambda: (shell.save_settings(), shell.destroy()))
    if "--self-check" in sys.argv:
        rc = shell._selfcheck(light="--light" in sys.argv,
                              write="--no-write" not in sys.argv)
        shell.destroy()
        return rc
    shell.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
