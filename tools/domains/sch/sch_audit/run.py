"""独立工具：原理图 ↔ 板级一致性审计（STANDALONE，只读）。

输入：
  --netlist <pstxnet.dat 或网表目录>   （原理图侧，走 pst_netlist 解析）
  --ipc <IPC-D-356 文件>               （板侧，Allegro 导出的 as-built 连接）
  --drc <Capture DRC/ERC 报告>         （可选，解析 WARNING/ERROR）
输出：
  findings.json + report.md

检查类别：
  P1 引脚集合差异（原理图有/板上有）
  P2 同一原理图网络在板上被拆到多个网络
  P3 同一板网络在原理图上对应多个网络
  P4 成对交换（A↔B 两个网络的引脚互换，典型 TX/RX 交叉）
  P5 N/C 冲突（一侧标 N/C，另一侧接真实网络）
  P6 原理图内部：单点网
  P7 DRC/ERC 报告统计

退出码：0（有发现也算成功）；2 输入缺失/解析失败。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

_HERE = os.path.dirname(os.path.abspath(__file__))
_COMMON = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common"))
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)

import pst_netlist  # noqa: E402

SCHEMA = "sch.audit.v1"
NC_MARKERS = {"N/C", "NC", "NO_CONNECT", "NOCONNECT", ""}


def norm_pin(pin: str) -> str:
    return re.sub(r"\s+", "", pin or "").upper()


def parse_ipc(path: str) -> tuple[dict, dict]:
    """返回 (pin->net, net->set(pin))。

    列格式在 2 位与 3 位引脚号上宽度不一致（如 `-92` 与 `-102`），
    因此按“类型+网络 / 位号 / 引脚”三个 token 解析，避免列偏移。
    """
    pins: dict[tuple[str, str], str] = {}
    nets: dict[str, set] = defaultdict(set)
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            rec = raw.rstrip("\r\n")
            if not rec.startswith(("317", "327")):
                continue
            net = rec[3:17].strip()
            tokens = rec[:40].split()
            if len(tokens) < 3:
                continue
            ref, pin = tokens[1], tokens[2]
            if pin.startswith("-"):
                pin = pin[1:]
            if not ref or not pin:
                continue
            key = (ref.upper(), norm_pin(pin))
            pins[key] = net
            nets[net].add(key)
    return pins, nets


def load_schematic(netlist_path: str) -> tuple[dict, dict]:
    data = pst_netlist.load(netlist_path)
    pins: dict[tuple[str, str], str] = {}
    nets: dict[str, set] = defaultdict(set)
    for net in data["nets"]:
        name = net["name"] or ""
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), norm_pin(nd["pin"]))
            pins[key] = name
            nets[name].add(key)
    return pins, nets


def is_nc(name: str) -> bool:
    return (name or "").strip().upper() in NC_MARKERS


def audit(sch_pins, sch_nets, brd_pins, brd_nets) -> dict:
    findings = {
        "pin_only_sch": [], "pin_only_brd": [],
        "sch_net_split": [], "brd_net_split": [],
        "swaps": [], "nc_conflicts": [],
    }

    for key in sorted(set(sch_pins) - set(brd_pins)):
        findings["pin_only_sch"].append(
            {"refdes": key[0], "pin": key[1], "sch_net": sch_pins[key]})
    for key in sorted(set(brd_pins) - set(sch_pins)):
        findings["pin_only_brd"].append(
            {"refdes": key[0], "pin": key[1], "brd_net": brd_pins[key]})

    # P2：原理图网络在板上被拆
    for sname, members in sch_nets.items():
        if is_nc(sname) or not sname:
            continue
        bnames = Counter(brd_pins[m] for m in members if m in brd_pins)
        if len(bnames) > 1:
            findings["sch_net_split"].append({
                "sch_net": sname,
                "size": len(members),
                "board_nets": {b: c for b, c in bnames.items()},
                "pins_by_board_net": {
                    b: sorted(f"{r}.{p}" for (r, p) in members
                              if brd_pins.get((r, p)) == b)
                    for b in bnames},
            })

    # P3：板网络在原理图上对应多个网络
    for bname, members in brd_nets.items():
        if bname.startswith("m0") or not bname:
            continue
        snames = Counter(sch_pins[m] for m in members if m in sch_pins)
        if len(snames) > 1:
            findings["brd_net_split"].append({
                "brd_net": bname,
                "size": len(members),
                "sch_nets": {s: c for s, c in snames.items()},
                "pins_by_sch_net": {
                    s: sorted(f"{r}.{p}" for (r, p) in members
                              if sch_pins.get((r, p)) == s)
                    for s in snames},
            })

    # P4：成对交换（A 的引脚在板上落到 B，且 B 的引脚落到 A）
    moved = defaultdict(set)  # (sch_net, brd_net) -> pins
    for key in set(sch_pins) & set(brd_pins):
        s, b = sch_pins[key], brd_pins[key]
        if s and b and not is_nc(s) and not is_nc(b) and s != b \
                and not b.startswith("m0"):
            moved[(s, b)].add(key)
    for (s, b), pins in sorted(moved.items()):
        back = moved.get((b, s), set())
        if back:
            findings["swaps"].append({
                "sch_net": s, "brd_net": b,
                "pins_forward": sorted(f"{r}.{p}" for r, p in pins),
                "pins_back": sorted(f"{r}.{p}" for r, p in back),
            })

    # P5：N/C 冲突
    for key in set(sch_pins) & set(brd_pins):
        s, b = sch_pins[key], brd_pins[key]
        if is_nc(s) != is_nc(b):
            findings["nc_conflicts"].append({
                "refdes": key[0], "pin": key[1], "sch_net": s, "brd_net": b})

    findings["single_node_nets"] = [
        {"net": n, "pin": sorted(f"{r}.{p}" for r, p in m)[0]}
        for n, m in sch_nets.items() if n and len(m) == 1]

    # NC 归一口径（透明化：NC 与板级 N/C 视为同义，报告需给出被归一的数量）
    sch_nc = {k for k, v in sch_pins.items() if is_nc(v)}
    brd_nc = {k for k, v in brd_pins.items() if is_nc(v)}
    findings["nc_normalized"] = {
        "sch_nc": len(sch_nc),
        "brd_nc": len(brd_nc),
        "matched": len(sch_nc & brd_nc),
        "only_sch": len(sch_nc - brd_nc),
        "only_brd": len(brd_nc - sch_nc),
        "note": "NC 与板级 N/C 视为同义；only_* 为仅一侧标 N/C 的引脚，不计入差异",
    }
    return findings


def parse_drc(path: str) -> dict:
    counts = Counter()
    samples = defaultdict(list)
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.search(r"(WARNING|ERROR)\(ORCAP-(\d+)\)", line)
            if m:
                code = f"{m.group(1)}(ORCAP-{m.group(2)})"
                counts[code] += 1
                if len(samples[code]) < 3:
                    samples[code].append(line.strip()[:200])
    return {"total": sum(counts.values()), "by_code": dict(counts),
            "samples": dict(samples)}


def render_md(f: dict, drc: dict | None, src: dict) -> str:
    lines = ["# 原理图 ↔ 板级一致性审计", "",
             f"- 原理图网表：`{src['netlist']}`",
             f"- 板级 IPC：`{src['ipc']}`"]
    if drc:
        lines.append(f"- DRC/ERC：`{src['drc']}`（{drc['total']} 条）")
    lines += ["", "## 汇总", "", "| 检查 | 数量 |", "|---|---:|"]
    rows = [("P1a 只在原理图有的引脚", len(f["pin_only_sch"])),
            ("P1b 只在板上有的引脚", len(f["pin_only_brd"])),
            ("P2 原理图网络在板上被拆", len(f["sch_net_split"])),
            ("P3 板网络在原理图上对应多网", len(f["brd_net_split"])),
            ("P4 成对交换", len(f["swaps"])),
            ("P5 N/C 冲突", len(f["nc_conflicts"])),
            ("P6 单点网", len(f["single_node_nets"]))]
    for name, n in rows:
        lines.append(f"| {name} | {n} |")
    nc = f.get("nc_normalized") or {}
    if nc:
        lines += ["", "## N/C 归一化", "",
                  f"- 原理图 NC：{nc.get('sch_nc', 0)} 脚；板级 N/C：{nc.get('brd_nc', 0)} 脚；一致 {nc.get('matched', 0)} 脚",
                  f"- 仅原理图 NC：{nc.get('only_sch', 0)}；仅板级 N/C：{nc.get('only_brd', 0)}"
                  "（不计入差异，仅作披露）"]

    def table(title, key, cols):
        items = f.get(key, [])
        if not items:
            return
        lines.extend(["", f"## {title}", "", "| " + " | ".join(cols) + " |",
                      "|" + "---|" * len(cols)])
        for it in items[:30]:
            cells = []
            for c in cols:
                v = it.get(c, "")
                if isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False)[:220]
                cells.append(str(v).replace("|", "\\|")[:220])
            lines.append("| " + " | ".join(cells) + " |")
        if len(items) > 30:
            lines.append(f"| … | 共 {len(items)} 条，见 findings.json |" + " |" * (len(cols) - 2))

    table("P1a 只在原理图有的引脚", "pin_only_sch", ["refdes", "pin", "sch_net"])
    table("P1b 只在板上有的引脚", "pin_only_brd", ["refdes", "pin", "brd_net"])
    table("P4 成对交换", "swaps", ["sch_net", "brd_net", "pins_forward", "pins_back"])
    table("P5 N/C 冲突", "nc_conflicts", ["refdes", "pin", "sch_net", "brd_net"])
    table("P6 单点网", "single_node_nets", ["net", "pin"])
    table("P2 原理图网络在板上被拆", "sch_net_split",
          ["sch_net", "size", "board_nets", "pins_by_board_net"])
    table("P3 板网络在原理图上对应多网", "brd_net_split",
          ["brd_net", "size", "sch_nets", "pins_by_sch_net"])

    if drc:
        lines += ["", "## DRC/ERC 统计", "", "| 代码 | 条数 | 样例 |", "|---|---:|---|"]
        for code, n in sorted(drc["by_code"].items(), key=lambda kv: -kv[1]):
            sample = (drc["samples"].get(code) or [""])[0].replace("|", "\\|")[:160]
            lines.append(f"| {code} | {n} | {sample} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="原理图 ↔ 板级一致性审计")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--ipc", required=True)
    ap.add_argument("--drc")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    netlist = os.path.abspath(args.netlist)
    if os.path.isdir(netlist):
        netlist = os.path.join(netlist, "pstxnet.dat")
    for p in (netlist, args.ipc):
        if not os.path.exists(p):
            print(f"[ERROR] 输入不存在: {p}", file=sys.stderr)
            return 2

    sch_pins, sch_nets = load_schematic(netlist)
    brd_pins, brd_nets = parse_ipc(args.ipc)
    findings = audit(sch_pins, sch_nets, brd_pins, brd_nets)

    drc = parse_drc(args.drc) if args.drc and os.path.exists(args.drc) else None
    record = {
        "schema": SCHEMA,
        "sources": {"netlist": netlist, "ipc": os.path.abspath(args.ipc),
                    "drc": os.path.abspath(args.drc) if drc else None},
        "counts": {"sch_pins": len(sch_pins), "brd_pins": len(brd_pins)},
        "findings": findings,
        "drc": drc,
    }
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "findings.json"), "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(render_md(findings, drc, record["sources"]))

    print(f"sch_pins={len(sch_pins)} brd_pins={len(brd_pins)} "
          f"swap={len(findings['swaps'])} "
          f"sch_split={len(findings['sch_net_split'])} "
          f"brd_split={len(findings['brd_net_split'])} "
          f"nc={len(findings['nc_conflicts'])} "
          f"only_sch={len(findings['pin_only_sch'])} "
          f"only_brd={len(findings['pin_only_brd'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
