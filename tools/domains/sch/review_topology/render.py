"""拓扑簇的 SVG 图示（示意图，非电气仿真图）。

输入：网表 + topology.json 的某个芯片簇；输出：内联 SVG 字符串。
布局：按连通分量“网络泳道”排布——同一网络上的引脚/元件画在同一行。
"""

from __future__ import annotations

import collections
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common")))
import pst_netlist  # noqa: E402

RAIL_KW = re.compile(r"(VCC|VDD|3V3|5V0|1V8|2V5|1V2|VIN|VREF|AVDD|DVDD)", re.I)
GND_KW = re.compile(r"^(A?GND|P?GND|D?GND|GNDA|GNDD|EARTH)$", re.I)
PASSIVE = set("RCLFB")


def load(path):
    d = pst_netlist.load(path)
    pin_net, ref_nets = {}, collections.defaultdict(list)
    for net in d["nets"]:
        name = net["name"] or ""
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), nd["pin"].strip().upper())
            pin_net[key] = name
            ref_nets[key[0]].append((nd["pin"].strip().upper(), name))
    return pin_net, ref_nets


def cls(net: str) -> str:
    if GND_KW.match(net.split("_")[0]) or net.upper().startswith(("GND", "AGND", "PGND")):
        return "GND"
    if RAIL_KW.search(net):
        return "RAIL"
    return "SIG"


def svg_for_cluster(cluster: dict, chip: str, pin_net: dict, ref_nets: dict) -> str:
    rows = []
    for m in cluster["members"]:
        nets = [n for _, n in ref_nets.get(m, [])][:2]
        pins = []
        for pin in cluster["pins"]:
            if pin_net.get((chip, pin), "") in nets:
                pins.append(pin)
        rows.append((m, nets, pins))
    n = max(len(rows), 1)
    h = 30 + 30 * n
    parts = [f'<svg viewBox="0 0 760 {h}" style="width:100%;height:auto;border:1px solid #d9e1ef;background:#fbfcfe">',
             f'<text x="8" y="16" font-size="10" font-weight="700" fill="#1f3864">{cluster["id"]} · {cluster["primary"]} · {len(cluster["members"])} 件</text>']
    for i, (m, nets, pins) in enumerate(rows[:n]):
        y = 36 + i * 30
        label = (chip + "." + "/".join(pins)) if pins else "—"
        parts.append(f'<rect x="8" y="{y-10}" width="110" height="20" fill="#fff" stroke="#1f3864"/>')
        parts.append(f'<text x="12" y="{y+4}" font-size="8.5">{label[:16]}</text>')
        parts.append(f'<line x1="118" y1="{y}" x2="170" y2="{y}" stroke="#2e7d32" stroke-width="1.2"/>')
        parts.append(f'<rect x="170" y="{y-10}" width="64" height="20" fill="#fff" stroke="#0f766e"/>')
        parts.append(f'<text x="174" y="{y+4}" font-size="9">{m}</text>')
        x = 240
        for net in nets[:2]:
            c = cls(net)
            colour = "#b91c1c" if c == "GND" else ("#b45309" if c == "RAIL" else "#1565c0")
            parts.append(f'<line x1="{x}" y1="{y}" x2="{x+180}" y2="{y}" stroke="{colour}" stroke-width="1.2"/>')
            parts.append(f'<text x="{x+2}" y="{y-3}" font-size="7.5" fill="{colour}">{net[:28]}</text>')
            x += 200
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------- 树状表示 ----------------
PASSIVE_SET = set("RCLFB")


def _cls(net: str) -> str:
    if GND_KW.match(net.split("_")[0]) or net.upper().startswith(("GND", "AGND", "PGND")):
        return "GND"
    if RAIL_KW.search(net):
        return "RAIL"
    return "SIG"


def tree_rows(cluster: dict, chip: str, pin_net: dict, ref_nets: dict, depth_max: int = 3):
    """把簇展开成树行：(深度, 类型, 标签, 附加信息)。"""
    rows = []
    member_net = {m: [n for _, n in ref_nets.get(m, [])] for m in cluster["members"]}
    seen_part = set()
    for pin in cluster["pins"]:
        net = pin_net.get((chip, pin), "")
        if not net:
            continue
        rows.append((0, "PIN", f"{chip}.{pin}", net))
        _expand(net, 1, rows, cluster, member_net, depth_max, set(), seen_part)
    return rows


def _expand(net, depth, rows, cluster, member_net, depth_max, seen, seen_part):
    if depth > depth_max or net in seen:
        return
    seen.add(net)
    kind = _cls(net)
    rows.append((depth, "NET", net, kind))
    if kind in ("GND", "RAIL"):
        return
    for m, nets in member_net.items():
        if net not in nets or m in seen_part:
            continue
        seen_part.add(m)
        other = [n for n in nets if n != net]
        rows.append((depth + 1, "PART", m, f"{m[0]}"))
        for n2 in other:
            _expand(n2, depth + 2, rows, cluster, member_net, depth_max, seen, seen_part)


def svg_tree(cluster: dict, chip: str, pin_net: dict, ref_nets: dict, depth_max: int = 3) -> str:
    rows = tree_rows(cluster, chip, pin_net, ref_nets, depth_max)
    if not rows:
        return ""
    row_h = 20
    h = 28 + row_h * len(rows)
    parts = [f'<svg viewBox="0 0 760 {h}" style="width:100%;height:auto;border:1px solid #d9e1ef;background:#fbfcfe">',
             f'<text x="8" y="15" font-size="10" font-weight="700" fill="#1f3864">{cluster["id"]} · {cluster["primary"]} · {len(cluster["members"])} 件</text>']
    for i, (depth, typ, label, extra) in enumerate(rows):
        y = 30 + i * row_h
        x = 10 + depth * 26
        if depth:
            parts.append(f'<line x1="{x-14}" y1="{y-8}" x2="{x-14}" y2="{y-10}" stroke="#9ca3af"/>')
            parts.append(f'<line x1="{x-14}" y1="{y-8}" x2="{x-2}" y2="{y-8}" stroke="#9ca3af"/>')
        colour = {"PIN": "#1f3864", "NET": "#1565c0", "PART": "#0f766e"}.get(typ, "#6b7280")
        fill = {"PIN": "#eef2f9", "NET": "#eef5ff", "PART": "#eefaf6"}.get(typ, "#f3f4f6")
        parts.append(f'<rect x="{x}" y="{y-12}" width="{max(64, 12 + 6.2*len(label)):.0f}" height="16" fill="{fill}" stroke="{colour}"/>')
        parts.append(f'<text x="{x+4}" y="{y}" font-size="9" fill="{colour}">{label[:40]}</text>')
        tag = {"GND": "地", "RAIL": "电源", "SIG": "信号"}.get(extra, extra)
        parts.append(f'<text x="{x + max(64, 12 + 6.2*len(label)) + 8:.0f}" y="{y}" font-size="8" fill="#6b7280">{tag}</text>')
    parts.append("</svg>")
    return "\n".join(parts)
