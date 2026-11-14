"""同类比同类的统计层：按 primitive 分组建立稳健基线并给异常分数。

用法：
  python stats.py --build --metrics A.json --metrics B.json --out baseline.json
  python stats.py --baseline baseline.json --metrics new.json --out scored.json
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import statistics
import sys as _sys
_sys.path.insert(0, __import__("os").path.dirname(__file__))
import distances as dist

FEATS = ["lambda2", "clustering", "energy_per_part", "cluster_size_mean",
         "n_components", "deg_mean", "deg_var"]


def vec(v: dict) -> dict:
    f = v["features"]
    n = max(f.get("n_parts", 1), 1)
    return {"lambda2": f.get("lambda2", 0.0),
            "clustering": f.get("clustering", 0.0),
            "energy_per_part": f.get("spectral_energy", 0.0) / n,
            "cluster_size_mean": f.get("cluster_size_mean", 0.0),
            "n_components": f.get("n_components", 0),
            "deg_mean": f.get("deg_mean", 0.0),
            "deg_var": f.get("deg_var", 0.0)}


def build(files: list[str]) -> dict:
    groups = collections.defaultdict(list)
    for p in files:
        d = json.load(open(p, encoding="utf-8"))["chips"]
        for chip, v in d.items():
            groups[v.get("primitive", "?")].append(vec(v))
    out = {}
    for prim, rows in groups.items():
        st = {}
        for f in FEATS:
            xs = [r[f] for r in rows if isinstance(r[f], (int, float))]
            if len(xs) < 2:
                continue
            med = statistics.median(xs)
            mad = 1.4826 * statistics.median([abs(x - med) for x in xs])
            # MAD 下限：避免同族几乎相同时分母趋零造成“假异常”
            mad = max(mad, 0.02 * max(abs(med), 1.0))
            st[f] = {"median": med, "mad": mad, "n": len(xs)}
        out[prim] = {"n": len(rows), "features": st}
    return {"schema": "sch.review.stats-baseline.v1", "groups": out}


def score(metrics: dict, baseline: dict, min_group: int = 4, z_thr: float = 3.0) -> dict:
    chips = json.load(open(metrics, encoding="utf-8"))["chips"] if isinstance(metrics, str) else metrics["chips"]
    rows = []
    skip = {"J"}  # 连接器为直通件，拓扑随接线变化，不参与同族异常判定
    for chip, v in chips.items():
        if chip[0] in skip:
            rows.append({"chip": chip, "primitive": v.get("primitive", "?"),
                         "status": "excluded_class"})
            continue
        prim = v.get("primitive", "?")
        g = baseline["groups"].get(prim)
        if not g or g["n"] < min_group:
            rows.append({"chip": chip, "primitive": prim, "status": "low_sample",
                         "n": g["n"] if g else 0})
            continue
        x = vec(v)
        sc = {}
        for f, st in g["features"].items():
            if st["mad"] <= 1e-9:
                continue
            sc[f] = round((x[f] - st["median"]) / st["mad"], 2)
        zmax = max((abs(z) for z in sc.values()), default=0.0)
        rows.append({"chip": chip, "primitive": prim, "status": "scored",
                     "z_max": round(zmax, 2), "shift": zmax > z_thr,
                     "features": dict(sorted(sc.items(), key=lambda kv: -abs(kv[1])))})
    return {"schema": "sch.review.stats-scored.v1", "rows": rows,
            "counts": {"scored": sum(1 for r in rows if r["status"] == "scored"),
                       "shift": sum(1 for r in rows if r.get("shift")),
                       "low_sample": sum(1 for r in rows if r["status"] == "low_sample")}}


def pair(old_path: str, new_path: str, baseline: dict, z_thr: float = 3.0) -> dict:
    old = json.load(open(old_path, encoding="utf-8"))["chips"]
    new = json.load(open(new_path, encoding="utf-8"))["chips"]
    rows = []
    for chip, v in new.items():
        if chip not in old:
            rows.append({"chip": chip, "type": "CORE_ADDED"})
            continue
        g = baseline["groups"].get(v.get("primitive", "?"))
        if not g or g["n"] < 4:
            rows.append({"chip": chip, "type": "CHANGED", "status": "low_sample"})
            continue
        a, b = vec(old[chip]), vec(v)
        sc = {}
        for f, st in g["features"].items():
            if st["mad"] <= 1e-9:
                continue
            sc[f] = round((b[f] - a[f]) / st["mad"], 2)
        zmax = max((abs(z) for z in sc.values()), default=0.0)
        rows.append({"chip": chip, "type": "CHANGED", "z_max": round(zmax, 2),
                     "shift": zmax > z_thr,
                     "features": dict(sorted(sc.items(), key=lambda kv: -abs(kv[1])))})
    for chip in old:
        if chip not in new:
            rows.append({"chip": chip, "type": "CORE_REMOVED"})
    # 组级分布距离：同 primitive 的 cluster_size_mean / lambda2
    groups = collections.defaultdict(lambda: {"old": [], "new": []})
    for chip, v in new.items():
        if chip in old:
            g = groups[v.get("primitive", "?")]
            g["old"].append(old[chip]["features"].get("cluster_size_mean", 0.0))
            g["new"].append(v["features"].get("cluster_size_mean", 0.0))
    group_shift = []
    for prim, g in groups.items():
        if len(g["old"]) < 3:
            continue
        d = {"ks": dist.ks(g["old"], g["new"]),
             "wasserstein": dist.wasserstein(g["old"], g["new"]),
             "js": dist.js(g["old"], g["new"])}
        if d["ks"] > 0.5:
            group_shift.append({"primitive": prim, "n": len(g["old"]), **d})
    return {"schema": "sch.review.stats-paired.v1", "group_shift": group_shift, "rows": rows,
            "counts": {"changed": sum(1 for r in rows if r["type"] == "CHANGED"
                                                      and r.get("z_max", 0) > 0.5),
                       "shift": sum(1 for r in rows if r.get("shift")),
                       "group_shift": len(group_shift),
                       "added": sum(1 for r in rows if r["type"] == "CORE_ADDED"),
                       "removed": sum(1 for r in rows if r["type"] == "CORE_REMOVED")}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--metrics", action="append", default=[])
    ap.add_argument("--baseline")
    ap.add_argument("--pair", nargs=2, help="old_metrics new_metrics")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    if args.build:
        b = build(args.metrics)
        json.dump(b, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"groups={len(b['groups'])} -> {args.out}")
        return 0

    b = json.load(open(args.baseline, encoding="utf-8"))
    if args.pair:
        r = pair(args.pair[0], args.pair[1], b)
        json.dump(r, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps(r["counts"], ensure_ascii=False))
        for x in r["rows"]:
            if x.get("shift"):
                print(f"  SHIFT {x['chip']} z={x['z_max']} {list(x['features'].items())[:2]}")
        return 0
    s = score(args.metrics[0], b)
    json.dump(s, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(s["counts"], ensure_ascii=False))
    for r in s["rows"]:
        if r.get("shift"):
            print(f"  SHIFT {r['chip']} z={r['z_max']} {list(r['features'].items())[:2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
