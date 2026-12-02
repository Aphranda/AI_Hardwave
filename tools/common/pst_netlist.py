"""Cadence PST 网表解析库（LIBRARY 形态）。

只读解析 pstxnet.dat / pstxprt.dat / pstchip.dat 三个文本文件，
输出统一的结构化字典（schema: sch.netlist.v1）。

不支持：写设计、访问设备、调用 Cadence 可执行文件。
"""

from __future__ import annotations

import hashlib
import os
import re

SCHEMA = "sch.netlist.v1"

_PROP_RE = re.compile(r"^\s*([A-Z_]+)\s*=\s*(.*)$")
_PART_HEAD_RE = re.compile(r"^\s*([^\s']+)\s+'(.*)'\s*:\s*;?\s*$")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _lines(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [ln.rstrip("\r\n") for ln in f]


def _quoted(text: str) -> str | None:
    """取出单引号内的内容（允许内容里出现转义反斜杠）。"""
    start = text.find("'")
    if start < 0:
        return None
    end = text.rfind("'")
    if end <= start:
        return None
    return text[start + 1:end]


def _value(text: str) -> str | None:
    m = _PROP_RE.match(text)
    if not m:
        return None
    raw = m.group(2).rstrip(",;")
    q = _quoted(raw)
    return q if q is not None else raw.strip()


# --------------------------------------------------------------------------
# pstchip.dat
# --------------------------------------------------------------------------
def parse_chip(path: str) -> dict[str, dict]:
    """primitive 名 -> {value, part_name, jedec_type, pins}。"""
    prims: dict[str, dict] = {}
    cur: dict | None = None
    in_pin = False
    pin_name: str | None = None

    for line in _lines(path):
        s = line.strip()
        if s.startswith("primitive "):
            name = _quoted(s) or s[len("primitive "):].rstrip(";").strip("'")
            cur = {"name": name, "value": None, "part_name": None,
                   "jedec_type": None, "pins": {}}
            prims[name] = cur
            pin_name = None
            continue
        if cur is None:
            continue
        if s == "end_primitive;":
            cur = None
            continue
        if s == "pin":
            in_pin = True
            pin_name = None
            continue
        if s == "end_pin;":
            in_pin = False
            pin_name = None
            continue
        if in_pin:
            q = _quoted(s)
            if pin_name is None and q is not None and s.endswith(":"):
                pin_name = q
                cur["pins"][pin_name] = {"number": None, "use": None}
            elif pin_name is not None:
                v = _value(s)
                if s.strip().upper().startswith("PIN_NUMBER"):
                    cur["pins"][pin_name]["number"] = v
                elif s.strip().upper().startswith("PINUSE"):
                    cur["pins"][pin_name]["use"] = v
            continue
        if s.strip().upper().startswith("VALUE"):
            cur["value"] = _value(s)
        elif s.strip().upper().startswith("PART_NAME"):
            cur["part_name"] = _value(s)
        elif s.strip().upper().startswith("JEDEC_TYPE"):
            cur["jedec_type"] = _value(s)

    return prims


# --------------------------------------------------------------------------
# pstxprt.dat
# --------------------------------------------------------------------------
def parse_parts(path: str) -> list[dict]:
    parts: list[dict] = []
    cur: dict | None = None

    for line in _lines(path):
        s = line.strip()
        if s == "PART_NAME":
            cur = {"refdes": None, "primitive": None, "section": None,
                   "c_path": None, "p_path": None, "prim_file": None,
                   "xy": None, "sch_orient": None, "sch_mirror": None,
                   "sch_bbox": None}
            parts.append(cur)
            continue
        if cur is None:
            continue
        if s.startswith("SECTION_NUMBER"):
            cur["section"] = s.split(None, 1)[1].strip() if " " in s else None
            continue
        if s == "END.":
            break
        if cur["refdes"] is None:
            m = _PART_HEAD_RE.match(line)
            if m:
                cur["refdes"] = m.group(1)
                cur["primitive"] = m.group(2)
                continue
        key = s.split("=", 1)[0].strip().upper() if "=" in s else ""
        if key in ("C_PATH", "P_PATH", "PRIM_FILE", "XY", "SCH_ORIENT",
                   "SCH_MIRROR", "SCH_BBOX"):
            cur[key.lower()] = _value(s)
    return parts


# --------------------------------------------------------------------------
# pstxnet.dat
# --------------------------------------------------------------------------
def parse_xnet(path: str) -> list[dict]:
    nets: list[dict] = []
    net: dict | None = None
    node: dict | None = None

    def flush_net():
        nonlocal net
        if net is not None:
            nets.append(net)
            net = None

    def flush_node():
        nonlocal node
        if node is not None and net is not None:
            net["nodes"].append(node)
            node = None

    for line in _lines(path):
        s = line.strip()
        if s == "NET_NAME":
            flush_node()
            flush_net()
            net = {"name": None, "c_signal": None, "nodes": []}
            continue
        if s == "END.":
            flush_node()
            flush_net()
            break
        if net is None:
            continue
        if s.startswith("NODE_NAME"):
            flush_node()
            rest = s[len("NODE_NAME"):].strip()
            bits = rest.split()
            node = {"refdes": bits[0] if bits else None,
                    "pin": bits[1] if len(bits) > 1 else None,
                    "path": None, "pin_name": None, "sch_loc": None}
            continue
        if s.startswith("C_SIGNAL") and node is None:
            net["c_signal"] = _value(s)
            continue
        if s.startswith("SCH_LOC") and node is not None:
            node["sch_loc"] = _value(s)
            continue
        if node is not None:
            q = _quoted(s)
            tail = s.rstrip(";").strip()
            if q is not None and tail.endswith("':"):
                if node["path"] is None:
                    node["path"] = q
                elif node["pin_name"] is None:
                    node["pin_name"] = q
                continue
            continue
        if net["name"] is None:
            q = _quoted(s)
            if q is not None:
                net["name"] = q
    flush_node()
    flush_net()
    return nets


# --------------------------------------------------------------------------
# 汇总与一致性检查
# --------------------------------------------------------------------------
def load(netlist_path: str, parts_path: str | None = None,
         chip_path: str | None = None) -> dict:
    base = os.path.dirname(os.path.abspath(netlist_path))
    parts_path = parts_path or os.path.join(base, "pstxprt.dat")
    chip_path = chip_path or os.path.join(base, "pstchip.dat")

    sources = {}
    for role, p in (("netlist", netlist_path), ("parts", parts_path),
                    ("chip", chip_path)):
        p = os.path.abspath(p)
        sources[role] = {"path": p,
                         "size": os.path.getsize(p),
                         "sha256": sha256_file(p)}

    nets = parse_xnet(netlist_path)
    parts = parse_parts(parts_path)
    prims = parse_chip(chip_path) if os.path.exists(chip_path) else {}

    for part in parts:
        prim = prims.get(part["primitive"] or "")
        part["value"] = prim.get("value") if prim else None
        part["jedec_type"] = prim.get("jedec_type") if prim else None
        part["pin_count"] = len(prim.get("pins", {})) if prim else None

    return {
        "schema": SCHEMA,
        "sources": sources,
        "nets": nets,
        "parts": parts,
        "primitives": prims,
    }


def summarize(data: dict) -> dict:
    nets = data["nets"]
    parts = data["parts"]
    nodes_total = sum(len(n["nodes"]) for n in nets)

    names = [n["name"] for n in nets if n["name"]]
    dup_names = sorted({x for x in names if names.count(x) > 1})

    refdes = [p["refdes"] for p in parts if p["refdes"]]
    dup_refdes = sorted({x for x in refdes if refdes.count(x) > 1})
    refdes_set = set(refdes)

    single = [n["name"] for n in nets if n["name"] and len(n["nodes"]) == 1]
    empty = [n["name"] for n in nets if not n["nodes"]]
    dangling = sorted({nd["refdes"] for n in nets for nd in n["nodes"]
                       if nd["refdes"] and nd["refdes"] not in refdes_set})
    no_prim = sorted(p["refdes"] for p in parts
                     if p["refdes"] and not p["primitive"])

    by_size = sorted(nets, key=lambda n: len(n["nodes"]), reverse=True)[:5]

    checks = []

    def add(cid, level, detail, items=None):
        checks.append({"id": cid, "level": level, "detail": detail,
                       "items": (items or [])[:20]})

    add("NET-EMPTY", "WARN" if empty else "INFO",
        f"{len(empty)} 个网络没有任何节点", empty)
    add("NET-SINGLE-NODE", "WARN" if single else "INFO",
        f"{len(single)} 个网络只有 1 个节点（单点网，通常是测试点/悬空）",
        single)
    add("NET-DUP-NAME", "ERROR" if dup_names else "INFO",
        f"{len(dup_names)} 个网络名重复", dup_names)
    add("PART-DUP-REFDES", "ERROR" if dup_refdes else "INFO",
        f"{len(dup_refdes)} 个位号重复", dup_refdes)
    add("PART-NO-PRIMITIVE", "ERROR" if no_prim else "INFO",
        f"{len(no_prim)} 个元件没有 primitive（无封装/无器件定义）", no_prim)
    add("NODE-UNKNOWN-REFDES", "WARN" if dangling else "INFO",
        f"{len(dangling)} 个网络节点引用未出现在元件表中的位号", dangling)

    no_value = sorted(p["refdes"] for p in parts
                      if p["refdes"] and not p.get("value"))
    if parts and len(no_value) == len(parts):
        add("BOM-VALUE-MISSING", "INFO",
            f"{len(no_value)}/{len(parts)} 个元件没有 VALUE：BOM/取值核对不可用"
            "（需要设计带 Value 属性，或提供 netlist.cfg）", no_value)

    return {
        "schema": "sch.netlist.summary.v1",
        "stats": {
            "nets": len(nets),
            "nodes": nodes_total,
            "parts": len(parts),
            "primitives": len(data.get("primitives", {})),
            "unique_part_values": len({p.get("value") for p in parts
                                       if p.get("value")}),
            "unique_footprints": len({p.get("jedec_type") for p in parts
                                      if p.get("jedec_type")}),
        },
        "largest_nets": [{"name": n["name"], "nodes": len(n["nodes"])}
                         for n in by_size],
        "checks": checks,
        "verdict": ("ERROR" if any(c["level"] == "ERROR" for c in checks)
                    else ("WARN" if any(c["level"] == "WARN" for c in checks)
                          else "PASS")),
    }
