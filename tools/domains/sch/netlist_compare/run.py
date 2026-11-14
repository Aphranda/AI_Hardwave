"""独立工具：比较两份 PST 网表的网络名与连接（STANDALONE，只读）。

用途：验证“导出的网表”与“参考网表/GUI 产物”是否一致，或后续做“原理图 ↔ PCB”比对。

用法：
  python run.py --ref <目录A> --cand <目录B> [--out diff.json] [--max-print 10]

退出码：0 完全一致；5 有差异；2 输入缺失。
"""

from __future__ import annotations

import argparse
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_COMMON = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "common"))
if _COMMON not in sys.path:
    sys.path.insert(0, _COMMON)

import pst_netlist  # noqa: E402


def resolve(target: str) -> str:
    target = os.path.abspath(target)
    if os.path.isdir(target):
        candidate = os.path.join(target, "pstxnet.dat")
        if not os.path.exists(candidate):
            raise FileNotFoundError(f"目录中没有 pstxnet.dat: {target}")
        return candidate
    return target


def netmap(netlist_path: str) -> dict[str, list[tuple[str, str]]]:
    data = pst_netlist.load(netlist_path)
    out: dict[str, list[tuple[str, str]]] = {}
    for net in data["nets"]:
        name = net["name"]
        if not name:
            continue
        key = name
        if key in out:
            key = f"{name}#dup{len(out)}"
        out[key] = sorted((nd["refdes"], nd["pin"]) for nd in net["nodes"])
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="比较两份 PST 网表")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--out")
    ap.add_argument("--max-print", type=int, default=10)
    args = ap.parse_args(argv)

    try:
        ref_path, cand_path = resolve(args.ref), resolve(args.cand)
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    a, b = netmap(ref_path), netmap(cand_path)
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    common = set(a) & set(b)
    diff = sorted(k for k in common if a[k] != b[k])

    result = {
        "schema": "sch.netlist.diff.v1",
        "ref": {"path": ref_path, "nets": len(a)},
        "cand": {"path": cand_path, "nets": len(b)},
        "only_in_ref": only_a,
        "only_in_cand": only_b,
        "connection_diffs": [
            {"net": k,
             "ref_nodes": len(a[k]), "cand_nodes": len(b[k]),
             "ref_sample": a[k][:5], "cand_sample": b[k][:5]}
            for k in diff
        ],
        "equal": not (only_a or only_b or diff),
    }

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)

    print(f"ref_nets={len(a)} cand_nets={len(b)} "
          f"only_ref={len(only_a)} only_cand={len(only_b)} "
          f"connection_diffs={len(diff)} equal={result['equal']}")
    for name in only_a[:args.max_print]:
        print(f"  ONLY_REF  {name}")
    for name in only_b[:args.max_print]:
        print(f"  ONLY_CAND {name}")
    for item in result["connection_diffs"][:args.max_print]:
        print(f"  DIFF      {item['net']} ref={item['ref_nodes']} "
              f"cand={item['cand_nodes']}")

    return 0 if result["equal"] else 5


if __name__ == "__main__":
    raise SystemExit(main())
