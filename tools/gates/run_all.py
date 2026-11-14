"""汇总门禁：一条命令跑完文档门禁 + 工具用例（STANDALONE，只读）。

在仓库尚无 Git hook 的阶段，作为“提交前手动门禁”的单一入口：
  python tools/gates/run_all.py [--repo <仓库根>] [--json]

退出码：0 全通过；1 有失败；2 环境错误。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
DOC_GATE = os.path.join(REPO, "tools", "gates", "doc_gate", "check_docs.py")
TOOL_GATE = os.path.join(REPO, "tools", "gates", "tool_gate", "check_tools.py")
ARCHIVE_GATE = os.path.join(REPO, "tools", "gates", "archive_gate", "check_archive.py")
TESTS_DIR = os.path.join(REPO, "tools", "tests")


def run(name: str, argv: list[str], cwd: str, env_extra: dict | None = None) -> dict:
    t0 = time.time()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    return {"name": name, "argv": argv, "returncode": proc.returncode,
            "elapsed_s": round(time.time() - t0, 2),
            "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def main(argv: list[str] | None = None) -> int:
    # Windows 控制台默认 GBK，子进程输出含 “▶” 等字符时 print 会抛
    # UnicodeEncodeError（rc=1）。统一按 UTF-8 + replace 输出，保证门禁可复跑。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="汇总门禁")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(os.path.join(repo, "docs")):
        print(f"[ERROR] docs/ not found under {repo}", file=sys.stderr)
        return 2

    results = [
        run("doc-gate", [sys.executable, DOC_GATE, "--repo", repo], repo),
        run("tool-gate", [sys.executable, TOOL_GATE, "--repo", repo], repo),
        run("archive-gate", [sys.executable, ARCHIVE_GATE, "--repo", repo], repo),
        run("tests", [sys.executable, "-m", "unittest", "discover",
                      "-s", TESTS_DIR, "-v"], repo),
        run("gui-gate", [sys.executable, os.path.join(repo, "tools", "gui", "app.py"),
                         "--self-check", "--light", "--no-write"], repo,
            {"AW_DSN": os.path.join(repo, "input", "projects", "TDR8TR", "Schematic",
                                    "TDR_8TR_PROBE_UNIT.DSN"),
             "AW_NETLIST": os.path.join(repo, "out", "sch", "netlist-wf",
                                        "20261113-214432", "netlist", "pstxnet.dat"),
             "AW_BRD": os.path.join(repo, "input", "projects", "TDR8TR", "Schematic",
                                    "allegro", "tdr_8tr_probe_unit.brd")}),
    ]

    failed = [r for r in results if r["returncode"] != 0]
    summary = {
        "schema": "gate.run-all.v1",
        "repo": repo,
        "verdict": "FAIL" if failed else "PASS",
        "checks": [{"name": r["name"], "returncode": r["returncode"],
                    "elapsed_s": r["elapsed_s"]} for r in results],
    }

    for r in results:
        tail = [ln for ln in (r["stdout"] + "\n" + r["stderr"]).splitlines() if ln.strip()]
        print(f"[{r['name']}] rc={r['returncode']} elapsed={r['elapsed_s']}s")
        for ln in tail[-3:]:
            print("  " + ln)
    print(f"SUMMARY verdict={summary['verdict']}")

    if args.json:
        print(json.dumps({"summary": summary, "raw": results}, ensure_ascii=False))

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
