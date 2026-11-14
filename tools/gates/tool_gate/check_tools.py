"""工具门禁：只读校验工具登记表与判型表（STANDALONE，零第三方依赖）。

借鉴 HDRT100 的 tool_registry.schema.json + tool_governance 思路，但不依赖 jsonschema：
按 schema 文件里的 required/enum/pattern 做最小校验，并补三项交叉检查：
  1. 登记 id 唯一、depends_on 指向已登记 id；
  2. 每个 id 在判型表中有且仅有一行，反之亦然；
  3. 入口、文件、验证与交接证据路径真实存在；*_workflow.py 必须是 WORKFLOW。

用法：python check_tools.py [--repo <根>] [--json]
退出码：0 PASS / 1 FAIL / 2 环境错误。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
FORMS = {"WORKFLOW", "STEP", "STANDALONE", "LIBRARY"}
LIFECYCLES = {"UNASSESSED", "EXPERIMENTAL", "SUPPORTED", "DEPRECATED", "ARCHIVED"}
OPERATIONS = {"UNASSESSED", "OFFLINE", "DEVICE_READ", "DEVICE_CONFIGURE",
              "DEVICE_PROGRAM", "MIXED"}
ROLES = {"entrypoint", "module", "compatibility_wrapper", "test_runner",
         "resource", "documentation"}
ID_RE = re.compile(r"^TOOL-[A-Z0-9]+(?:-[A-Z0-9]+)*$")
PROJECTS = ("out/gov/tool-gate", "out/gov/doc-gate", "out/gov/gates")


def rel(repo: str, path: str) -> str:
    return os.path.relpath(path, repo).replace("\\", "/")


def exists(repo: str, path: str) -> bool:
    return os.path.exists(os.path.join(repo, path))


def check_registry(repo: str, items: list[dict]) -> tuple[list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []
    ids: set[str] = set()

    for tool in items:
        tid = tool.get("id", "<missing>")
        for key in ("id", "purpose", "domain", "owner", "lifecycle", "operation",
                    "entrypoints", "files", "depends_on",
                    "external_dependencies", "dependency_review", "aliases",
                    "validation", "handoff_evidence", "notes"):
            if key not in tool:
                fails.append(f"{tid}: 缺少字段 {key}")
        if not ID_RE.match(str(tid)):
            fails.append(f"{tid}: id 不符合 TOOL-<NAME> 规则")
        if tid in ids:
            fails.append(f"{tid}: id 重复")
        ids.add(tid)
        if tool.get("lifecycle") not in LIFECYCLES:
            fails.append(f"{tid}: lifecycle={tool.get('lifecycle')} 不在枚举内")
        if tool.get("operation") not in OPERATIONS:
            fails.append(f"{tid}: operation={tool.get('operation')} 不在枚举内")
        if tool.get("dependency_review") not in {"PENDING", "COMPLETE"}:
            fails.append(f"{tid}: dependency_review 必须是 PENDING/COMPLETE")

        for f in tool.get("files", []):
            if not isinstance(f, dict) or "path" not in f or "role" not in f:
                fails.append(f"{tid}: files 项必须含 path/role")
                continue
            if f["role"] not in ROLES:
                fails.append(f"{tid}: files role={f['role']} 不在枚举内")
            if not exists(repo, f["path"]):
                fails.append(f"{tid}: files 路径不存在 {f['path']}")

        for ep in tool.get("entrypoints", []):
            if not exists(repo, ep):
                fails.append(f"{tid}: entrypoint 不存在 {ep}")

        for val in tool.get("validation", []):
            if not exists(repo, val):
                fails.append(f"{tid}: validation 路径不存在 {val}")

        ev = tool.get("handoff_evidence")
        if ev is not None and not exists(repo, ev):
            fails.append(f"{tid}: handoff_evidence 不存在 {ev}")

    for tool in items:
        tid = tool.get("id")
        for dep in tool.get("depends_on", []):
            if dep not in ids:
                fails.append(f"{tid}: depends_on 指向未登记工具 {dep}")
    return fails, warns


def check_triage(repo: str, registry: list[dict], triage: list[dict]) -> list[str]:
    fails: list[str] = []
    seen: dict[str, int] = {}
    reg_ids = {t.get("id") for t in registry}

    for row in triage:
        tid = row.get("tool", "<missing>")
        seen[tid] = seen.get(tid, 0) + 1
        form = row.get("form")
        if form not in FORMS:
            fails.append(f"{tid}: form={form} 不在 {sorted(FORMS)}")
        if tid not in reg_ids:
            fails.append(f"{tid}: 判型表有、登记表没有")
        if not row.get("reason"):
            fails.append(f"{tid}: 判型缺 reason")
        entry = row.get("entry")
        if entry and not exists(repo, entry):
            fails.append(f"{tid}: 判型 entry 不存在 {entry}")
        if form == "WORKFLOW":
            for key in ("evidence_root", "resume", "reason"):
                if not row.get(key):
                    fails.append(f"{tid}: WORKFLOW 必须声明 {key}")
        if entry and entry.endswith("_workflow.py") and form != "WORKFLOW":
            fails.append(f"{tid}: *_workflow.py 入口必须是 WORKFLOW")

    for tid, count in seen.items():
        if count > 1:
            fails.append(f"{tid}: 判型行重复 {count} 次")
    for tid in sorted(reg_ids - set(seen)):
        fails.append(f"{tid}: 已登记但未判型")
    return fails


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="工具登记与判型门禁")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    reg_path = os.path.join(repo, "tools", "tool_registry.json")
    tri_path = os.path.join(repo, "tools", "tool_workflow_triage.json")
    schema_path = os.path.join(repo, "tools", "tool_registry.schema.json")

    for p in (reg_path, tri_path, schema_path):
        if not os.path.exists(p):
            print(f"[ERROR] missing {rel(repo, p)}", file=sys.stderr)
            return 2

    with open(reg_path, encoding="utf-8") as f:
        registry = json.load(f)
    with open(tri_path, encoding="utf-8") as f:
        triage = json.load(f)

    fails: list[str] = []
    if registry.get("schema_version") != 1:
        fails.append("registry: schema_version 必须为 1")
    tools = registry.get("tools")
    if not isinstance(tools, list) or not tools:
        fails.append("registry: tools 必须是非空数组")
        tools = []

    reg_fails, warns = check_registry(repo, tools)
    fails += reg_fails
    fails += check_triage(repo, tools, triage.get("entries", []))

    summary = {"tools": len(tools), "triage": len(triage.get("entries", [])),
               "fail": len(fails), "verdict": "FAIL" if fails else "PASS"}
    if args.json:
        print(json.dumps({"summary": summary, "failures": fails},
                         ensure_ascii=False))
    else:
        for msg in fails:
            print(f"[FAIL] {msg}")
        for msg in warns:
            print(f"[WARN] {msg}")
        print(f"SUMMARY tools={summary['tools']} triage={summary['triage']} "
              f"FAIL={summary['fail']} verdict={summary['verdict']}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
