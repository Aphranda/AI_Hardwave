"""上层判定：两份 metrics.json 的统计对比（z-score + 分布距离）。"""

from __future__ import annotations

import argparse
import json
import math
import os


def mad(xs):
    xs = sorted(xs)
    if not xs:
        return 0.0
    med = xs[len(xs) // 2]
    dev = sorted(abs(x - med) for x in xs)
    return 1.4826 * dev[len(dev) // 2]


FEATS = ["lambda2", "clustering", "spectral_energy", "deg_mean", "deg_var",
         "n_components", "cluster_size_mean", "cluster_size_var"]
TRANS = ["r_eff", "mix_time", "conductance"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="metrics 统计对比")
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    old = json.load(open(args.old, encoding="utf-8"))["chips"]
    new = json.load(open(args.new, encoding="utf-8"))["chips"]
    os.makedirs(args.out, exist_ok=True)

    # 参考分布：旧版全体芯片的每项特征
    ref = {f: [v["features"].get(f) for v in old.values()
               if isinstance(v["features"].get(f), (int, float))] for f in FEATS}
    ref_t = {t: [v["transport"].get(t) for v in old.values()
                 if isinstance(v["transport"].get(t), (int, float))] for t in TRANS}

    rows = []
    for chip, v in new.items():
        if chip not in old:
            rows.append({"chip": chip, "type": "CORE_ADDED", "score": None})
            continue
        o, n = old[chip], v
        scores, low = {}, False
        for f in FEATS:
            a, b = o["features"].get(f), n["features"].get(f)
            if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
                continue
            m = mad(ref[f]) if ref[f] else 0.0
            scale = m if m > 1e-9 else max(abs(a), 1.0)
            z = (b - a) / scale
            scores[f] = {"old": a, "new": b, "z": round(z, 2)}
            if m <= 1e-9:
                low = True
        for t in TRANS:
            a, b = o["transport"].get(t), n["transport"].get(t)
            if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
                continue
            m = mad(ref_t[t]) if ref_t[t] else 0.0
            scale = m if m > 1e-9 else max(abs(a), 1.0)
            scores[t] = {"old": a, "new": b, "z": round((b - a) / scale, 2)}
        zmax = max((abs(s["z"]) for s in scores.values()), default=0.0)
        rows.append({"chip": chip, "type": "CHANGED", "z_max": round(zmax, 2),
                     "shift": zmax > 3, "low_sample": low, "features": scores})
    for chip in old:
        if chip not in new:
            rows.append({"chip": chip, "type": "CORE_REMOVED", "score": None})

    out = {"schema": "sch.review.metrics-diff.v1",
           "counts": {"changed": sum(1 for r in rows if r["type"] == "CHANGED"),
                      "shift": sum(1 for r in rows if r.get("shift")),
                      "core_added": sum(1 for r in rows if r["type"] == "CORE_ADDED"),
                      "core_removed": sum(1 for r in rows if r["type"] == "CORE_REMOVED")},
           "rows": rows}
    json.dump(out, open(os.path.join(args.out, "metrics-diff.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(out["counts"], ensure_ascii=False), file=None)
    for r in rows:
        if r["type"] == "CHANGED":
            print(f"  {r['chip']}: z_max={r['z_max']} shift={r['shift']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
