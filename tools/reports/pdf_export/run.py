"""HTML → PDF（无头 Edge 打印），供评审报告导出。

用法：
  python tools/reports/pdf_export/run.py --html <file.html> --pdf <out.pdf> [--dry-run]
说明：
  - 只读 HTML、只写 --pdf；不启动 GUI、不联网；
  - Edge 路径可用 --edge 或环境变量 EDGE_PATH 覆盖；
  - --dry-run 只打印将执行的命令（便于测试与审计）。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

EDGE_CANDIDATES = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def find_edge(explicit: str = "") -> str:
    if explicit:
        return explicit
    env = os.environ.get("EDGE_PATH", "")
    if env:
        return env
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    return ""


def build_cmd(edge: str, html: str, pdf: str, profile: str) -> list[str]:
    uri = "file:///" + os.path.abspath(html).replace("\\", "/")
    return [edge, "--headless=new", "--no-sandbox", "--disable-gpu",
            "--user-data-dir=" + profile, "--no-pdf-header-footer",
            "--print-to-pdf=" + os.path.abspath(pdf), uri]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="HTML → PDF（无头 Edge）")
    ap.add_argument("--html", required=True)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--edge", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.html):
        print(f"[ERROR] html 不存在: {args.html}")
        return 2
    edge = find_edge(args.edge)
    if not edge:
        print("[ERROR] 未找到 Edge；用 --edge 或 EDGE_PATH 指定")
        return 3
    os.makedirs(os.path.dirname(os.path.abspath(args.pdf)), exist_ok=True)
    profile = os.path.join(tempfile.gettempdir(), "dsh-edge-print")
    os.makedirs(profile, exist_ok=True)
    cmd = build_cmd(edge, args.html, args.pdf, profile)
    if args.dry_run:
        print(" ".join(cmd))
        return 0
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    if proc.returncode != 0 or not os.path.exists(args.pdf):
        print("[ERROR] 导出失败 rc=%s" % proc.returncode)
        print((proc.stderr or "")[-400:])
        return 1
    print("pdf=%s bytes=%d" % (args.pdf, os.path.getsize(args.pdf)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
