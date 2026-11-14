"""生成/更新归档清单（docs/gov/ARCHIVE_MANIFEST.json）。

默认纳入：
  - input/projects/**（输入快照，protected）
  - docs/CONTRACTS_REGISTRY.md（契约，protected）
  - AGENTS.md（项目章程，protected）
跳过工具衍生物（*.lck/*.jrl/*.log/*.bak/*.tmp）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os

MANIFEST = os.path.join("docs", "gov", "ARCHIVE_MANIFEST.json")
SKIP_EXT = {".lck", ".dsnlck", ".jrl", ".log", ".bak", ".tmp", ".swp"}
DEFAULT_ROOTS = ["input/projects", "docs/CONTRACTS_REGISTRY.md", "AGENTS.md"]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--root", action="append", default=[])
    ap.add_argument("--refresh", action="append", default=[],
                    help="显式刷新已有条目的哈希（改受保护文件前必须先归档旧版）")
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    roots = args.root or DEFAULT_ROOTS
    mp = os.path.join(repo, MANIFEST)
    data = {"schema": "gov.archive-manifest.v1",
            "note": "只归档不删除：清单内文件消失即 FAIL；内容变化按 protected 判级",
            "entries": {}}
    if os.path.exists(mp):
        data = json.load(open(mp, encoding="utf-8"))

    for rel in args.refresh:
        full = os.path.join(repo, rel.replace("/", os.sep))
        if os.path.exists(full) and rel in data["entries"]:
            data["entries"][rel]["sha256"] = sha256(full)
            print(f"refreshed {rel}")
    added = 0
    for root in roots:
        base = os.path.join(repo, root)
        if os.path.isfile(base):
            files = [base]
        else:
            files = []
            for dirpath, _, names in os.walk(base):
                for n in names:
                    if os.path.splitext(n)[1].lower() in SKIP_EXT:
                        continue
                    files.append(os.path.join(dirpath, n))
        for f in files:
            rel = os.path.relpath(f, repo).replace("\\", "/")
            if rel in data["entries"]:
                continue
            data["entries"][rel] = {"sha256": sha256(f),
                                    "protected": rel.startswith("input/") or rel == "AGENTS.md"
                                                 or "CONTRACTS_REGISTRY" in rel}
            added += 1
    os.makedirs(os.path.dirname(mp), exist_ok=True)
    json.dump(data, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"manifest entries={len(data['entries'])} added={added} -> {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
