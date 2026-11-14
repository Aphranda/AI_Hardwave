"""文档门禁：只读检查 docs/ 的元数据、命名、索引覆盖与相对链接（STANDALONE）。

设计约束（规范 §2.11 / §4.5）：
- 只读，永不修改被检查文件；
- 不导入、不执行被检查的工具；
- 零第三方依赖，离线可跑；
- 全量检查目标 ≤ 5 秒；
- 每条错误给出文件、字段、期望与实际。

用法：
  python check_docs.py [--repo <仓库根>] [--json]

退出码：0 通过（可含 WARN）；1 有 FAIL；2 用法/环境错误。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

METADATA_ORDER = ["Status", "Domain", "Canonical", "Related", "Last updated"]
STATUS_ENUM = {"Draft", "Active", "Frozen", "Deprecated"}
TYPE_WHITELIST = {
    "ARCHITECTURE", "DESIGN", "PLAN", "TODO", "TASK_PROGRESS", "CHECKLIST",
    "PLAYBOOK", "CONSTRAINTS", "ANALYSIS", "INDEX", "REGISTRY",
}
FILENAME_RE = re.compile(
    r"^(?P<domain>[A-Z][A-Z0-9]*)_(?:(?P<subject>(?:[A-Z0-9]+_)*?))?"
    r"(?P<type>" + "|".join(sorted(TYPE_WHITELIST, key=len, reverse=True)) +
    r")\.md$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK_RE = re.compile(r"\[(?P<text>[^\]]*)\]\((?P<target>[^)\s]+)\)")
# 允许的非规范命名文件（入口/索引/登记表）
NAME_EXEMPT = {"README.md", "CONTRACTS_REGISTRY.md", "AGENTS.md"}


class Report:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, code: str, path: str, detail: str) -> None:
        self.items.append({"level": level, "code": code, "path": path,
                           "detail": detail})

    def has_fail(self) -> bool:
        return any(i["level"] == "FAIL" for i in self.items)

    def counts(self) -> dict:
        out = {"FAIL": 0, "WARN": 0, "INFO": 0}
        for i in self.items:
            out[i["level"]] += 1
        return out


def repo_rel(path: str, repo: str) -> str:
    return os.path.relpath(path, repo).replace("\\", "/")


def parse_metadata(text: str) -> dict:
    """标题后 7 行内的 5 个字段，顺序固定。"""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines[:5]):
        if line.startswith("# "):
            start = idx + 1
            break
    if start is None:
        return {"error": "找不到一级标题（# 标题）", "fields": {}}

    fields: dict[str, str] = {}
    order: list[str] = []
    for line in lines[start:start + 7]:
        stripped = line.strip()
        if not stripped:
            continue
        if ":" not in stripped:
            break
        key, value = stripped.split(":", 1)
        key = key.strip()
        if key not in METADATA_ORDER:
            continue
        order.append(key)
        fields[key] = value.strip()
    return {"fields": fields, "order": order}


def check_metadata(path: str, repo: str, report: Report) -> None:
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    meta = parse_metadata(text)
    rel = repo_rel(path, repo)
    if "error" in meta:
        report.add("FAIL", "METADATA-TITLE", rel, meta["error"])
        return
    fields = meta["fields"]
    if list(fields.keys()) != METADATA_ORDER:
        missing = [k for k in METADATA_ORDER if k not in fields]
        report.add("FAIL", "METADATA-ORDER", rel,
                   f"字段缺失或顺序错误：期望 {METADATA_ORDER}，实际 "
                   f"{list(fields.keys())}，缺 {missing}")
        return
    if fields["Status"] not in STATUS_ENUM:
        report.add("FAIL", "METADATA-STATUS", rel,
                   f"Status={fields['Status']} 不在 {sorted(STATUS_ENUM)}")
    canonical = fields["Canonical"].strip().strip("`").replace("\\", "/")
    if canonical != rel:
        report.add("FAIL", "METADATA-CANONICAL", rel,
                   f"Canonical={canonical} 应等于本文档路径 {rel}")
    if not DATE_RE.match(fields["Last updated"]):
        report.add("FAIL", "METADATA-DATE", rel,
                   f"Last updated={fields['Last updated']} 不是 YYYY-MM-DD")
    else:
        y, m, d = (int(x) for x in fields["Last updated"].split("-"))
        if not (1 <= m <= 12 and 1 <= d <= 31 and 2000 <= y <= 2100):
            report.add("FAIL", "METADATA-DATE", rel,
                       f"Last updated={fields['Last updated']} 不是合法日期")


def check_naming(path: str, repo: str, report: Report) -> None:
    name = os.path.basename(path)
    rel = repo_rel(path, repo)
    if name in NAME_EXEMPT:
        return
    m = FILENAME_RE.match(name)
    if not m:
        report.add("FAIL", "NAMING-FORM", rel,
                   "文件名不符合 <DOMAIN>_<SUBJECT>_<TYPE>.md")
        return
    if m.group("type") not in TYPE_WHITELIST:
        report.add("FAIL", "NAMING-TYPE", rel,
                   f"TYPE={m.group('type')} 不在白名单 {sorted(TYPE_WHITELIST)}")
    parent = os.path.basename(os.path.dirname(path))
    grand = os.path.basename(os.path.dirname(os.path.dirname(path)))
    if parent != m.group("domain").lower() and grand != m.group("domain").lower():
        report.add("WARN", "NAMING-DIR", rel,
                   f"域目录 {parent} 与 DOMAIN 前缀 {m.group('domain')} 不一致")


def check_index(docs: list[str], repo: str, report: Report) -> None:
    index = os.path.join(repo, "docs", "README.md")
    if not os.path.exists(index):
        report.add("FAIL", "INDEX-MISSING", "docs/README.md", "总索引不存在")
        return
    with open(index, encoding="utf-8", errors="replace") as f:
        text = f.read()
    for path in docs:
        rel = repo_rel(path, repo)
        if rel == "docs/README.md":
            continue
        if rel not in text and os.path.basename(path) not in text:
            report.add("FAIL", "INDEX-COVERAGE", rel, "未出现在 docs/README.md 索引中")


def check_links(docs: list[str], repo: str, report: Report) -> None:
    for path in docs:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        rel = repo_rel(path, repo)
        for m in LINK_RE.finditer(text):
            target = m.group("target")
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                report.add("FAIL", "LINK-BROKEN", rel,
                           f"链接 {target} 指向不存在的 {repo_rel(resolved, repo)}")


def collect_docs(repo: str) -> list[str]:
    root = os.path.join(repo, "docs")
    docs = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in files:
            if name.endswith(".md"):
                docs.append(os.path.join(base, name))
    return sorted(docs)


# --------------------------------------------------------------------------
# 借鉴 HDRT100 的追加检查：标题行、冲突标记、引用存在性、契约表、进度日志
# --------------------------------------------------------------------------
DOC_REF_RE = re.compile(r"docs[\\/][^\s`'\"<>)\]*]+?\.md")
CONTRACT_STATUS = {"pending", "active", "superseded", "violated", "deprecated"}
PROGRESS_LIMIT = 200 * 1024
ENTRY_RE = re.compile(r"^###\s+([A-Z][A-Z0-9]*)-(\d{8})-(\d{3})\s*[:：]")


def check_title_line(path: str, repo: str, report: Report) -> None:
    with open(path, encoding="utf-8", errors="replace") as f:
        first = f.readline()
    if not first.startswith("# "):
        report.add("FAIL", "TITLE-FIRST", repo_rel(path, repo),
                   "第一行必须是一级标题 '# 标题'")


def check_conflict_markers(path: str, repo: str, report: Report) -> None:
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    for marker in ("<<<<<<<", ">>>>>>>"):
        if marker in text:
            report.add("FAIL", "CONFLICT-MARKER", repo_rel(path, repo),
                       f"发现冲突标记 {marker}")


def check_doc_refs(docs: list[str], repo: str, report: Report) -> None:
    """文档里出现的 docs/...md 路径必须真实存在（含代码块与表格中的引用）。"""
    scan = list(docs)
    agents = os.path.join(repo, "AGENTS.md")
    if os.path.exists(agents):
        scan.append(agents)
    for path in scan:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        rel = repo_rel(path, repo)
        for m in DOC_REF_RE.finditer(text):
            ref = m.group(0).replace("\\", "/").rstrip("：:，,。.")
            if "*" in ref:
                continue
            target = os.path.join(repo, ref)
            if not os.path.exists(target):
                report.add("FAIL", "REF-MISSING", rel, f"引用了不存在的 {ref}")


def _cell_path(cell: str) -> str:
    """从表格单元格里取仓库相对路径：优先反引号内，其次按 : § 空白切分。"""
    cell = cell.strip()
    if "`" in cell:
        parts = cell.split("`")
        if len(parts) >= 3:
            return parts[1].strip()
    for sep in (":", "§", " ", "（"):
        if sep in cell:
            cell = cell.split(sep, 1)[0]
    return cell.strip().strip("`")


def check_contracts(repo: str, report: Report) -> None:
    path = os.path.join(repo, "docs", "CONTRACTS_REGISTRY.md")
    if not os.path.exists(path):
        report.add("FAIL", "CONTRACT-REGISTRY", "docs/CONTRACTS_REGISTRY.md",
                   "契约登记表不存在")
        return
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    ids: dict[str, int] = {}
    rows = 0
    for no, line in enumerate(lines, 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 9:
            continue
        cid = cells[0].strip("`")
        if not cid or cid.lower() in ("contract_id",) or set(cid) <= set("-: "):
            continue
        rows += 1
        ids[cid] = ids.get(cid, 0) + 1

        status = cells[8].strip("`").lower()
        if status not in CONTRACT_STATUS:
            report.add("FAIL", "CONTRACT-STATUS", "docs/CONTRACTS_REGISTRY.md",
                       f"第 {no} 行 {cid} 状态 {status} 不在 {sorted(CONTRACT_STATUS)}")

        clause_file = _cell_path(cells[4])
        if clause_file and not os.path.exists(os.path.join(repo, clause_file)):
            report.add("FAIL", "CONTRACT-CLAUSE", "docs/CONTRACTS_REGISTRY.md",
                       f"第 {no} 行 {cid} 的 clause_loc 文件不存在: {clause_file}")

        anchor_path = _cell_path(cells[5])
        if anchor_path and not os.path.exists(os.path.join(repo, anchor_path)):
            report.add("FAIL", "CONTRACT-ANCHOR", "docs/CONTRACTS_REGISTRY.md",
                       f"第 {no} 行 {cid} 的 code_anchor 不存在: {anchor_path}")

    for cid, count in ids.items():
        if count > 1:
            report.add("FAIL", "CONTRACT-DUP", "docs/CONTRACTS_REGISTRY.md",
                       f"contract_id 重复 {count} 次: {cid}")
    report.add("INFO", "CONTRACT-COUNT", "docs/CONTRACTS_REGISTRY.md",
               f"登记 {rows} 条契约")


def check_progress_logs(docs: list[str], repo: str, report: Report) -> None:
    """进展日志：≤200KB、有 checkpoint、条目按日期非递增。"""
    for path in docs:
        if not path.endswith("TASK_PROGRESS.md"):
            continue
        rel = repo_rel(path, repo)
        size = os.path.getsize(path)
        if size > PROGRESS_LIMIT:
            report.add("FAIL", "PROGRESS-SIZE", rel,
                       f"{size} B 超过 200KB，需归档最旧条目")
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        if not any(ln.strip() == "## 当前 checkpoint" for ln in lines):
            report.add("FAIL", "PROGRESS-CHECKPOINT", rel, "缺少 '## 当前 checkpoint'")
        dates = []
        for line in lines:
            m = ENTRY_RE.match(line)
            if m:
                dates.append(m.group(2))
        for prev, cur in zip(dates, dates[1:]):
            if cur > prev:
                report.add("FAIL", "PROGRESS-ORDER", rel,
                           f"条目未按日期倒排: {prev} -> {cur}")
                break


def check_tool_docs(repo: str, report: Report) -> int:
    """tools/**/*.md 也扫描：标题首行、冲突标记、相对链接可解析。"""
    root = os.path.join(repo, "tools")
    if not os.path.isdir(root):
        return 0
    n = 0
    for base, _dirs, files in os.walk(root):
        for name in files:
            if not name.lower().endswith(".md"):
                continue
            path = os.path.join(base, name)
            n += 1
            check_title_line(path, repo, report)
            check_conflict_markers(path, repo, report)
            check_links([path], repo, report)
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="docs/ 只读门禁")
    ap.add_argument("--repo", default=os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    docs_dir = os.path.join(repo, "docs")
    if not os.path.isdir(docs_dir):
        print(f"[ERROR] docs/ not found under {repo}", file=sys.stderr)
        return 2

    t0 = time.time()
    report = Report()
    docs = collect_docs(repo)
    for path in docs:
        check_title_line(path, repo, report)
        check_conflict_markers(path, repo, report)
        check_naming(path, repo, report)
        check_metadata(path, repo, report)
    check_index(docs, repo, report)
    check_links(docs, repo, report)
    check_doc_refs(docs, repo, report)
    tool_docs = check_tool_docs(repo, report)
    check_contracts(repo, report)
    check_progress_logs(docs, repo, report)
    elapsed = round(time.time() - t0, 2)

    counts = report.counts()
    summary = {"docs": len(docs), "tool_docs": tool_docs, "elapsed_s": elapsed,
               "counts": counts,
               "verdict": "FAIL" if report.has_fail() else "PASS"}

    if args.json:
        print(json.dumps({"summary": summary, "items": report.items},
                         ensure_ascii=False))
    else:
        for item in report.items:
            print(f"[{item['level']}] {item['code']} {item['path']}: {item['detail']}")
        print(f"SUMMARY docs={len(docs)} tool_docs={tool_docs} FAIL={counts['FAIL']} "
              f"WARN={counts['WARN']} INFO={counts['INFO']} "
              f"elapsed={elapsed}s verdict={summary['verdict']}")

    if elapsed > 10:
        print("[FAIL] 门禁耗时超过 10 秒，会被绕过", file=sys.stderr)
        return 1
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
