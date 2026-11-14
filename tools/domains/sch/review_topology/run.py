"""核心拓扑识别（原型）：从核心器件引脚抽取无源外围角色并输出签名。

只读网表；输出 out/sch/review_topology/<run>/topology.json + summary.md + receipt.json
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common")))
import pst_netlist  # noqa: E402

PASSIVE = set("RCLFB")
CORE = set("UJTYXD")
RAIL_KW = re.compile(r"(VCC|VDD|3V3|5V0|1V8|2V5|1V2|VIN|VAUX|VREF|AVDD|DVDD|PVDD|P3V3|P5V0)", re.I)
GND_KW = re.compile(r"^(A?GND|P?GND|D?GND|GNDA|GNDD|EARTH)$", re.I)


def load(path):
    d = pst_netlist.load(path)
    pin_net, net_pins, prim = {}, collections.defaultdict(set), {}
    for p in d["parts"]:
        prim[p["refdes"].upper()] = p.get("primitive", "")
    for net in d["nets"]:
        name = net["name"] or ""
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), nd["pin"].strip().upper())
            pin_net[key] = name
            net_pins[name].add(key)
    # 两脚无源边
    edges = collections.defaultdict(list)  # net -> [(other_net, ref, type)]
    ref_pins = collections.defaultdict(dict)
    for (ref, pin), net in pin_net.items():
        ref_pins[ref][pin] = net
    for ref, pins in ref_pins.items():
        if len(pins) != 2 or ref[0] not in PASSIVE:
            continue
        (pa, na), (pb, nb) = list(pins.items())
        if na == nb:
            continue
        edges[na].append((nb, ref, ref[0]))
        edges[nb].append((na, ref, ref[0]))
    return d, pin_net, net_pins, prim, edges


def kind_of(net: str, net_pins) -> str:
    if GND_KW.match(net.split("_")[0]) or net.upper().startswith(("GND", "AGND", "PGND")):
        return "GND"
    if RAIL_KW.search(net):
        return "RAIL"
    return "SIGNAL"


def role_of(pin, net, pin_net, net_pins, prim, edges, depth=3, seen=None):
    """返回该引脚的无源角色列表 [(role, ref, other_class)]。"""
    seen = seen or set()
    if kind_of(net, net_pins) == "GND":
        return []
    out = []
    for nb, ref, typ in edges.get(net, []):
        if ref in seen:
            continue
        cls = kind_of(nb, net_pins)
        if depth <= 0:
            out.append(("TRUNCATED", ref, cls))
            continue
        # 另一端是否核心引脚
        corepins = [p for p in net_pins.get(nb, ()) if p[0][0] in CORE]
        if typ == "C":
            if cls == "GND":
                out.append(("BYPASS", ref, "GND"))
            elif cls == "RAIL":
                out.append(("BYPASS_RAIL", ref, "RAIL"))
            elif corepins:
                out.append(("AC_COUPLE", ref, "CORE"))
            else:
                out.append(("OPEN", ref, cls))
        elif typ == "R":
            if cls == "GND":
                out.append(("PULLDOWN", ref, "GND"))
            elif cls == "RAIL":
                out.append(("PULLUP", ref, "RAIL"))
            elif corepins:
                out.append(("SERIES_R", ref, "CORE"))
            else:
                out.append(("SERIES_R", ref, cls))
        elif typ in ("L", "FB"):
            if cls == "GND":
                out.append(("FILTER_LC", ref, "GND"))
            else:
                out.append(("SERIES_L", ref, cls))
        # 两跳：R/L — C — GND → 滤波（仅在信号网继续，避免从 GND/RAIL 大扇出爆炸）
        if cls in ("GND", "RAIL") or typ not in ("R", "L", "FB"):
            continue
        for nb2, ref2, typ2 in list(edges.get(nb, []))[:200]:
            if ref2 == ref or ref2 in seen:
                continue
            if typ2 == "C" and kind_of(nb2, net_pins) == "GND":
                out.append(("FILTER_RC" if typ == "R" else "FILTER_LC", ref, f"via {ref2}"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="核心拓扑识别（原型）")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    d, pin_net, net_pins, prim, edges = load(args.netlist)
    cores = sorted({r for r in prim if r[0] in CORE})
    per_pin, counts = {}, collections.Counter()
    for ref in cores:
        for (pref, pinnum), net in sorted(pin_net.items()):
            if pref != ref:
                continue
            roles = role_of((pref, pinnum), net, pin_net, net_pins, prim, edges)
            if not roles:
                continue
            per_pin[f"{pref}.{pinnum}"] = {"net": net, "roles": [r[0] for r in roles],
                                           "detail": roles}
            for r in roles:
                counts[r[0]] += 1

    # 按“连通性”聚合拓扑簇：同一簇 = 通过无源网络连在一起的一组元件
    # 并查集：共享“非地/非电源”网络的元件视为同一簇
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for net, items in edges.items():
        if kind_of(net, net_pins) == "GND":
            continue
        refs = [ref for _, ref, _ in items]
        for r in refs[1:]:
            union(refs[0], r)

    # 每个引脚的角色（已算好）→ 归到元件所在簇
    chips = {}
    for pin_key, info in per_pin.items():
        ref, pin = pin_key.split(".", 1)
        for role, mref, target in info["detail"]:
            root = find(mref)
            c = chips.setdefault(ref, {}).setdefault(root, {
                "members": [], "pins": [], "roles": set(), "nets": set()})
            if mref not in c["members"]:
                c["members"].append(mref)
            if pin not in c["pins"]:
                c["pins"].append(pin)
            c["roles"].add(role)
            c["nets"].add(info["net"])

    # 收敛输出：簇按成员数排序，角色转列表，推断主功能
    for ref, cl in chips.items():
        out_cl = []
        for i, (root, c) in enumerate(sorted(cl.items(), key=lambda kv: -len(kv[1]["members"]))):
            roles = sorted(c["roles"])
            primary = roles[0]
            for prefer in ("BYPASS", "FILTER_RC", "FILTER_LC", "AC_COUPLE",
                           "DIFF_TERM", "SERIES_R", "PULLUP", "PULLDOWN", "OPEN"):
                if prefer in c["roles"]:
                    primary = prefer
                    break
            out_cl.append({"id": f"{ref}-C{i+1}", "primary": primary,
                           "roles": roles, "members": sorted(c["members"]),
                           "pins": sorted(c["pins"], key=lambda x: (len(x), x)),
                           "nets": sorted(c["nets"])[:6]})
        chips[ref] = out_cl

    out = {"schema": "sch.review.topology.v1", "netlist": args.netlist,
           "core_devices": len(cores), "pins_with_roles": len(per_pin),
           "role_counts": dict(counts), "pins": per_pin,
           "chips": {k: {"primitive": prim.get(k, ""), "clusters": v} for k, v in sorted(chips.items())},
           "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(out, open(os.path.join(args.out, "topology.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    lines = ["# 核心拓扑识别（8TR 首例）", "",
             f"- 核心器件（U/J/T/Y/X/D）：{len(cores)} 个",
             f"- 有外围角色的引脚：{len(per_pin)} 个", "",
             "## 角色计数", "", "| 角色 | 数量 |", "|---|---|"]
    for k, v in counts.most_common():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## 每芯片拓扑簇（前 12 芯片，按连通性聚合）", "", "| 芯片 | 拓扑簇 |", "|---|---|"]
    for ref, cl in list(chips.items())[:12]:
        parts = [f"{c['id']}:{c['primary']}({len(c['members'])}件)" for c in cl[:6]]
        lines.append(f"| {ref} | " + "、".join(parts) + " |")
    lines += ["", "## 样例（前 20 条）", ""]
    for i, (pin, info) in enumerate(list(per_pin.items())[:20]):
        lines.append(f"- `{pin}` ({info['net']}): {', '.join(info['roles'])}")
    open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    receipt = {"workflow": "sch.review.topology", "netlist": args.netlist,
               "core_devices": len(cores), "pins_with_roles": len(per_pin),
               "role_counts": dict(counts), "verdict": "PASS",
               "generated": out["generated"]}
    json.dump(receipt, open(os.path.join(args.out, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"cores": len(cores), "pins": len(per_pin),
                      "roles": counts.most_common(6)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
