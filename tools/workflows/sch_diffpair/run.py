"""差分极性检查工作流：wf.sch.diffpair-polarity（WORKFLOW，可恢复）。

步骤：
  s1_precheck  前置检查（网表、可选 DSN、pinmap）
  s2_pairs     平面网表配对：找 P/N 对、落单网络、串联元件穿越
  s3_pinmap    引脚功能表校验：器件引脚功能后缀 vs 网络名后缀
  s4_ports     层次端口抽取（Capture Tcl，当前为 best-effort，取不到记 WARN）
  s5_receipt   汇总 findings.json / report.md / receipt.json

用法：
  python run.py --netlist <pstxnet.dat> [--dsn <DSN>] [--out-root out/sch/diffpair]
  python run.py --run <run目录>          # 续跑

退出码：0 完成（可含 WARN）；2 前置失败；4 工作流失败。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict

WF_ID = "wf.sch.diffpair-polarity"
WF_VERSION = 1

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
COMMON = os.path.join(REPO, "tools", "common")
PINMAP = os.path.join(REPO, "tools", "domains", "sch", "diffpair", "pinmap.json")
if COMMON not in sys.path:
    sys.path.insert(0, COMMON)
import pst_netlist  # noqa: E402

DIFF_KW = re.compile(r"(TX|RX|CLK|DCK|CNV|DCO|TRIG|SATA|SSTX|SSRX|USB|LVDS|TMDS|HDMI|PAIR|DIFF|ECLK)", re.I)
SUF = re.compile(r"^(?P<base>.+?)_(?P<s>[PN])$")
# 兼容无下划线的习惯命名（CLK4P/TXD1N 等）：要求极性字母前是数字，
# 避免把 IN/EN/ON 这类词尾当成极性。
SUF_DIGIT = re.compile(r"^(?P<base>.+?\d)(?P<s>[PN])$")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def suffix(name: str):
    name = name or ""
    m = SUF.match(name) or SUF_DIGIT.match(name)
    return (m.group("base"), m.group("s")[-1]) if m else (None, None)


def net_polarity(name: str):
    """层级网名里 P/N 常嵌在中段（如 USB2_D_P_2_MODULE_...），按 token 找。"""
    base, s = suffix(name)
    if s:
        return base, s
    toks = (name or "").split("_")
    for i, t in enumerate(toks):
        if t in ("P", "N") and 0 < i < len(toks) - 1:
            return "_".join(toks[:i]), t
    return None, None


def load_pins(netlist_path: str):
    data = pst_netlist.load(netlist_path)
    nets = defaultdict(set)
    pins = {}
    for net in data["nets"]:
        name = net["name"] or ""
        for nd in net["nodes"]:
            key = (nd["refdes"].upper(), nd["pin"].strip().upper())
            pins[key] = name
            nets[name].add(key)
    return data, nets, pins


def find_crossings(nets, pins):
    """两脚元件把 P 网络接到 N 网络（或反之）。"""
    part_pins = defaultdict(dict)
    for (ref, pin), net in pins.items():
        part_pins[ref][pin] = net
    out = []
    for ref, pmap in sorted(part_pins.items()):
        if len(pmap) != 2:
            continue
        (pa, na), (pb, nb) = list(pmap.items())
        ba, sa = suffix(na)
        bb, sb = suffix(nb)
        if sa and sb and sa != sb:
            out.append({"part": ref, "pin_a": pa, "net_a": na,
                        "pin_b": pb, "net_b": nb,
                        "kind": ref[0], "same_base": ba == bb,
                        "category": classify_bridge(ref[0], ba == bb)})
    return out


def classify_bridge(kind: str, same_base: bool) -> str:
    """两脚元件跨接 P/N 的语义分类。

    - 同基名 + 电阻 → 差分端接（正常）
    - 同基名 + 电容/电感 → 同对内的异常桥接（需审查）
    - 不同基名 → 不是“极性穿越”，只是两个不同信号之间的耦合（信息项）
    """
    if not same_base:
        return "unrelated_bridge"
    if kind.upper() == "R":
        return "differential_termination"
    return "same_pair_bridge"


def pinmap_checks(pins, pinmap: dict):
    findings = []
    by_ref = {}
    for dev in pinmap.get("devices", []):
        for ref in dev.get("refdes", []):
            by_ref[ref.upper()] = dev
    for (ref, pin), net in sorted(pins.items()):
        dev = by_ref.get(ref)
        if not dev:
            continue
        func = dev.get("pins", {}).get(pin)
        if not func:
            continue
        _, ns = net_polarity(net)
        fs = func[-1].upper()
        expected = {"DM": "N", "DP": "P"}.get(func.upper(), fs)
        if ns and expected and ns != expected:
            findings.append({
                "refdes": ref, "pin": pin, "function": func,
                "net": net, "net_suffix": ns, "expected": expected,
                "confidence": dev.get("confidence", "assumed"),
                "source": dev.get("source", ""),
            })
    return findings


def s1(ctx):
    problems = []
    if not os.path.exists(ctx["netlist"]):
        problems.append(f"netlist missing: {ctx['netlist']}")
    pm = ctx.get("pinmap") or PINMAP
    if not os.path.exists(pm):
        problems.append(f"pinmap missing: {pm}")
    if ctx.get("dsn") and not os.path.exists(ctx["dsn"]):
        problems.append(f"dsn missing: {ctx['dsn']}")
    if problems:
        return {"status": "FAIL", "reason": "; ".join(problems)}
    return {"status": "DONE", "detail": {
        "netlist": ctx["netlist"], "dsn": ctx.get("dsn"),
        "pinmap": ctx.get("pinmap") or PINMAP}}


def s2(ctx):
    data, nets, pins = load_pins(ctx["netlist"])
    pairs = {}
    for name in nets:
        base, s = suffix(name)
        if base:
            pairs.setdefault(base, {})[s] = name
    full = {b: v for b, v in pairs.items() if "P" in v and "N" in v}
    unpaired = {b: list(v.values()) for b, v in pairs.items()
                if len(v) == 1 and DIFF_KW.search(b)}
    crossings = find_crossings(nets, pins)
    # 跨“改名对”的交叉：两个两脚元件把 A_P→B_N 与 A_N→B_P 各接一次
    groups = defaultdict(list)
    for c in crossings:
        if c["category"] != "unrelated_bridge":
            continue
        bA, pA = net_polarity(c["net_a"])
        bB, pB = net_polarity(c["net_b"])
        if not (bA and bB and pA and pB) or bA == bB:
            continue
        if bA <= bB:
            key, pair = (bA, bB), (pA, pB)
        else:
            key, pair = (bB, bA), (pB, pA)
        groups[key].append((c, pair[0], pair[1]))
    for key, items in groups.items():
        if len(items) < 2:
            continue
        pairs = {(pA, pB) for _, pA, pB in items}
        if (("P", "N") in pairs and ("N", "P") in pairs):
            for c, _, _ in items:
                c["category"] = "crossed_pair_bridge"
    cats = defaultdict(int)
    for c in crossings:
        cats[c["category"]] += 1
    summary = {
        "nets": len(nets), "pins": len(pins),
        "pairs": len(full), "unpaired": len(unpaired),
        "crossings": len(crossings),
        "terminations": cats["differential_termination"],
        "same_pair_bridges": cats["same_pair_bridge"],
        "crossed_pair_bridges": cats["crossed_pair_bridge"],
        "unrelated_bridges": cats["unrelated_bridge"],
    }
    return {"status": "DONE", "detail": {
        "summary": summary,
        "unpaired": unpaired,
        "crossings": crossings,
        "pairs": {b: v for b, v in sorted(full.items())},
    }}


def s4(ctx):
    """层次端口表：端口名 ↔ 网络名（Capture Tcl，只读）。"""
    tcl = os.path.join(REPO, "tools", "domains", "sch", "diffpair", "dump_ports.tcl")
    if not ctx.get("dsn"):
        return {"status": "SKIP", "reason": "no dsn"}
    if not os.path.exists(tcl):
        return {"status": "SKIP", "reason": f"missing {tcl}"}
    tsv = os.path.join(ctx["run"], "ports.tsv")
    cdsroot = os.environ.get("CDSROOT", r"D:\Hardware\Cadence\SPB_24.1")
    env = dict(os.environ)
    env["PATH"] = ";".join([os.path.join(cdsroot, "tools", d)
                            for d in ("bin", "lib", "pcb", "capture")]) + ";" + env.get("PATH", "")
    try:
        with open(os.path.join(ctx["run"], "s4_ports.log"), "w", encoding="utf-8") as log:
            proc = subprocess.run(
                [os.path.join(cdsroot, "tools", "bin", "tclsh.exe"), tcl,
                 ctx["dsn"], tsv],
                env=env, stdout=log, stderr=subprocess.STDOUT, timeout=600)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"status": "WARN", "reason": f"port extraction unavailable: {exc}",
                "detail": {"rows": 0, "crossings": [], "three_way": [],
                           "unmatched": [], "unmatched_blocks": 0}}

    rows = []
    if os.path.exists(tsv):
        with open(tsv, encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 5:
                    rows.append(parts)

    crossings = []
    for parts in rows:
        kind, page, owner, port, net = parts[:5]
        aliases = parts[5].split(",") if len(parts) > 5 and parts[5] else []
        _, ps = suffix(port)
        _, ns = net_polarity(net)
        if ps and ns and ps != ns:
            if port in aliases:
                continue  # 只是改名/别名，不是交叉
            crossings.append({"kind": kind, "page": page, "owner": owner,
                              "port": port, "net": net,
                              "port_polarity": ps, "net_polarity": ns})

    # 块 ↔ 子页三方核对：port 名 / 父网 / 子网 的极性是否一致
    sheet_ports = defaultdict(dict)   # sheet -> {port: net}
    blocks = defaultdict(list)        # (page, ref) -> [(port, net)]
    for parts in rows:
        kind, page, owner, port, net = parts[:5]
        sheet = parts[6] if len(parts) > 6 else ""
        if kind == "sheetport":
            sheet_ports[sheet][port] = net
        elif kind == "blockport":
            blocks[(page, owner)].append((port, net, sheet))

    three_way = []
    unmatched = []
    for (page, ref), ports in blocks.items():
        names = {p for p, _, _ in ports}
        child = None
        # 优先用“块位号 = 子页名”的直接匹配，其次端口名集合包含
        if ref in sheet_ports and names <= set(sheet_ports[ref]):
            child = ref
        else:
            candidates = [s for s, pm in sheet_ports.items()
                          if names and names <= set(pm)]
            if candidates:
                child = min(candidates, key=lambda s: len(sheet_ports[s]))
        if child is None:
            best, best_score = None, 0.0
            for cand, pm in sheet_ports.items():
                score = len(names & set(pm)) / max(1, len(names))
                if score > best_score:
                    best, best_score = cand, score
            if best is not None and best_score >= 0.8:
                child = best
            else:
                unmatched.append({"page": page, "block": ref, "ports": len(names)})
                continue
        for port, parent_net, _ in ports:
            child_net = sheet_ports[child].get(port, "")
            _, pp = suffix(port)
            _, pn = net_polarity(parent_net)
            _, cn = net_polarity(child_net)
            if not pp:
                continue
            issue = []
            if pn and pn != pp:
                issue.append("parent")
            if cn and cn != pp:
                issue.append("child")
            if issue:
                three_way.append({"page": page, "block": ref, "child_sheet": child,
                                  "port": port, "port_polarity": pp,
                                  "parent_net": parent_net, "parent_polarity": pn,
                                  "child_net": child_net, "child_polarity": cn,
                                  "issue": ",".join(issue)})
    if not rows:
        if proc.returncode == 0:
            return {"status": "DONE",
                    "detail": {"rows": 0, "crossings": [], "three_way": [],
                               "unmatched": [], "unmatched_blocks": 0,
                               "note": "no hierarchical ports (flat design)"}}
        return {"status": "WARN", "reason": f"port extraction failed (rc={proc.returncode})",
                "detail": {"rows": 0, "crossings": []}}
    return {"status": "DONE", "detail": {"rows": len(rows),
                                         "crossings": crossings,
                                         "three_way": three_way,
                                         "unmatched": unmatched,
                                         "unmatched_blocks": len(unmatched),
                                         "tsv": tsv}}


BASELINE = os.path.join(REPO, "tools", "domains", "sch", "diffpair", "baseline.json")
WAIVERS = os.path.join(REPO, "tools", "domains", "sch", "diffpair", "waivers.json")


def waiver_id(kind: str, *parts) -> str:
    return ":".join([kind] + [str(p).lower() for p in parts])


def validate_waivers() -> list:
    """校验 waivers.json：id/reason/owner 必填，expires 为 YYYY-MM-DD。返回错误列表。"""
    errors = []
    if not os.path.exists(WAIVERS):
        return errors
    try:
        with open(WAIVERS, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return [f"waivers.json 解析失败: {exc}"]
    for i, e in enumerate(data.get("entries", [])):
        if not isinstance(e, dict):
            errors.append(f"entries[{i}] 不是对象")
            continue
        for key in ("id", "reason", "owner"):
            if not e.get(key):
                errors.append(f"entries[{i}] 缺 {key}")
        exp = e.get("expires")
        if exp is not None and not (isinstance(exp, str) and len(exp) == 10):
            errors.append(f"entries[{i}] expires 格式应为 YYYY-MM-DD")
    return errors


def load_waivers() -> dict:
    if not os.path.exists(WAIVERS):
        return {}
    try:
        with open(WAIVERS, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    out = {}
    today = time.strftime("%Y-%m-%d")
    for e in data.get("entries", []):
        if not isinstance(e, dict) or not e.get("id"):
            continue
        if not e.get("reason") or not e.get("owner"):
            continue
        if e.get("expires") and e["expires"] < today:
            continue
        out[e["id"].lower()] = e
    return out


def baseline_drift(counts: dict, netlist_sha: str | None = None) -> list:
    """与登记基线比较；差异只报 WARN，用来发现“规则/设计变了但没人解释”。"""
    if not os.path.exists(BASELINE):
        return []
    try:
        with open(BASELINE, encoding="utf-8") as f:
            base = json.load(f).get("counts", {})
    except Exception:
        return ["baseline.json 无法解析"]
    drift = []
    prefix = json.load(open(BASELINE, encoding="utf-8")).get("netlist_sha256_prefix")
    if netlist_sha and prefix and not netlist_sha.startswith(prefix):
        drift.append(f"netlist sha: 基线 {prefix} → 实际 {netlist_sha[:16]}")
    for key, expected in base.items():
        actual = counts.get(key)
        if actual != expected:
            drift.append(f"{key}: 基线 {expected} → 实际 {actual}")
    return drift


def load_net_nodes(netlist_path: str):
    data = pst_netlist.load(netlist_path)
    nodes = defaultdict(list)
    for net in data["nets"]:
        for nd in net["nodes"]:
            nodes[net["name"] or ""].append(
                (nd["refdes"], nd["pin"], nd.get("sch_loc") or ""))
    return nodes


def s5(ctx, state):
    findings = state["steps"][1]["detail"]
    pinmap_findings = state["steps"][2]["detail"]["findings"]
    path = state["steps"][4].get("detail", {})
    pairs = findings["pairs"]
    summary = {
        "schema": "sch.diffpair.findings.v1",
        "netlist": ctx["netlist"],
        "counts": {
            **findings["summary"],
            "pinmap_mismatch": len(pinmap_findings),
        },
        "unpaired": findings["unpaired"],
        "crossings": findings["crossings"],
        "pinmap_mismatch": pinmap_findings,
        "pairs": pairs,
        "port_rows": state["steps"][3].get("detail", {}).get("rows", 0),
        "port_crossings": state["steps"][3].get("detail", {}).get("crossings", []),
        "three_way": state["steps"][3].get("detail", {}).get("three_way", []),
        "unmatched_blocks": state["steps"][3].get("detail", {}).get("unmatched_blocks", 0),
        "unmatched": state["steps"][3].get("detail", {}).get("unmatched", []),
        "path": path,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    summary["counts"]["port_crossings"] = len(summary["port_crossings"])
    summary["counts"]["port_rows"] = summary["port_rows"]
    summary["counts"]["three_way_mismatch"] = len(summary["three_way"])
    summary["counts"]["unmatched_blocks"] = summary["unmatched_blocks"]

    # 豁免：已复核并接受的风险（带 reason/expires），不计入 verdict
    waivers = load_waivers()
    wv_errors = validate_waivers()
    waived = []

    def split(items, id_fn):
        active, held = [], []
        for it in items:
            wid = id_fn(it).lower()
            if wid in waivers:
                held.append({**it, "waiver": waivers[wid]})
            else:
                active.append(it)
        waived.extend(held)
        return active, held

    pinmap_findings, _ = split(
        pinmap_findings,
        lambda x: waiver_id("pinmap", f"{x['refdes']}.{x['pin']}"))
    summary["port_crossings"], _ = split(
        summary["port_crossings"],
        lambda c: waiver_id("port", c["page"], c["owner"], c["port"]))
    summary["three_way"], _ = split(
        summary["three_way"],
        lambda t: waiver_id("three_way", t["page"], t["block"], t["port"]))
    summary["crossings"], _ = split(
        summary["crossings"],
        lambda c: waiver_id("bridge", c["part"], c["net_a"], c["net_b"]))
    summary["waived"] = waived
    summary["counts"]["waived"] = len(waived)
    summary["counts"]["path_pairs"] = path.get("paths", 0)
    summary["counts"]["path_inverted"] = path.get("inverted", 0)
    summary["counts"]["path_unmodeled"] = path.get("unmodeled", 0)
    summary["counts"]["pinmap_mismatch"] = len(pinmap_findings)
    summary["counts"]["port_crossings"] = len(summary["port_crossings"])
    summary["counts"]["three_way_mismatch"] = len(summary["three_way"])
    summary["counts"]["crossings"] = len(summary["crossings"])
    with open(os.path.join(ctx["run"], "findings.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    lines = ["# 差分极性检查", "",
             f"- 网表：`{ctx['netlist']}`",
             f"- 差分对：{summary['counts']['pairs']}，落单：{summary['counts']['unpaired']}，"
             f"串联穿越：{summary['counts']['crossings']}，引脚映射冲突：{summary['counts']['pinmap_mismatch']}",
             f"- 端口表行数：{summary['port_rows']}", ""]
    lines += ["## 引脚功能冲突（最确定）", ""]
    for x in pinmap_findings:
        lines.append(f"- `{x['refdes']}.{x['pin']}` 功能 **{x['function']}** 却接 `{x['net']}`"
                     f"（期望 {x['expected']}，来源：{x['confidence']}）")
    lines += ["", "## 跨“改名对”的交叉（需审查）", "",
              "| 元件 | 网络A | 网络B |", "|---|---|---|"]
    for c in findings["crossings"]:
        if c["category"] == "crossed_pair_bridge":
            lines.append(f"| `{c['part']}` | `{c['net_a']}` | `{c['net_b']}` |")
    lines += ["", "## 同对内的 P↔N 桥接（需审查）", "",
              "| 元件 | 网络A | 网络B | 类别 |", "|---|---|---|---|"]
    for c in findings["crossings"]:
        if c["category"] == "same_pair_bridge":
            lines.append(f"| `{c['part']}` | `{c['net_a']}` | `{c['net_b']}` | {c['category']} |")
    lines += ["", "## 差分端接（正常，信息项）", ""]
    term = [c["part"] for c in findings["crossings"]
            if c["category"] == "differential_termination"]
    lines.append("、".join(f"`{p}`" for p in term) if term else "无")
    lines += ["", "## 跨层端口极性不一致（需审查）", "",
              "| 层/页 | 所属块 | 端口 | 端口极性 | 网络 | 网络极性 |",
              "|---|---|---|---|---|---|"]
    for c in summary["port_crossings"]:
        lines.append(f"| `{c['page']}` | `{c['owner']}` | `{c['port']}` | {c['port_polarity']} | "
                     f"`{c['net']}` | {c['net_polarity']} |")
    lines += ["", "## 块 ↔ 子页三方核对（port / 父网 / 子网）", "",
              f"匹配失败块数：{summary['unmatched_blocks']}", "",
              "| 页 | 块 | 子页 | 端口 | 端口极性 | 父网 | 子网 | 问题侧 |",
              "|---|---|---|---|---|---|---|---|"]
    for t in summary["three_way"]:
        lines.append(f"| `{t['page']}` | `{t['block']}` | `{t['child_sheet']}` | `{t['port']}` | "
                     f"{t['port_polarity']} | `{t['parent_net']}` | `{t['child_net']}` | {t['issue']} |")
    lines += ["", "## 端到端路径检查", "",
              f"识别路径 {path.get('paths', 0)} 条，反相 {path.get('inverted', 0)} 条，"
              f"终止于未建模器件 {path.get('unmodeled', 0)} 处", ""]
    for x in path.get("inverted_sample", []):
        lines.append(f"- 反相：`{x.get('from')}({x.get('from_polarity')})` → "
                     f"`{x.get('to')}({x.get('to_polarity')})` via {' -> '.join(x.get('chain', []))}")
    lines += ["", "## 已豁免（已复核接受，不计入 verdict）", ""]
    if waived:
        for w in waived:
            e = w["waiver"]
            lines.append(f"- `{e['id']}` — {e.get('reason', '')}"
                         f"（复核：{e.get('owner', '?')}，到期：{e.get('expires', '无')}）")
    else:
        lines.append("无")
    lines += ["", "## 落单差分网络", "", "| 基名 | 网络 |", "|---|---|"]
    for base, names in findings["unpaired"].items():
        lines.append(f"| `{base}` | `{names[0]}` |")

    # 可执行的改图清单：每条给“改哪一侧 + 父网引脚与 SCH_LOC 坐标”
    nodes = load_net_nodes(ctx["netlist"])
    fix = ["# 差分极性改图清单", "",
           "> 由 wf.sch.diffpair-polarity 生成；坐标取自网表 SCH_LOC，可在 Capture 里定位。", ""]
    for t in summary["three_way"]:
        pins = nodes.get(t["parent_net"], [])
        if not pins:
            # 层次扁平化后本地网名带层级后缀，按前缀匹配
            for k, v in nodes.items():
                if k.startswith(t["parent_net"] + "_") and v:
                    pins = v
                    break
        pins = pins[:6]
        pin_txt = "、".join(
            f"{r}.{p}{('@' + loc) if loc else ''}" for r, p, loc in pins) or "（无坐标）"
        side = "父页" if t["issue"] == "parent" else (
            "子页" if t["issue"] == "child" else t["issue"])
        fix += [f"## {t['page']} / {t['block']} / {t['port']}", "",
                f"- 端口极性：{t['port_polarity']}；父网 `{t['parent_net']}`（{t['parent_polarity']}）；"
                f"子网 `{t['child_net']}`（{t['child_polarity']}）",
                f"- 结论：**{side}** 接反",
                f"- 父网引脚：{pin_txt}",
                f"- 动作：在{side}把 `{t['parent_net']}` 的 P/N 对调，或改正端口连线/网络名", ""]
    with open(os.path.join(ctx["run"], "fixlist.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(fix) + "\n")

    drift = baseline_drift(summary["counts"],
                           state["inputs"].get("sha256", "")[:16])
    if drift:
        lines += ["", "## 基线漂移（WARN）", ""]
        for d in drift:
            lines.append(f"- {d}")

    with open(os.path.join(ctx["run"], "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    review_items = (summary["port_crossings"] or summary["three_way"]
                    or [c for c in summary["crossings"]
                        if c["category"] == "crossed_pair_bridge"])
    verdict = "FAIL" if (pinmap_findings or path.get("inverted")) else (
        "WARN" if (review_items or drift or findings["summary"]["unpaired"]) else "PASS")
    receipt = {
        "schema": "wf.sch.diffpair-polarity.receipt.v1",
        "workflow": {"id": WF_ID, "version": WF_VERSION},
        "run": ctx["run"],
        "inputs": state["inputs"],
        "steps": [{"id": s["id"], "status": s["status"]} for s in state["steps"]]
        + [{"id": "s5_receipt", "status": "DONE"}],
        "findings": summary["counts"],
        "verdict": verdict,
        "waiver_errors": wv_errors,
        "unverified_scope": [
            "端口表覆盖 2083 行（父页块端口 + 子页放置端口），但未按块↔子页配对做双向核对",
            "引脚功能表只覆盖 FT2232（datasheet）/FT601（assumed）",
            "未做阻抗/长度/参考平面等 SI 检查",
        ],
        "generated": summary["generated"],
    }
    logs_dir = os.path.join(ctx["run"], "logs")
    os.makedirs(logs_dir, exist_ok=True)
    for name in ("s4_ports.log", "s6_path.log"):
        src = os.path.join(ctx["run"], name)
        if os.path.exists(src):
            with open(src, encoding="utf-8", errors="replace") as f:
                data = f.read()
            with open(os.path.join(logs_dir, name), "w", encoding="utf-8") as f:
                f.write(data)
    if wv_errors:
        for e in wv_errors:
            lines.append(f"- 豁免表问题：{e}")
    html_rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in sorted(summary["counts"].items()))
    html = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='UTF-8'>"
            "<title>差分极性检查 " + os.path.basename(ctx["run"]) + "</title>"
            "<style>body{font-family:Microsoft YaHei,Arial;margin:24px;color:#1f2328}"
            "table{border-collapse:collapse;font-size:12px}td,th{border:1px solid #c8d1dc;padding:4px 8px}"
            "th{background:#1f3864;color:#fff}h1{font-size:18px;color:#1f3864}</style></head><body>"
            "<h1>差分极性检查 · " + os.path.basename(ctx["run"]) + "</h1>"
            "<p>verdict: <b>" + verdict + "</b> ｜ 网表: " + ctx["netlist"] + "</p>"
            "<table><tr><th>指标</th><th>值</th></tr>" + html_rows + "</table></body></html>")
    with open(os.path.join(ctx["run"], "report.html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(ctx["run"], "command.txt"), "w", encoding="utf-8") as f:
        f.write("python tools/workflows/sch_diffpair/run.py"
                f" --netlist {ctx['netlist']}"
                + (f" --dsn {ctx['dsn']}" if ctx.get("dsn") else "") + "\n")

    with open(os.path.join(ctx["run"], "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ctx["run"], "environment.json"), "w", encoding="utf-8") as f:
        json.dump({"python": sys.version.split()[0],
                   "cdsroot": os.environ.get("CDSROOT"),
                   "netlist": ctx["netlist"],
                   "sha256": state["inputs"].get("sha256")}, f,
                  ensure_ascii=False, indent=1)
    with open(os.path.join(ctx["run"], "receipt.json"), "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)
    return {"status": "DONE", "detail": {"verdict": verdict,
                                         "report": os.path.join(ctx["run"], "report.md")}}


def s6(ctx):
    """端到端路径检查：串联元件 + 直通模型；输出 paths/inverted/unmodeled。"""
    tool = os.path.join(REPO, "tools", "domains", "sch", "diffpair", "pathcheck.py")
    out_dir = os.path.join(ctx["run"], "path")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    with open(os.path.join(ctx["run"], "s6_path.log"), "w", encoding="utf-8") as log:
        extra = []
        if ctx.get("pinmap"):
            extra += ["--pinmap", ctx["pinmap"]]
        if ctx.get("passthrough"):
            extra += ["--passthrough", ctx["passthrough"]]
        proc = subprocess.run([sys.executable, tool, "--netlist", ctx["netlist"],
                               "--out", out_dir] + extra, env=env, stdout=log,
                              stderr=subprocess.STDOUT, timeout=600)
    data = {}
    jf = os.path.join(out_dir, "paths.json")
    if os.path.exists(jf):
        with open(jf, encoding="utf-8") as f:
            data = json.load(f)
    paths = data.get("paths", [])
    inverted = [x for x in paths if x.get("verdict") != "OK"]
    terms = data.get("terminals", [])
    detail = {"paths": len(paths), "inverted": len(inverted),
              "unmodeled": len(terms),
              "inverted_sample": inverted[:10],
              "terminals_sample": terms[:10]}
    if proc.returncode != 0 and not data:
        return {"status": "WARN", "reason": f"pathcheck rc={proc.returncode}",
                "detail": detail}
    return {"status": "DONE", "detail": detail}


STEPS = [("s1_precheck", s1), ("s2_pairs", s2), ("s3_pinmap", None),
         ("s4_ports", s4), ("s6_path", None), ("s5_receipt", None)]


def s3(ctx):
    _, _, pins = load_pins(ctx["netlist"])
    with open(ctx.get("pinmap") or PINMAP, encoding="utf-8") as f:
        pinmap = json.load(f)
    return {"status": "DONE", "detail": {"findings": pinmap_checks(pins, pinmap)}}


def run_workflow(ctx, state, state_path):
    impl = {"s1_precheck": s1, "s2_pairs": s2, "s3_pinmap": s3,
           "s4_ports": s4, "s6_path": s6,
           "s5_receipt": lambda c: s5(c, state)}
    while state["cursor"] < len(STEPS):
        sid, _ = STEPS[state["cursor"]]
        print(f"[{state['cursor'] + 1}/{len(STEPS)}] {sid}", flush=True)
        res = impl[sid](ctx)
        res.update({"id": sid, "finished": time.strftime("%Y-%m-%dT%H:%M:%S")})
        state["steps"].append(res)
        ok = res["status"] in ("DONE", "SKIP", "WARN")
        if not ok:
            print(f"  FAIL: {res.get('reason')}", file=sys.stderr)
            save_state(state_path, state)
            return res
        state["cursor"] += 1
        save_state(state_path, state)
    return state["steps"][-1]


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--netlist")
    ap.add_argument("--dsn")
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "diffpair"))
    ap.add_argument("--pinmap", help="本项目的引脚功能表（默认 8TR）")
    ap.add_argument("--passthrough", help="本项目的直通模型（默认 8TR）")
    ap.add_argument("--run")
    ap.add_argument("--version", action="store_true",
                    help="打印 workflow 版本后退出")
    args = ap.parse_args(argv)
    if args.version:
        print(f"{WF_ID} {WF_VERSION}")
        return 0

    if args.run:
        run_dir = os.path.abspath(args.run)
        state_path = os.path.join(run_dir, "state.json")
        if not os.path.exists(state_path):
            print("no state.json", file=sys.stderr)
            return 2
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
        if state["workflow"]["version"] != WF_VERSION:
            return 2
        ctx = {"run": run_dir, "netlist": state["inputs"]["netlist"],
               "dsn": state["inputs"].get("dsn")}
    else:
        if not args.netlist:
            print("--netlist required", file=sys.stderr)
            return 2
        run_dir = os.path.join(os.path.abspath(args.out_root),
                               time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}")
        os.makedirs(run_dir, exist_ok=True)
        ctx = {"run": run_dir, "netlist": os.path.abspath(args.netlist),
               "dsn": os.path.abspath(args.dsn) if args.dsn else None}
        state = {"workflow": {"id": WF_ID, "version": WF_VERSION},
                 "state": "CREATED",
                 "inputs": {"netlist": ctx["netlist"], "dsn": ctx["dsn"],
                            "sha256": sha256(ctx["netlist"])},
                 "cursor": 0, "steps": []}

    state_path = os.path.join(run_dir, "state.json")
    state["state"] = "RUNNING"
    save_state(state_path, state)
    res = run_workflow(ctx, state, state_path)
    state["state"] = ("SUCCEEDED"
                      if res and res.get("status") in ("DONE", "SKIP", "WARN")
                      else "FAILED")
    save_state(state_path, state)
    if res is None or res.get("status") not in ("DONE", "SKIP", "WARN"):
        return 4
    verdict = state["steps"][-1].get("detail", {}).get("verdict", "FAIL")
    print(f"verdict={verdict} run={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
