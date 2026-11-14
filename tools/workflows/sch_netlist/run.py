"""工作流：wf.sch.netlist-export —— 从 .DSN 导出网表并读取为结构化数据（WORKFLOW）。

步骤（线性、可恢复）：
  s1_precheck : 只读前置检查（设计、Cadence 环境、输出目录）
  s2_export   : 调用 tools/domains/sch/dsn_export/run.py 生成 pstxnet/pstxprt/pstchip
  s3_read     : 调用 tools/domains/sch/netlist_read/run.py 生成 JSON + 摘要
  s4_receipt  : 生成 receipt.json（绑定输入指纹、步骤结果、未覆盖范围）

状态唯一事实源：<run>/state.json（cursor + 每步状态），支持中断续跑：
  python run.py --design <dsn> --run-root <base>     # 新运行
  python run.py --run <run目录>                      # 续跑

版本或输入指纹不匹配时 fail-closed，不静默从第 0 步重跑。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

WF_ID = "wf.sch.netlist-export"
WF_VERSION = 1

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PY = sys.executable
EXPORT = os.path.join(REPO, "tools", "domains", "sch", "dsn_export", "run.py")
READ = os.path.join(REPO, "tools", "domains", "sch", "netlist_read", "run.py")
DEFAULT_CDSROOT = r"D:\Hardware\Cadence\SPB_24.1"
ARTIFACTS = ("pstxnet.dat", "pstxprt.dat", "pstchip.dat")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(inputs: dict) -> str:
    blob = json.dumps(inputs, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def run_tool(argv: list[str], log_path: str) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        log.write("CMD: " + subprocess.list2cmdline(argv) + "\n")
        log.flush()
        proc = subprocess.run(argv, env=env, stdout=log, stderr=subprocess.STDOUT)
    with open(log_path, encoding="utf-8", errors="replace") as f:
        tail = f.read()[-2000:]
    return proc.returncode, tail


# --------------------------------------------------------------------------
# steps
# --------------------------------------------------------------------------
def s1_precheck(ctx: dict) -> dict:
    design = ctx["design"]
    cdsroot = ctx["cdsroot"]
    tclsh = os.path.join(cdsroot, "tools", "bin", "tclsh.exe")
    problems = []
    if not os.path.exists(design):
        problems.append(f"design not found: {design}")
    if not os.path.exists(tclsh):
        problems.append(f"tclsh not found: {tclsh}")
    for tool in (EXPORT, READ):
        if not os.path.exists(tool):
            problems.append(f"tool not found: {tool}")
    if problems:
        return {"status": "FAIL", "reason": "; ".join(problems)}
    return {"status": "DONE",
            "detail": {"design": design, "tclsh": tclsh,
                       "design_sha256": sha256(design)[:16]}}


def s2_export(ctx: dict) -> dict:
    out = os.path.join(ctx["run"], "netlist")
    rc, tail = run_tool([PY, EXPORT, "--design", ctx["design"], "--out", out,
                         "--cdsroot", ctx["cdsroot"]],
                        os.path.join(ctx["run"], "s2_export.log"))
    artifacts = {}
    for name in ARTIFACTS:
        p = os.path.join(out, name)
        if os.path.exists(p):
            artifacts[name] = {"size": os.path.getsize(p), "sha256": sha256(p)}
    if rc != 0 or len(artifacts) != len(ARTIFACTS):
        return {"status": "FAIL", "reason": f"export rc={rc}", "log_tail": tail}
    return {"status": "DONE", "detail": {"dir": out, "artifacts": artifacts},
            "log_tail": tail[-500:]}


def s3_read(ctx: dict) -> dict:
    src = os.path.join(ctx["run"], "netlist")
    out_dir = os.path.join(ctx["run"], "read")
    os.makedirs(out_dir, exist_ok=True)
    rc, tail = run_tool([PY, READ, "--netlist", src,
                         "--out", os.path.join(out_dir, "netlist.json"),
                         "--summary", os.path.join(out_dir, "summary.md")],
                        os.path.join(ctx["run"], "s3_read.log"))
    if rc not in (0, 4):
        return {"status": "FAIL", "reason": f"read rc={rc}", "log_tail": tail}
    with open(os.path.join(out_dir, "summary.md"), encoding="utf-8") as f:
        summary_md = f.read()
    verdict = "ERROR" if rc == 4 else ("WARN" if "结论：**WARN**" in summary_md
                                       else "PASS")
    return {"status": "DONE",
            "detail": {"json": os.path.join(out_dir, "netlist.json"),
                       "summary": os.path.join(out_dir, "summary.md"),
                       "verdict": verdict},
            "log_tail": tail}


STEPS = [
    ("s1_precheck", "query", s1_precheck),
    ("s2_export", "command", s2_export),
    ("s3_read", "command", s3_read),
]


# --------------------------------------------------------------------------
# engine
# --------------------------------------------------------------------------
def load_state(path: str) -> dict | None:
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_state(path: str, state: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def verdict_reason(ctx: dict, verdict: str) -> str:
    """从 read/summary.md 里取第一条 WARN 行，作为 verdict 依据。"""
    p = os.path.join(ctx["run"], "read", "summary.md")
    if verdict == "PASS" or not os.path.exists(p):
        return ""
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if "WARN" in line and line.lstrip().startswith("|"):
                    cells = [c.strip() for c in line.strip().strip("|").split("|")]
                    if len(cells) >= 3:
                        return f"{cells[0]}: {cells[2]}"
    except Exception:
        return ""
    return ""


def archive_dsn_locks(design: str, run: str) -> list:
    """Capture 打开 .DSN 会在源目录写 *.DSNlck；导出后移入 out/archive（不删除）。"""
    src_dir = os.path.dirname(os.path.abspath(design))
    dst_dir = os.path.join(REPO, "out", "archive", "dsnlck", os.path.basename(run))
    moved = []
    if not os.path.isdir(src_dir):
        return moved
    for name in sorted(os.listdir(src_dir)):
        if not name.lower().endswith(".dsnlck"):
            continue
        src = os.path.join(src_dir, name)
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, name)
        try:
            if os.path.exists(dst):
                dst = f"{dst}.{time.strftime('%H%M%S')}"
            os.replace(src, dst)
            moved.append({"from": src, "to": dst})
        except OSError as exc:
            moved.append({"from": src, "error": str(exc)})
    return moved


def write_receipt(ctx: dict, state: dict, verdict: str) -> str:
    receipt = {
        "schema": "wf.sch.netlist-export.receipt.v1",
        "workflow": {"id": WF_ID, "version": WF_VERSION},
        "run": ctx["run"],
        "inputs": state["inputs"],
        "input_fingerprint": state["fingerprint"],
        "steps": [{"id": s["id"], "type": s["type"], "status": s["status"]}
                  for s in state["steps"]],
        "artifacts": state.get("artifacts", {}),
        "byproducts": archive_dsn_locks(state["inputs"].get("design", ""), ctx["run"]),
        "verdict": verdict,
        "verdict_reason": verdict_reason(ctx, verdict),
        "unverified_scope": [
            "网表配置（netlist.cfg）为空文件，长网络名会被截断；与 GUI 产物未逐项比对",
            "未做 PCB（.brd）侧网表比对",
            "未做 DRC/ERC",
        ],
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    path = os.path.join(ctx["run"], "receipt.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    return path


def derive_verdict(state: dict) -> str:
    """已完成运行的结论：优先用 state 记录，其次回读 s3_read 结果。"""
    if state.get("verdict"):
        return state["verdict"]
    for step in reversed(state.get("steps", [])):
        if step.get("id") == "s3_read" and step.get("detail"):
            return step["detail"].get("verdict", "FAIL")
    return "FAIL"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--design")
    ap.add_argument("--run-root", default=os.path.join(REPO, "out", "sch",
                                                       "netlist-wf"))
    ap.add_argument("--run", help="续跑已有 run 目录")
    ap.add_argument("--cdsroot", default=DEFAULT_CDSROOT,
                    help="Cadence 安装根目录（默认固定 24.1，保证可复现）")
    ap.add_argument("--stop-after", metavar="STEP",
                    help="演练用：执行到指定步骤后停下并保留 state（不写 receipt）")
    args = ap.parse_args(argv)

    if args.run:
        run_dir = os.path.abspath(args.run)
        state_path = os.path.join(run_dir, "state.json")
        state = load_state(state_path)
        if state is None:
            print(f"[FAIL] no state.json in {run_dir}", file=sys.stderr)
            return 2
        if state["workflow"]["version"] != WF_VERSION:
            print("[FAIL] workflow version mismatch, refusing resume", file=sys.stderr)
            return 3
        ctx = {"run": run_dir, "design": state["inputs"]["design"],
               "cdsroot": state["inputs"]["cdsroot"]}
        if args.design and os.path.abspath(args.design) != ctx["design"]:
            print("[FAIL] design mismatch with recorded run", file=sys.stderr)
            return 3
        if state["fingerprint"] != fingerprint({"design": ctx["design"],
                                                "cdsroot": ctx["cdsroot"]}):
            print("[FAIL] input fingerprint mismatch, refusing resume",
                  file=sys.stderr)
            return 3
    else:
        if not args.design:
            print("[FAIL] --design is required for a new run", file=sys.stderr)
            return 2
        design = os.path.abspath(args.design)
        run_dir = os.path.join(os.path.abspath(args.run_root),
                               time.strftime("%Y%m%d-%H%M%S"))
        os.makedirs(run_dir, exist_ok=True)
        ctx = {"run": run_dir, "design": design, "cdsroot": os.path.abspath(args.cdsroot)}
        state = {
            "workflow": {"id": WF_ID, "version": WF_VERSION},
            "inputs": {"design": design, "cdsroot": ctx["cdsroot"]},
            "fingerprint": fingerprint({"design": design, "cdsroot": ctx["cdsroot"]}),
            "cursor": 0,
            "steps": [],
            "artifacts": {},
            "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }

    state_path = os.path.join(run_dir, "state.json")
    verdict = derive_verdict(state) if state["cursor"] >= len(STEPS) else "FAIL"

    while state["cursor"] < len(STEPS):
        step_id, step_type, fn = STEPS[state["cursor"]]
        print(f"[{state['cursor'] + 1}/{len(STEPS)}] {step_id}", flush=True)
        t0 = time.time()
        result = fn(ctx)
        result.update({"id": step_id, "type": step_type,
                       "elapsed_s": round(time.time() - t0, 1),
                       "finished": time.strftime("%Y-%m-%dT%H:%M:%S")})
        state["steps"].append(result)
        if result["status"] != "DONE":
            print(f"  {step_id} FAIL: {result.get('reason')}", file=sys.stderr)
            save_state(state_path, state)
            verdict = "FAIL"
            break
        if step_id == "s2_export":
            state["artifacts"] = result["detail"]["artifacts"]
        if step_id == "s3_read":
            verdict = result["detail"]["verdict"]
        state["cursor"] += 1
        save_state(state_path, state)
        if args.stop_after and step_id == args.stop_after:
            print(f"paused after {step_id}; resume with --run {run_dir}")
            return 0

    if state["cursor"] >= len(STEPS):
        state["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        state["verdict"] = verdict
        save_state(state_path, state)

    receipt = write_receipt(ctx, state, verdict)
    print(f"verdict={verdict} run={run_dir}")
    print(f"receipt={receipt}")
    return 0 if verdict in ("PASS", "WARN") else 4


if __name__ == "__main__":
    raise SystemExit(main())
