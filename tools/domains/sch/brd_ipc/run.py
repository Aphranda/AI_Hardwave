"""从 Allegro .brd 无 GUI 导出 IPC-D-356（DEVICE_READ）。"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

DEFAULT_CDS = r"D:\Hardware\Cadence\SPB_24.1"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="brd -> IPC-D-356")
    ap.add_argument("--brd", required=True, help=".brd 路径（含扩展名）")
    ap.add_argument("--out", required=True, help="输出 ipc 路径（含扩展名）")
    ap.add_argument("--cdsroot", default=DEFAULT_CDS)
    args = ap.parse_args(argv)

    exe = os.path.join(args.cdsroot, "tools", "bin", "ipc356_out.exe")
    if not os.path.exists(exe):
        print(f"FAIL missing {exe}", file=sys.stderr)
        return 2
    board = args.brd[:-4] if args.brd.lower().endswith(".brd") else args.brd
    out = args.out[:-4] if args.out.lower().endswith(".ipc") else args.out
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)

    t0 = time.time()
    workdir = os.path.dirname(os.path.abspath(args.out))
    proc = subprocess.run([exe, board, out], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800,
                          cwd=workdir)
    ipc = out + ".ipc"
    # ipc356_out.exe 把日志写在 cwd；用 cwd=输出目录避免污染仓库根，并把日志收进证据
    log_src = os.path.join(workdir, "ipc356_out.log")
    log_dst = os.path.join(workdir, "ipc356_out.log")
    log_tail = ""
    if os.path.exists(log_src):
        try:
            with open(log_src, encoding="utf-8", errors="replace") as f:
                log_tail = f.read().strip()[-800:]
        except OSError:
            pass
    ok = os.path.exists(ipc) and os.path.getsize(ipc) > 0
    receipt = {"tool": "brd_ipc", "brd": args.brd, "ipc": ipc,
               "rc": proc.returncode, "bytes": os.path.getsize(ipc) if ok else 0,
               "ok": ok, "elapsed_s": round(time.time() - t0, 1),
               "cwd": workdir, "log": log_dst if os.path.exists(log_dst) else "",
               "log_tail": log_tail, "warnings": (proc.stderr or "").strip()[:500]}
    with open(os.path.join(os.path.dirname(ipc), "brd_ipc.receipt.json"), "w",
              encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
