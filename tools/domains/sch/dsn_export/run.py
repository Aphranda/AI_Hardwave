"""独立工具：从 OrCAD Capture .DSN 无 GUI 导出 Allegro 网表（STANDALONE）。

原理：tclsh + Capture 数据库 Tcl 包（DboTclWriteBasic）打开设计，
再调用网表引擎 orPstSwp64.dll 的 orExecutePst 写出 pstxnet/pstxprt/pstchip。

用法：
  python run.py --design <xxx.DSN> --out <目录> [--cdsroot D:\\Hardware\\Cadence\\SPB_24.1]

产物：<out>/pstxnet.dat、pstxprt.dat、pstchip.dat、netlist.log、export.json、export.log
退出码：0 成功 / 2 前置检查失败 / 3 导出失败 / 4 产物缺失。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TCL_SCRIPT = os.path.join(HERE, "export_netlist.tcl")
ARTIFACTS = ("pstxnet.dat", "pstxprt.dat", "pstchip.dat")
DEFAULT_CDSROOT = r"D:\Hardware\Cadence\SPB_24.1"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_env(cdsroot: str) -> dict:
    env = dict(os.environ)
    env["CDSROOT"] = cdsroot
    env["CDS_INST_DIR"] = cdsroot
    extra = [os.path.join(cdsroot, "tools", d)
             for d in ("bin", "lib", "pcb", "capture")]
    env["PATH"] = ";".join(extra + [env.get("PATH", "")])
    return env


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="从 .DSN 无 GUI 导出 Allegro 网表")
    ap.add_argument("--design", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cdsroot", default=DEFAULT_CDSROOT,
                    help="Cadence 安装根目录（默认固定 24.1，保证可复现）")
    ap.add_argument("--cfg", help="网表配置文件（默认写空文件）")
    ap.add_argument("--timeout", type=int, default=1800)
    args = ap.parse_args(argv)

    design = os.path.abspath(args.design)
    out_dir = os.path.abspath(args.out)
    cdsroot = os.path.abspath(args.cdsroot)
    tclsh = os.path.join(cdsroot, "tools", "bin", "tclsh.exe")

    started = time.strftime("%Y-%m-%dT%H:%M:%S")

    for label, path in (("design", design), ("tclsh", tclsh),
                        ("tcl script", TCL_SCRIPT)):
        if not os.path.exists(path):
            print(f"[PRECHECK] missing {label}: {path}", file=sys.stderr)
            return 2

    os.makedirs(out_dir, exist_ok=True)
    cfg = args.cfg or os.path.join(out_dir, "netlist.cfg")
    if not os.path.exists(cfg):
        with open(cfg, "w", encoding="utf-8") as f:
            f.write("")

    cmd = [tclsh, TCL_SCRIPT, design, out_dir, cfg]
    t0 = time.time()
    with open(os.path.join(out_dir, "export.log"), "w",
              encoding="utf-8", errors="replace") as log:
        log.write("CMD: " + " ".join(f'"{c}"' if " " in c else c for c in cmd) + "\n")
        log.flush()
        proc = subprocess.run(cmd, env=build_env(cdsroot), cwd=os.path.dirname(tclsh),
                              stdout=log, stderr=subprocess.STDOUT,
                              timeout=args.timeout)
    elapsed = round(time.time() - t0, 1)
    rc = proc.returncode

    artifacts = {}
    for name in ARTIFACTS:
        path = os.path.join(out_dir, name)
        if os.path.exists(path):
            artifacts[name] = {"size": os.path.getsize(path),
                               "sha256": sha256(path)}

    record = {
        "schema": "sch.netlist.export.v1",
        "started": started,
        "elapsed_s": elapsed,
        "design": {"path": design, "size": os.path.getsize(design),
                   "sha256": sha256(design)},
        "cdsroot": cdsroot,
        "cfg": cfg,
        "command": cmd,
        "returncode": rc,
        "artifacts": artifacts,
    }
    with open(os.path.join(out_dir, "export.json"), "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=1)

    missing = [n for n in ARTIFACTS if n not in artifacts]
    if missing:
        print(f"[FAIL] rc={rc} missing artifacts: {', '.join(missing)}", file=sys.stderr)
        return 4
    if rc != 0:
        print(f"[FAIL] export rc={rc}, see {out_dir}\\export.log", file=sys.stderr)
        return 3

    print(f"export ok: {len(artifacts)} files in {elapsed}s -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
