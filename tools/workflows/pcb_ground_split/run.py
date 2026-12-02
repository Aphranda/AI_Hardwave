"""wf.pcb.ground-split：地分割与跨分割检查（netlist 域 + IPC 引脚坐标）。

判据：
  1. 地网络集合（默认 AGND/DGND/PGND）上每个元件属于哪些地；
  2. 同时挂两个及以上地的元件 = 地桥（bridges）；
  3. 一个信号网络的引脚分属不同地 → 该网络必须跨分割回流（crossing）；
  4. 用 IPC-D-356 引脚坐标给出跨分割网络到最近地桥的距离（回流绕行距离）。

v1 只做“引脚域 + 桥距离”；走线是否真的跨过铜皮缺口需要 cline 几何（Allegro 未提供
可直接枚举的 axlDBGetClines，留待后续用 artwork/ODB++ 方案）。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "common"))
WF_ID, WF_VERSION = "wf.pcb.ground-split", 1
GROUNDS = ("AGND", "DGND", "PGND")
POWER = re.compile(r"^\+|VCC|VDD|VBUS|VIN|DCIN|_V\d|15V|5V0|3V3", re.I)
PIN_RE = re.compile(r"^327(\S+)\s+(\S+)\s+(\S+)\s+.*?X([+-]\d{6})Y([+-]\d{6})")
COORD_SCALE = 1e4


def load_netlist(path: str):
    import pst_netlist
    if os.path.isdir(path):
        path = os.path.join(path, "pstxnet.dat")
    return pst_netlist.load(path)


def parse_ipc(path: str) -> dict:
    """{(net, refdes, pin): (x_mm, y_mm)}"""
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = PIN_RE.match(line)
            if not m:
                continue
            net, ref, pin, xs, ys = m.groups()
            pin = pin.lstrip("+-")
            try:
                out[(net, ref, pin)] = (int(xs) / COORD_SCALE, int(ys) / COORD_SCALE)
            except ValueError:
                continue
    return out


def analyze(data: dict, pins: dict, grounds=GROUNDS) -> dict:
    """返回 bridges / crossing / 统计。"""
    comp: dict[str, set] = {}
    net_nodes = {}
    for net in data["nets"]:
        name = net.get("name") or ""
        if name in grounds:
            for nd in net["nodes"]:
                comp.setdefault(nd["refdes"], set()).add(name)
        else:
            net_nodes[name] = net["nodes"]
    bridges = sorted(r for r, gs in comp.items() if len(gs & set(grounds)) >= 2)

    bridge_pins = []  # (ref, x, y)
    for (net, ref, pin), xy in pins.items():
        if ref in bridges and net in grounds:
            bridge_pins.append((ref, xy[0], xy[1]))

    crossing = []
    # 串联无源件（R/L/FB）把两个信号网连成一个“电气节点”，用于识别经串阻跨域的 I2C 等
    parts = {p["refdes"]: p.get("primitive", "") for p in data.get("parts", [])}
    two = {}
    for name, nodes in net_nodes.items():
        for nd in nodes:
            two.setdefault(nd["refdes"], []).append(name)
    adj = {}
    for ref, nets in two.items():
        uniq = sorted(set(nets))
        if len(uniq) != 2:
            continue
        if not re.match(r"^(RES|R_|FB|IND|L_)", parts.get(ref, ""), re.I):
            continue
        a, b = uniq
        if a in grounds or b in grounds:
            continue
        if POWER.search(a) or POWER.search(b):
            continue
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    for name, nodes in net_nodes.items():
        own_refs = [nd["refdes"] for nd in nodes]
        expand = set(own_refs)
        via = sorted(adj.get(name, ()))
        for nb in via:
            expand |= {nd["refdes"] for nd in net_nodes.get(nb, [])}
        domains = {r: sorted(comp.get(r, set()) & set(grounds)) for r in expand}
        used = sorted({d for ds in domains.values() for d in ds})
        if len(used) < 2:
            continue
        rows = []
        for nd in nodes:
            ref, pin = nd["refdes"], nd["pin"]
            xy = pins.get((name, ref, pin))
            rows.append({"refdes": ref, "pin": pin,
                         "domains": domains.get(ref, []),
                         "xy": [round(xy[0], 4), round(xy[1], 4)] if xy else None})
        near = None
        far = 0.0
        for r in rows:
            if not r["xy"]:
                continue
            for bref, bx, by in bridge_pins:
                d = math.hypot(r["xy"][0] - bx, r["xy"][1] - by)
                if near is None or d < near["distance_mm"]:
                    near = {"bridge": bref, "pin": f'{r["refdes"]}.{r["pin"]}',
                            "distance_mm": round(d, 3)}
                far = max(far, d)
        crossing.append({
            "net": name,
            "kind": ("nc" if name.upper() == "NC"
                     else ("power" if POWER.search(name) else "signal")),
            "domains": used, "pins": len(nodes), "via": via,
            "bridge_distance": near, "loop_span_mm": round(far, 3),
        })
    # 去掉串阻另一侧的 N#### 桩网络（其 via 已指向被报告的网络）
    names = {c["net"] for c in crossing}
    crossing = [c for c in crossing
                if not (re.match(r"^N\d+$", c["net"]) and len(c["via"]) == 1
                        and c["via"][0] in names)]
    crossing.sort(key=lambda c: (len(c["domains"]), c["kind"] != "signal", c["net"]))
    return {"grounds": list(grounds), "bridges": bridges,
            "crossing": crossing,
            "stats": {"crossing": len(crossing),
                      "signal": sum(1 for c in crossing if c["kind"] == "signal"),
                      "power": sum(1 for c in crossing if c["kind"] == "power")}}


def render_md(res: dict, netlist: str, ipc: str) -> str:
    lines = ["# 地分割与跨分割检查", "",
             f"- 网表：`{netlist}`", f"- IPC：`{ipc}`",
             f"- 地网络：{', '.join(res['grounds'])}",
             f"- 地桥：{', '.join(res['bridges']) or '—'}",
             f"- 跨分割网络：{res['stats']['crossing']}（信号 {res['stats']['signal']} / 电源 {res['stats']['power']}）",
             "", "| 网络 | 类型 | 地域 | 引脚数 | 最近地桥 | 距离 mm |", "|---|---|---|---:|---|---:|"]
    for c in res["crossing"]:
        b = c["bridge_distance"] or {}
        lines.append("| %s | %s | %s | %d | %s | %s |" % (
            c["net"], "信号" if c["kind"] == "signal" else "电源",
            "/".join(c["domains"]), c["pins"], b.get("bridge", "—"),
            b.get("distance_mm", "—")))
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--ipc", required=True)
    ap.add_argument("--grounds", default=",".join(GROUNDS))
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "pcb", "ground-split"))
    args = ap.parse_args(argv)

    run = os.path.abspath(os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000))))
    os.makedirs(run, exist_ok=True)
    steps = []
    if not os.path.exists(args.netlist) or not os.path.exists(args.ipc):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": "netlist/ipc 不存在"})
        verdict = "FAIL"
        res = {"grounds": [], "bridges": [], "crossing": [], "stats": {}}
    else:
        data = load_netlist(args.netlist)
        pins = parse_ipc(args.ipc)
        res = analyze(data, pins, tuple(g.strip() for g in args.grounds.split(",") if g.strip()))
        steps.append({"id": "s1_netlist", "status": "DONE", "nets": len(data["nets"])})
        steps.append({"id": "s2_ipc", "status": "DONE", "pins": len(pins)})
        verdict = "WARN" if res["stats"]["crossing"] else "PASS"
        steps.append({"id": "s3_analyze", "status": "DONE", **res["stats"]})

    findings = {"schema": "pcb.ground-split.v1", "workflow": WF_ID, "run": run,
                "inputs": {"netlist": os.path.abspath(args.netlist),
                           "ipc": os.path.abspath(args.ipc)},
                **res, "verdict": verdict, "steps": steps}
    json.dump(findings, open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(run, "report.md"), "w", encoding="utf-8").write(
        render_md(res, args.netlist, args.ipc))
    receipt = {"schema": "wf.pcb.ground-split.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "steps": steps, "verdict": verdict,
               "outputs": {"findings": os.path.join(run, "findings.json"),
                           "report": os.path.join(run, "report.md")},
               "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("verdict=%s crossing=%d bridges=%s run=%s" % (
        verdict, res["stats"].get("crossing", 0), ",".join(res["bridges"]) or "-", run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
