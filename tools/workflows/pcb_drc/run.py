"""wf.pcb.drc：对 .brd 副本跑批处理 DRC（batch_drc -nographic），产出可复跑证据。

- 只读原板：复制到 <run>/ 后再跑；batch_drc 会更新副本并保留 <board>.orig；
- 输出 <run>/{batch_drc.log, findings.json, receipt.json}；
- 解析日志里的 "Total number of DRC errors N" 与各检查阶段耗时。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WF_ID, WF_VERSION = "wf.pcb.drc", 1
DEFAULT_CDSROOT = os.environ.get("CDSROOT") or r"D:\Hardware\Cadence\SPB_24.1"
ERR_RE = re.compile(r"Total number of DRC errors\s+(\d+)")
CHECK_RE = re.compile(r"=========\s*(check [^0-9]+?)\s+(\d+:\d+:\d+)")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_log(text: str) -> dict:
    m = ERR_RE.search(text)
    errors = int(m.group(1)) if m else None
    checks = [{"name": n.strip(), "elapsed": t} for n, t in CHECK_RE.findall(text)]
    return {"errors": errors, "checks": checks,
            "completed": "DRC update completed" in text}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--brd", required=True)
    ap.add_argument("--cdsroot", default=DEFAULT_CDSROOT)
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "pcb", "drc"))
    args = ap.parse_args(argv)

    brd = os.path.abspath(args.brd)
    exe = os.path.join(args.cdsroot, "tools", "bin", "batch_drc.exe")
    run = os.path.abspath(os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000))))
    os.makedirs(run, exist_ok=True)
    steps = []
    if not os.path.isfile(brd):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": "brd 不存在"})
        verdict = "FAIL"
    elif not os.path.isfile(exe):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": f"batch_drc 不存在: {exe}"})
        verdict = "FAIL"
    else:
        steps.append({"id": "s1_precheck", "status": "DONE"})
        copy = os.path.join(run, os.path.basename(brd))
        shutil.copy2(brd, copy)
        orig_sha = sha256(brd)
        t0 = time.time()
        proc = subprocess.run([exe, "-nographic", copy, "batch_drc.log"],
                              cwd=run, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=3600)
        elapsed = round(time.time() - t0, 1)
        log_path = os.path.join(run, "batch_drc.log")
        log_text = open(log_path, encoding="utf-8", errors="replace").read() if os.path.exists(log_path) else ""
        parsed = parse_log(log_text)
        steps.append({"id": "s2_drc", "status": "DONE" if proc.returncode == 0 else "FAIL",
                      "rc": proc.returncode, "elapsed_s": elapsed})
        errors = parsed["errors"]
        verdict = ("PASS" if proc.returncode == 0 and parsed["completed"] and errors == 0
                   else "FAIL")
        findings = {
            "schema": "pcb.drc.v1", "workflow": WF_ID, "run": run,
            "input": {"brd": brd, "sha256": orig_sha, "bytes": os.path.getsize(brd)},
            "copy": {"path": copy, "sha256": sha256(copy) if os.path.exists(copy) else None},
            "orig_backup": os.path.join(run, os.path.basename(brd) + ".orig"),
            "drc": parsed, "verdict": verdict,
        }
        json.dump(findings, open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        receipt = {
            "schema": "wf.pcb.drc.receipt.v1",
            "workflow": {"id": WF_ID, "version": WF_VERSION},
            "run": run, "steps": steps, "verdict": verdict,
            "outputs": {"findings": os.path.join(run, "findings.json"),
                        "log": log_path},
            "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        steps.append({"id": "s3_receipt", "status": "DONE"})
        print("verdict=%s errors=%s run=%s" % (verdict, errors, run))
        return 0 if verdict == "PASS" else 1
    json.dump({"schema": "wf.pcb.drc.receipt.v1", "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "steps": steps, "verdict": verdict},
              open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("verdict=%s run=%s" % (verdict, run))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
