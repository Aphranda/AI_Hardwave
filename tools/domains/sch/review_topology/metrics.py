"""核心拓扑特征与上层指标（原型）：图不变量 + 拉普拉斯谱 + 有效电阻。

输入：topology.json（基础件）+ 网表；输出：metrics.json（每芯片特征/输运/异常占位）。
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common")))
import pst_netlist  # noqa: E402

RAIL = __import__("re").compile(r"(VCC|VDD|3V3|5V0|1V8|2V5|1V2|VIN|VREF|AVDD|DVDD)", __import__("re").I)
GND = __import__("re").compile(r"^(A?GND|P?GND|D?GND|GNDA|GNDD|EARTH)$", __import__("re").I)


def cls(net: str) -> str:
    if GND.match(net.split("_")[0]) or net.upper().startswith(("GND", "AGND", "PGND")):
        return "GND"
    if RAIL.search(net):
        return "RAIL"
    return "SIG"


def load(netlist: str):
    d = pst_netlist.load(netlist)
    pin_net, ref_nets = {}, collections.defaultdict(list)
    for net in d["nets"]:
        name = net["name"] or ""
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), nd["pin"].strip().upper())
            pin_net[key] = name
            ref_nets[key[0]].append((nd["pin"].strip().upper(), name))
    return pin_net, ref_nets


def graph_of(clusters, chip, pin_net, ref_nets):
    """返回 (nodes, adj)；节点为 ('P',pin) ('C',ref) ('N',net)。"""
    adj = collections.defaultdict(set)
    nodes = set()
    for c in clusters:
        for pin in c["pins"]:
            net = pin_net.get((chip, pin))
            if not net:
                continue
            nodes.add(("P", pin))
            nodes.add(("N", net))
            adj[("P", pin)].add(("N", net))
            adj[("N", net)].add(("P", pin))
        for m in c["members"]:
            nodes.add(("C", m))
            for _, net in ref_nets.get(m, []):
                nodes.add(("N", net))
                adj[("C", m)].add(("N", net))
                adj[("N", net)].add(("C", m))
    return sorted(nodes), adj


def features(nodes, adj, clusters, pin_net, chip):
    n = len(nodes)
    degs = [len(adj[x]) for x in nodes]
    # 聚类系数（在“元件共享网络”投影上）
    part_nei = collections.defaultdict(set)
    for x in nodes:
        if x[0] == "N":
            parts = [y for y in adj[x] if y[0] == "C"]
            for i, a in enumerate(parts):
                for b in parts[i+1:]:
                    part_nei[a].add(b)
                    part_nei[b].add(a)
    tri = sum(1 for x in part_nei for y in part_nei[x] if x < y and part_nei[x] & part_nei[y])
    possible = sum(len(v) * (len(v) - 1) / 2 for v in part_nei.values())
    clustering = tri / possible if possible else 0.0
    # 拉普拉斯谱（对偶图投影：节点索引化）
    idx = {x: i for i, x in enumerate(nodes)}
    L = np.zeros((n, n))
    for x in nodes:
        for y in adj[x]:
            i, j = idx[x], idx[y]
            L[i, i] += 1
            L[i, j] -= 1
    ev = np.linalg.eigvalsh(L) if n else np.array([0.0])
    lam = np.sort(ev)
    pos = [float(x) for x in lam if x > 1e-8]
    lam2 = pos[0] if pos else 0.0
    n_comp = int(sum(1 for x in lam if x < 1e-8))
    energy = float(np.sum(lam ** 2))
    sizes = [len(c["members"]) for c in clusters]
    role_cnt = collections.Counter()
    for c in clusters:
        role_cnt[c["primary"]] += 1
    total_role = sum(role_cnt.values()) or 1
    return {
        "n_nodes": n, "n_parts": sum(1 for x in nodes if x[0] == "C"),
        "n_pins": sum(1 for x in nodes if x[0] == "P"),
        "n_nets": sum(1 for x in nodes if x[0] == "N"),
        "deg_mean": float(np.mean(degs)) if degs else 0.0,
        "deg_var": float(np.var(degs)) if degs else 0.0,
        "clustering": round(clustering, 4),
        "lambda2": round(lam2, 4), "spectral_energy": round(energy, 2),
        "n_components": n_comp,
        "cluster_n": len(clusters),
        "cluster_size_mean": round(float(np.mean(sizes)), 2) if sizes else 0.0,
        "cluster_size_var": round(float(np.var(sizes)), 2) if sizes else 0.0,
        "roles": {k: round(v / total_role, 3) for k, v in role_cnt.items()},
    }


def transport(nodes, adj, pin_net, chip, clusters):
    """有效电阻：选取一个电源引脚与一个地端子作为端点。"""
    if len(nodes) < 3:
        return {"r_eff": None, "mix_time": None, "conductance": None}
    idx = {x: i for i, x in enumerate(nodes)}
    n = len(nodes)
    L = np.zeros((n, n))
    for x in nodes:
        for y in adj[x]:
            i, j = idx[x], idx[y]
            L[i, i] += 1
            L[i, j] -= 1
    Lp = np.linalg.pinv(L)
    src = None
    for c in clusters:
        for pin in c["pins"]:
            if cls(pin_net.get((chip, pin), "")) == "RAIL":
                src = ("P", pin)
                break
        if src:
            break
    dst = next((x for x in nodes if x[0] == "N" and cls(x[1]) == "GND"), None)
    r = None
    if src and dst:
        i, j = idx[src], idx[dst]
        r = float(Lp[i, i] + Lp[j, j] - 2 * Lp[i, j])
    lam = np.sort(np.linalg.eigvalsh(L))
    pos = [float(x) for x in lam if x > 1e-8]
    lam2 = pos[0] if pos else 0.0
    mix = (1.0 / lam2) if lam2 > 0 else None
    cond = (lam2 / n) if lam2 > 0 else None
    return {"r_eff": round(r, 4) if r is not None else None,
            "mix_time": round(mix, 3) if mix else None,
            "conductance": round(cond, 4) if cond else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="拓扑上层指标")
    ap.add_argument("--topology", required=True)
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    topo = json.load(open(args.topology, encoding="utf-8"))
    pin_net, ref_nets = load(args.netlist)
    out = {"schema": "sch.review.topology-metrics.v1",
           "basis": os.path.basename(args.topology), "chips": {}}

    for chip, info in topo.get("chips", {}).items():
        clusters = info.get("clusters", [])
        if not clusters:
            continue
        nodes, adj = graph_of(clusters, chip, pin_net, ref_nets)
        f = features(nodes, adj, clusters, pin_net, chip)
        t = transport(nodes, adj, pin_net, chip, clusters)
        out["chips"][chip] = {"primitive": info.get("primitive", ""), "features": f, "transport": t}

    json.dump(out, open(os.path.join(args.out, "metrics.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    ch = out["chips"]
    print(json.dumps({"chips": len(ch),
                      "sample": {k: {"lambda2": v["features"]["lambda2"],
                                     "clustering": v["features"]["clustering"],
                                     "r_eff": v["transport"]["r_eff"]}
                                 for k, v in list(ch.items())[:3]}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
