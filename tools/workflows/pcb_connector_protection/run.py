"""wf.pcb.connector-protection：检查连接器信号是否配有 TVS/ESD 保护。

判据（netlist 级）：
  - 连接器：位号 `J*/USB*/P*`，或 primitive 含 FPC/CONN/HEADER；
  - 连接器上非地的每个引脚视为待查信号；
  - 保护器件：同一网络上有引脚、且另有引脚接地（AGND/DGND/PGND），并且不是 C/R/L/FB 等无源件
    （TVS/ESD/压敏/二极管均算；按 primitive/位号分类）；
  - 无保护器件的信号列入 unprotected。
输出：<run>/{findings.json, report.md, receipt.json}；有未保护信号 → WARN。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "common"))
WF_ID, WF_VERSION = "wf.pcb.connector-protection", 1
GROUNDS = ("AGND", "DGND", "PGND", "GND")
CONN_RE = re.compile(r"^(J|USB|P)\d", re.I)
CONN_PRIM = re.compile(r"(FPC|CONN|HEADER|SOCKET)", re.I)
PASSIVE = re.compile(r"^(C_|CAP|R_|RES|L_|IND|FB)", re.I)
TVS = re.compile(r"(TVS|ESD|SMAJ|SMBJ|SMCJ|PESD|RClamp|TPD|USBLC|SP0|VAR)", re.I)
DIODE = re.compile(r"^(D|Z)\d", re.I)


def classify(ref: str, primitive: str) -> str:
    text = f"{ref} {primitive}"
    if TVS.search(text):
        return "TVS/ESD"
    if ref.upper().startswith("RV"):
        return "varistor"
    if DIODE.match(ref):
        return "diode/zener"
    return "clamp"


def analyze(data: dict, grounds=GROUNDS) -> dict:
    parts = {p["refdes"]: p.get("primitive", "") for p in data.get("parts", [])}
    pins = {}      # ref -> [(net, pin)]
    net_refs = {}  # net -> {ref: [pins]}
    for net in data["nets"]:
        name = net.get("name") or ""
        for nd in net["nodes"]:
            r, p = nd["refdes"], nd["pin"]
            pins.setdefault(r, []).append((name, p))
            net_refs.setdefault(name, {}).setdefault(r, []).append(p)

    connectors = sorted(r for r in pins if CONN_RE.match(r) or CONN_PRIM.search(parts.get(r, "")))

    def protections_on(net: str, exclude: set) -> list:
        out = []
        for other in net_refs.get(net, {}):
            if other in exclude or other in connectors:
                continue
            other_nets = {n for n, _ in pins.get(other, [])}
            if not (other_nets & set(grounds)):
                continue
            prim_o = parts.get(other, "") or ""
            if PASSIVE.match(prim_o) or other[:1].upper() in ("U", "Q", "Y", "X"):
                continue
            if not (TVS.search(other + " " + prim_o) or re.match(r"^(D|Z|RV)\d", other)):
                continue
            out.append({"refdes": other, "kind": classify(other, prim_o)})
        return out

    # 串联可越过元件（保险丝/电阻/电感/磁珠/二极管）继续找保护，深度 1
    series = {}
    for ref, plist in pins.items():
        if ref in connectors:
            continue
        prim = parts.get(ref, "") or ""
        if not (re.match(r"^(F|R|L)\d", ref)
                or re.search(r"(FUSE|PPTC|POLYFUSE|RES|IND|FB|FERRITE)", prim, re.I)):
            continue
        nets = sorted({n for n, _ in plist})
        if len(nets) == 2:
            a, b = nets
            series.setdefault(a, []).append((b, ref))
            series.setdefault(b, []).append((a, ref))

    res = []
    for ref in connectors:
        prim = parts.get(ref, "")
        signals, protected, unprotected = [], [], []
        for name, pin in sorted(pins.get(ref, [])):
            if name in grounds or name.upper() == "NC":
                continue
            exclude = {ref}
            prot = protections_on(name, exclude)
            via = []
            if not prot:
                for nb, comp in series.get(name, [])[:8]:
                    p2 = protections_on(nb, exclude | {comp})
                    if p2:
                        prot = p2
                        via = [comp]
                        break
            entry = {"net": name, "pin": pin, "protected": bool(prot),
                     "protections": prot, "via": via}
            signals.append(entry)
            (protected if prot else unprotected).append(name)
        res.append({"connector": ref, "primitive": prim,
                    "signals": len(signals), "protected": len(protected),
                    "unprotected": len(unprotected),
                    "unprotected_nets": sorted(set(unprotected)),
                    "pins": signals})
    stats = {"connectors": len(res),
             "signals": sum(r["signals"] for r in res),
             "protected": sum(r["protected"] for r in res),
             "unprotected": sum(r["unprotected"] for r in res)}
    return {"grounds": list(grounds), "connectors": res, "stats": stats}


def render_md(res: dict, netlist: str) -> str:
    lines = ["# 连接器 TVS/ESD 保护检查", "", f"- 网表：`{netlist}`",
             f"- 连接器 {res['stats']['connectors']}，信号 {res['stats']['signals']}，"
             f"有保护 {res['stats']['protected']}，未保护 {res['stats']['unprotected']}", "",
             "| 连接器 | 型号 | 信号 | 有保护 | 未保护 | 未保护网络 |", "|---|---|---:|---:|---:|---|"]
    for r in res["connectors"]:
        lines.append("| %s | %s | %d | %d | %d | %s |" % (
            r["connector"], (r["primitive"] or "")[:26], r["signals"],
            r["protected"], r["unprotected"], "、".join(r["unprotected_nets"][:8]) or "—"))
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--grounds", default=",".join(GROUNDS))
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "pcb", "connector-protection"))
    args = ap.parse_args(argv)

    run = os.path.abspath(os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000))))
    os.makedirs(run, exist_ok=True)
    steps = []
    if not os.path.exists(args.netlist):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": "netlist 不存在"})
        res = {"connectors": [], "stats": {}}
        verdict = "FAIL"
    else:
        import pst_netlist
        path = args.netlist
        if os.path.isdir(path):
            path = os.path.join(path, "pstxnet.dat")
        data = pst_netlist.load(path)
        res = analyze(data)
        steps.append({"id": "s1_netlist", "status": "DONE", "nets": len(data["nets"])})
        verdict = "WARN" if res["stats"]["unprotected"] else "PASS"
        steps.append({"id": "s2_analyze", "status": "DONE", **res["stats"]})

    findings = {"schema": "pcb.connector-protection.v1", "workflow": WF_ID, "run": run,
                "inputs": {"netlist": os.path.abspath(args.netlist)}, **res,
                "verdict": verdict, "steps": steps}
    json.dump(findings, open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(run, "report.md"), "w", encoding="utf-8").write(
        render_md(res, args.netlist))
    receipt = {"schema": "wf.pcb.connector-protection.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "steps": steps, "verdict": verdict,
               "outputs": {"findings": os.path.join(run, "findings.json"),
                           "report": os.path.join(run, "report.md")},
               "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("verdict=%s connectors=%d unprotected=%d run=%s" % (
        verdict, res["stats"].get("connectors", 0), res["stats"].get("unprotected", 0), run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
