"""归档门禁：校验受保护文件“只归档、不删除、不回滚”。

manifest 记录 path + sha256；检查项：
  MISSING  → FAIL（文件被删除，且未在归档区留副本）
  CHANGED  → WARN（内容变化；若为受保护契约/证据则 FAIL）
  ARCHIVED → 删除后仍存在 out/archive/ 下的同名副本，记 INFO

用法：
  python check_archive.py --repo <repo>
  python make_manifest.py --repo <repo> --root input/projects   # 重建清单
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

MANIFEST = os.path.join("docs", "gov", "ARCHIVE_MANIFEST.json")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    mp = os.path.join(repo, MANIFEST)
    if not os.path.exists(mp):
        print("[INFO] 无归档清单，跳过（先运行 make_manifest.py）")
        return 0
    data = json.load(open(mp, encoding="utf-8"))
    entries = data.get("entries", {})
    fail = warn = 0
    def find_archived(name: str) -> str:
        root = os.path.join(repo, "out", "archive")
        for dirpath, _, names in os.walk(root):
            if name in names:
                return os.path.join(dirpath, name)
        return ""

    for rel, meta in sorted(entries.items()):
        p = os.path.join(repo, rel)
        if not os.path.exists(p):
            archive = os.path.join(repo, "out", "archive", rel)
            is_lock = rel.lower().endswith((".dsnlck", ".lck"))
            if os.path.exists(archive) or (is_lock and find_archived(os.path.basename(rel))):
                print(f"[INFO] ARCHIVED {rel}（归档副本存在）")
            else:
                print(f"[FAIL] MISSING {rel}（未归档即消失：违反“只归档不删除”）")
                fail += 1
            continue
        digest = sha256(p)
        if digest != meta.get("sha256"):
            level = "FAIL" if meta.get("protected") else "WARN"
            print(f"[{level}] CHANGED {rel}")
            fail += 1 if level == "FAIL" else 0
            warn += 1 if level == "WARN" else 0
    print(f"SUMMARY archive_gate={len(entries)} fail={fail} warn={warn}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
