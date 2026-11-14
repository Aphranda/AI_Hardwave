"""差分路径检查（STEP，只读）：从发射/接收引脚出发，沿串联元件追踪到另一端。

模型：
- 顶点=网络；边=两脚串联元件（电容/电阻/磁珠），但"同基名 P↔N"的桥接视为端接，不当作通路；
- 直通器件（mux/缓冲/连接器）用 passthrough.json 的 pin 对模型，未登记则路径终止于该器件；
- 起终点=pinmap.json 里带极性函数的引脚（如 DP/DM、CLK_P/CLK_N）。

输出：每个起点能到达的带极性端点、路径链、极性一致性；以及"走到未登记器件/连接器"的终止点。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque

_HERE = os.path.dirname(os.path.abspath(__file__))
_COMMON = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common"))
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)

import pst_netlist  # noqa: E402

SUF = re.compile(r"^(?P<b>.*?)(?P<s>_P|_N|P|N)$")


def polarity(name: str):
    m = SUF.match(name or "")
    if m:
        return m.group("b"), m.group("s")[-1]
    toks = (name or "").split("_")
    for i, t in enumerate(toks):
        if t in ("P", "N") and 0 < i < len(toks) - 1:
            return "_".join(toks[:i]), t
    return None, None


def fn_polarity(func: str):
    return {"DM": "N", "DP": "P"}.get((func or "").upper(), (func or "")[-1:].upper() or None)


def load(netlist_path: str):
    data = pst_netlist.load(netlist_path)
    net_pins = defaultdict(set)
    pin_net = {}
    ref_pins = defaultdict(dict)
    for net in data["nets"]:
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), nd["pin"].strip().upper())
            net_pins[net["name"]].add(key)
            pin_net[key] = net["name"]
            ref_pins[key[0]][key[1]] = net["name"]
    return data, net_pins, pin_net, ref_pins


def build_graph(ref_pins, passthrough):
    adj = defaultdict(list)   # net -> [(other_net, part, kind)]
    terminals = defaultdict(set)  # net -> {refdes} 多脚器件（无直通模型）
    for ref, pmap in ref_pins.items():
        pins = list(pmap.items())
        if len(pins) == 2:
            (pa, na), (pb, nb) = pins
            ba, sa = polarity(na)
            bb, sb = polarity(nb)
            if not (sa and sb):
                continue  # 一端无极性（ESD/GND/电源）→ 不是信号通路
            if ba == bb:
                continue  # 同基名 → 差分端接，不是串联
            adj[na].append((nb, ref, "series"))
            adj[nb].append((na, ref, "series"))
        elif len(pins) > 2:
            for pin, net in pins:
                terminals[net].add(ref)
    for dev in passthrough.get("devices", []):
        for ref in dev.get("refdes", []):
            for a, b in dev.get("pairs", []):
                a, b = a.upper(), b.upper()
                if a in ref_pins.get(ref.upper(), {}) and b in ref_pins.get(ref.upper(), {}):
                    na = ref_pins[ref.upper()][a]
                    nb = ref_pins[ref.upper()][b]
                    adj[na].append((nb, ref, f"passthrough:{a}-{b}"))
                    adj[nb].append((na, ref, f"passthrough:{b}-{a}"))
    return adj, terminals


def trace(start_pin, pin_net, adj, labeled, terminals, max_nodes=20000):
    """BFS；返回可达的带极性端点及路径链。"""
    start_net = pin_net[start_pin]
    seen = {start_net}
    parent = {start_net: None}
    q = deque([start_net])
    hits = []
    terms = set()
    while q and len(seen) < max_nodes:
        net = q.popleft()
        for other, part, kind in adj[net]:
            if other in seen:
                continue
            seen.add(other)
            parent[other] = (net, part, kind)
            q.append(other)
            terms.update(terminals.get(other, ()))
            for pin in sorted(p for p in labeled if pin_net.get(p) == other):
                if pin == start_pin:
                    continue
                chain = []
                cur = other
                while parent[cur] is not None:
                    prev, p, k = parent[cur]
                    chain.append(f"{p}({k})")
                    cur = prev
                hits.append({"to": f"{pin[0]}.{pin[1]}", "net": other,
                             "chain": list(reversed(chain))})
    return hits, sorted(terms)


def dedupe_paths(paths):
    """双向各报一条合并为无序端点对，保留先出现的一条。"""
    seen, out = set(), []
    for p in paths:
        key = tuple(sorted((p["from"], p["to"])))
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="差分路径检查")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--pinmap", default=os.path.join(_HERE, "pinmap.json"))
    ap.add_argument("--passthrough", default=os.path.join(_HERE, "passthrough.json"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    data, net_pins, pin_net, ref_pins = load(args.netlist)
    with open(args.pinmap, encoding="utf-8") as f:
        pinmap = json.load(f)
    passthrough = {"devices": []}
    if os.path.exists(args.passthrough):
        with open(args.passthrough, encoding="utf-8") as f:
            passthrough = json.load(f)

    labeled = {}
    for dev in pinmap.get("devices", []):
        for ref in dev.get("refdes", []):
            for pin, func in dev.get("pins", {}).items():
                labeled[(ref.upper(), pin.upper())] = fn_polarity(func)

    present = {k: v for k, v in labeled.items() if k in pin_net}
    labeled = present
    adj, terminals = build_graph(ref_pins, passthrough)
    results = []
    terminals_hit = []
    for pin, pol in sorted(labeled.items()):
        if pole := pol:
            hits, terms = trace(pin, pin_net, adj, labeled, terminals)
            for h in hits:
                dest_pol = labeled.get(tuple(h["to"].split(".")))
                if not dest_pol:
                    continue
                verdict = "OK" if dest_pol == pol else "INVERTED"
                results.append({"from": f"{pin[0]}.{pin[1]}", "from_polarity": pol,
                                "to": h["to"], "to_polarity": dest_pol,
                                "verdict": verdict, "chain": h["chain"]})
            if not hits:
                terminals_hit.append({"from": f"{pin[0]}.{pin[1]}", "terminals": terms})

    os.makedirs(args.out, exist_ok=True)
    results = dedupe_paths(results)
    with open(os.path.join(args.out, "paths.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": "sch.diffpair.paths.v1",
                   "labeled_pins": len(labeled),
                   "paths": results,
                   "terminals": terminals_hit}, f, ensure_ascii=False, indent=1)
    bad = [r for r in results if r["verdict"] != "OK"]
    for r in bad:
        print(f"{r['verdict']}: {r['from']}({r['from_polarity']}) -> "
              f"{r['to']}({r['to_polarity']})  via {' -> '.join(r['chain'])}")
    print(f"paths={len(results)} inverted={len(bad)} "
          f"unmodeled={len(terminals_hit)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
