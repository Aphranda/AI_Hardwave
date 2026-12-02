"""只读盘点输入资产目录：数量、体积、扩展名分布、关键产物与元数据指纹。

约束（AGENTS.md §3）：
  - 只读：不写被盘点目录；产物只写到 --out；
  - 默认只算 (rel, size, mtime_ns) 指纹；--hash 才做内容 sha256；
  - 缺失 root 返回 2，不产出半份 inventory。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time

SCHEMA = "input.inventory.v1"
KEY_EXTS = {
    "allegro_footprint": (".dra", ".psm"),
    "altium_library": (".intlib", ".pcblib", ".schlib"),
    "netlist": (".dat",),
    "gerber": (".gbr", ".art", ".ger"),
}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root: str, do_hash: bool) -> dict:
    files = []
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            path = os.path.join(base, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            st = os.stat(path)
            files.append({"rel": rel, "size": st.st_size, "mtime_ns": st.st_mtime_ns})
    by_ext: dict[str, int] = {}
    for f in files:
        ext = os.path.splitext(f["rel"])[1].lower()
        by_ext[ext] = by_ext.get(ext, 0) + 1
    keys = {}
    for key, exts in KEY_EXTS.items():
        keys[key] = sum(1 for f in files
                        if os.path.splitext(f["rel"])[1].lower() in exts)
    meta = "\n".join("%s|%d|%d" % (f["rel"], f["size"], f["mtime_ns"])
                     for f in sorted(files, key=lambda x: x["rel"]))
    out = {
        "path": os.path.abspath(root),
        "files": len(files),
        "bytes": sum(f["size"] for f in files),
        "empty_files": sum(1 for f in files if f["size"] == 0),
        "by_ext": dict(sorted(by_ext.items(), key=lambda kv: (-kv[1], kv[0]))),
        "key_artifacts": keys,
        "metadata_fingerprint": hashlib.sha256(meta.encode("utf-8")).hexdigest(),
    }
    if do_hash:
        out["content_hashes"] = {
            f["rel"]: sha256_file(os.path.join(root, f["rel"])) for f in files}
    return out


def render_summary(roots: list[dict], do_hash: bool) -> str:
    lines = ["# 输入盘点", "", f"- 生成：{time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"- 内容哈希：{'是' if do_hash else '否（仅元数据指纹）'}", ""]
    for r in roots:
        lines += [f"## {r['path']}", "",
                  "| 指标 | 值 |", "|---|---:|",
                  f"| 文件数 | {r['files']} |",
                  f"| 体积（B） | {r['bytes']} |",
                  f"| 空文件 | {r['empty_files']} |",
                  f"| Allegro 封装 | {r['key_artifacts']['allegro_footprint']} |",
                  f"| 元数据指纹 | `{r['metadata_fingerprint']}` |", ""]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="只读盘点输入资产目录")
    ap.add_argument("--root", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hash", action="store_true")
    args = ap.parse_args(argv)

    for root in args.root:
        if not os.path.isdir(root):
            print(f"[ERROR] root 不存在: {root}")
            return 2
    os.makedirs(args.out, exist_ok=True)
    roots = [scan(r, args.hash) for r in args.root]
    payload = {"schema": SCHEMA, "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "hash": bool(args.hash), "roots": roots}
    with open(os.path.join(args.out, "inventory.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write(render_summary(roots, args.hash))
    print("files=%d bytes=%d -> %s" % (
        sum(r["files"] for r in roots), sum(r["bytes"] for r in roots), args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
