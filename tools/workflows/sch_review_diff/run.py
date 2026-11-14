"""工作流 wf.sch.review-diff：两版核心拓扑簇对比（核心改动 / 设计修订）。

s1 前置 → s2 两侧拓扑（调用 domain）→ s3 簇级对比 → s4 凭证
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DOMAIN = os.path.join(REPO, "tools", "domains", "sch", "review_topology", "run.py")
WF_ID, WF_VERSION = "wf.sch.review-diff", 1
CORE_REMOVED = "CORE_REMOVED"
CORE_ADDED = "CORE_ADDED"


def topology(netlist: str, out: str, env: dict) -> dict:
    proc = subprocess.run([sys.executable, DOMAIN, "--netlist", netlist, "--out", out],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)
    if proc.returncode != 0:
        return {}
    p = os.path.join(out, "topology.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def key(c: dict) -> str:
    return f"{c['primary']}|{','.join(c['roles'])}"


def chip_signature(info: dict) -> tuple:
    """与 refdes 无关的芯片签名：primitive + 每簇（主角色、角色集、成员数）。"""
    cl = []
    for c in info.get("clusters", []):
        cl.append((c.get("primary", ""), tuple(sorted(c.get("roles", []))), len(c.get("members", []))))
    return (info.get("primitive", ""), tuple(sorted(cl)))


def remap(co: dict, cn: dict) -> tuple:
    """位号重映射：只在“单侧存在”的芯片里按签名配对，歧义不猜。"""
    only_old = {k: v for k, v in co.items() if k not in cn}
    only_new = {k: v for k, v in cn.items() if k not in co}
    by_sig_old, by_sig_new = collections.defaultdict(list), collections.defaultdict(list)
    for k, v in only_old.items():
        by_sig_old[chip_signature(v)].append(k)
    for k, v in only_new.items():
        by_sig_new[chip_signature(v)].append(k)

    mapping, rows = {}, []
    for sig, olds in by_sig_old.items():
        news = by_sig_new.get(sig, [])
        if len(olds) == 1 and len(news) == 1:
            mapping[news[0]] = olds[0]
            rows.append({"type": "RENUMBERED_PART", "chip": f"{olds[0]}→{news[0]}",
                         "old": olds[0], "new": news[0], "severity": "INFO",
                         "detail": "位号变化，拓扑签名一致"})
        elif len(olds) > 1 or len(news) > 1:
            for a, b in zip(olds, news):
                rows.append({"type": "AMBIGUOUS_PART", "chip": f"{a}↔{b}",
                             "old": a, "new": b, "severity": "WARN",
                             "detail": "签名相同多候选，需人工确认对应关系"})
    return mapping, rows


def compare(old: dict, new: dict) -> list:
    co = old.get("chips", {})
    cn = new.get("chips", {})
    mapping, remap_rows = remap(co, cn)
    if mapping:
        cn = {mapping.get(k, k): v for k, v in cn.items()}
    rows = list(remap_rows)
    for chip in sorted(set(co) | set(cn)):
        if chip not in cn:
            rows.append({"type": CORE_REMOVED, "chip": chip,
                         "detail": "核心器件在新版中不存在", "severity": "CORE_CHANGE"})
            continue
        if chip not in co:
            rows.append({"type": CORE_ADDED, "chip": chip,
                         "detail": "核心器件为新版新增", "severity": "CORE_CHANGE"})
            continue
        ko = collections.Counter(key(c) for c in co[chip]["clusters"])
        kn = collections.Counter(key(c) for c in cn[chip]["clusters"])
        for k in sorted(set(ko) | set(kn)):
            if ko[k] == kn[k]:
                continue
            typ = "CLUSTER_ADDED" if ko[k] == 0 else ("CLUSTER_REMOVED" if kn[k] == 0 else "CLUSTER_COUNT_CHANGED")
            rows.append({"type": typ, "chip": chip, "cluster": k,
                         "old": ko[k], "new": kn[k], "severity": "DESIGN_REVISION"})
    # 同一簇类型但规模变化（并联/串联元件数不同）
    for chip in sorted(set(co) & set(cn)):
        so = collections.Counter()
        sn = collections.Counter()
        for c in co[chip]["clusters"]:
            so[key(c)] += len(c["members"])
        for c in cn[chip]["clusters"]:
            sn[key(c)] += len(c["members"])
        for k in sorted(set(so) | set(sn)):
            if so[k] and sn[k] and so[k] != sn[k]:
                rows.append({"type": "CLUSTER_SIZE_CHANGED", "chip": chip, "cluster": k,
                             "old": so[k], "new": sn[k], "severity": "DESIGN_REVISION"})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="两版拓扑簇对比")
    ap.add_argument("--old", help="旧版 pstxnet.dat")
    ap.add_argument("--new", help="新版 pstxnet.dat")
    ap.add_argument("--old-topology", help="旧版 topology.json（基础件，优先）")
    ap.add_argument("--new-topology", help="新版 topology.json（基础件，优先）")
    ap.add_argument("--metrics-old", help="旧版 metrics.json（上层判定）")
    ap.add_argument("--metrics-new", help="新版 metrics.json（上层判定）")
    ap.add_argument("--stats-baseline", help="stats baseline（分组基线）")
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "review-diff"))
    args = ap.parse_args(argv)

    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    steps = []

    if args.old_topology or args.new_topology:
        ok = bool(args.old_topology and args.new_topology and
                  os.path.exists(args.old_topology) and os.path.exists(args.new_topology))
        steps.append({"id": "s1_precheck", "status": "DONE" if ok else "FAIL"})
        to = json.load(open(args.old_topology, encoding="utf-8")) if ok else {}
        tn = json.load(open(args.new_topology, encoding="utf-8")) if ok else {}
        steps.append({"id": "s2_topology", "status": "REUSED" if ok else "FAIL"})
        rows = compare(to, tn) if ok else []
        steps.append({"id": "s3_compare", "status": "DONE" if ok else "FAIL"})
        verdict = "PASS" if ok else "FAIL"
        inputs = {"old_topology": args.old_topology, "new_topology": args.new_topology}
    elif not (os.path.exists(args.old or "") and os.path.exists(args.new or "")):
        steps.append({"id": "s1_precheck", "status": "FAIL"})
        rows, verdict = [], "FAIL"
    else:
        inputs = {"old": args.old, "new": args.new}
        steps.append({"id": "s1_precheck", "status": "DONE"})
        to = topology(args.old, os.path.join(run, "old"), env)
        tn = topology(args.new, os.path.join(run, "new"), env)
        steps.append({"id": "s2_topology", "status": "DONE" if (to and tn) else "FAIL"})
        rows = compare(to, tn) if (to and tn) else []
        steps.append({"id": "s3_compare", "status": "DONE"})
        verdict = "PASS" if (to and tn) else "FAIL"

    counts = collections.Counter(r["severity"] for r in rows)
    renumbered = sum(1 for r in rows if r["type"] == "RENUMBERED_PART")
    steps.append({"id": "s4_receipt", "status": "DONE"})
    receipt = {"schema": "wf.sch.review-diff.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION}, "run": run,
               "inputs": inputs, "steps": steps,
               "counts": {"core_change": counts.get("CORE_CHANGE", 0),
                          "design_revision": counts.get("DESIGN_REVISION", 0)},
               "verdict": verdict, "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    upper = {}
    if args.metrics_old and args.metrics_new and args.stats_baseline:
        STATS = os.path.join(REPO, "tools", "domains", "sch", "review_topology", "stats.py")
        up = os.path.join(run, "upper.json")
        subprocess.run([sys.executable, STATS, "--baseline", args.stats_baseline,
                        "--pair", args.metrics_old, args.metrics_new, "--out", up],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
        if os.path.exists(up):
            upper = json.load(open(up, encoding="utf-8"))["counts"]
            receipt["counts"]["upper_shift"] = upper.get("shift", 0)
            receipt["counts"]["upper_changed"] = upper.get("changed", 0)
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"schema": "sch.review.diff.v1", "records": rows},
              open(os.path.join(run, "diff.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    lines = ["# 版本审图（拓扑簇对比）", "",
             f"- 旧：`{inputs}`",
             f"- 核心改动：{receipt['counts']['core_change']}，设计修订：{receipt['counts']['design_revision']}", ""]
    if rows:
        lines += ["| 分级 | 芯片 | 变化 | 明细 |", "|---|---|---|---|"]
        for r in rows[:80]:
            lines.append(f"| {r['severity']} | {r['chip']} | {r['type']} | "
                         f"{r.get('cluster', '')} 旧{r.get('old','-')}→新{r.get('new','-')} |")
    else:
        lines.append("未发现拓扑差异（两侧核心簇完全一致）。")
    if upper:
        lines += ["", "## 上层判定（同族统计）", "",
                  f"- 同族分布迁移组数：{upper.get('group_shift', 0)}",
                  f"- 单芯片显著偏离：{upper.get('shift', 0)}",
                  f"- 有变化的芯片：{upper.get('changed', 0)}"]
        up_rows = json.load(open(os.path.join(run, "upper.json"), encoding="utf-8")).get("rows", [])
        sh = [r for r in up_rows if r.get("shift")]
        if sh:
            lines += ["", "| 芯片 | z_max | 主要偏离特征 |", "|---|---|---|"]
            for r in sh[:10]:
                lines.append(f"| {r['chip']} | {r['z_max']} | {list(r.get('features', {}).items())[:2]} |")
    open(os.path.join(run, "diff.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"verdict={verdict} core_change={receipt['counts']['core_change']} "
          f"design_revision={receipt['counts']['design_revision']} "
          f"upper_shift={receipt['counts'].get('upper_shift', '-')} run={run}")
    return 0 if verdict == "PASS" else 4


if __name__ == "__main__":
    raise SystemExit(main())
