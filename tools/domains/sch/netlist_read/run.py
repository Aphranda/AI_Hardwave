"""独立工具：把 Cadence PST 网表读取成 JSON + 摘要（STANDALONE）。

输入：pstxnet.dat（必需）、pstxprt.dat（必需）、pstchip.dat（可选）。
输出：结构化 JSON、Markdown 摘要、stdout 摘要。

用法：
  python run.py --netlist <目录或 pstxnet.dat> [--out out.json] [--summary sum.md]

退出码：0 = 读取成功（含 WARN）；2 = 输入缺失；3 = 解析失败；4 = 结构检查 ERROR。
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


def resolve_netlist(target: str) -> str:
    target = os.path.abspath(target)
    if os.path.isdir(target):
        candidate = os.path.join(target, "pstxnet.dat")
        if not os.path.exists(candidate):
            raise FileNotFoundError(f"目录中没有 pstxnet.dat: {target}")
        return candidate
    if not os.path.exists(target):
        raise FileNotFoundError(f"网表文件不存在: {target}")
    return target


def render_summary(data: dict, summary: dict, netlist_path: str) -> str:
    st = summary["stats"]
    lines = [
        "# 网表读取摘要",
        "",
        f"- 来源：`{netlist_path}`",
        f"- 网络数：{st['nets']}",
        f"- 节点数（引脚连接）：{st['nodes']}",
        f"- 元件数：{st['parts']}",
        f"- primitive 数：{st['primitives']}",
        f"- 不同元件值：{st['unique_part_values']}",
        f"- 不同封装：{st['unique_footprints']}",
        f"- 结论：**{summary['verdict']}**",
        "",
        "## 最大网络（按节点数）",
        "",
        "| 网络 | 节点数 |",
        "|---|---:|",
    ]
    for item in summary["largest_nets"]:
        lines.append(f"| `{item['name']}` | {item['nodes']} |")

    lines += ["", "## 结构检查", "",
              "| 检查 | 级别 | 说明 | 样例 |", "|---|---|---|---|"]
    for chk in summary["checks"]:
        sample = ", ".join(f"`{x}`" for x in chk["items"][:5])
        lines.append(f"| {chk['id']} | {chk['level']} | {chk['detail']} | {sample} |")

    lines += ["", "## 源文件指纹", "", "| 角色 | 文件 | 大小 | sha256 |",
              "|---|---|---:|---|"]
    for role, src in data["sources"].items():
        lines.append(f"| {role} | `{src['path']}` | {src['size']} | "
                     f"`{src['sha256'][:16]}` |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="读取 Cadence PST 网表")
    ap.add_argument("--netlist", required=True, help="网表目录或 pstxnet.dat")
    ap.add_argument("--parts", help="pstxprt.dat 路径（默认同目录）")
    ap.add_argument("--chip", help="pstchip.dat 路径（默认同目录）")
    ap.add_argument("--out", help="JSON 输出路径")
    ap.add_argument("--summary", help="Markdown 摘要输出路径")
    args = ap.parse_args(argv)

    try:
        netlist_path = resolve_netlist(args.netlist)
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    base = os.path.dirname(netlist_path)
    parts_path = args.parts or os.path.join(base, "pstxprt.dat")
    if not os.path.exists(parts_path):
        print(f"[ERROR] 缺少 pstxprt.dat: {parts_path}", file=sys.stderr)
        return 2

    try:
        data = pst_netlist.load(netlist_path, parts_path, args.chip)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] 解析失败: {exc}", file=sys.stderr)
        return 3

    summary = pst_netlist.summarize(data)

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"data": data, "summary": summary}, f,
                      ensure_ascii=False, indent=1)

    text = render_summary(data, summary, netlist_path)
    if args.summary:
        os.makedirs(os.path.dirname(os.path.abspath(args.summary)), exist_ok=True)
        with open(args.summary, "w", encoding="utf-8") as f:
            f.write(text)

    st = summary["stats"]
    print(f"nets={st['nets']} nodes={st['nodes']} parts={st['parts']} "
          f"primitives={st['primitives']} verdict={summary['verdict']}")
    for chk in summary["checks"]:
        if chk["level"] != "INFO":
            print(f"  [{chk['level']}] {chk['id']}: {chk['detail']}")

    return 4 if summary["verdict"] == "ERROR" else 0


if __name__ == "__main__":
    raise SystemExit(main())
