"""从 HQDFM 报告 PDF 明细页恢复结构化条目。

做法：按列 x 区间（检查项/规则/值/坐标/数量/等级）+ y 聚类切行，避免 PDF 文本流的乱序。
已用 MTS-500_Report.pdf（15 页）验证：24/24 条恢复，名称/三档阈值/实测值/数量/等级/坐标齐全。
"""
from __future__ import annotations

import re

import pymupdf

COLS = [("name", 35, 96), ("rule", 96, 146), ("value", 146, 190),
        ("note", 190, 445), ("coord", 445, 515), ("count", 515, 545),
        ("level", 545, 600)]
HEAD = {"序号", "检查项", "规则", "分析", "值", "问题描述", "问题图片", "坐标", "数量", "等级"}
NUM = re.compile(r"\d+(?:\.\d+)?")
UNIT = re.compile(r"(mil|mm)")


def cell_of(word) -> str | None:
    xc = (word[0] + word[2]) / 2
    for key, lo, hi in COLS:
        if lo <= xc < hi:
            return key
    return None


def join(cells: list, key: str) -> str:
    ws = sorted(cells.get(key, []), key=lambda w: (w[1], w[0]))
    return "".join(w[4] for w in ws)


def split_name(full: str) -> tuple[str, str]:
    """'铜到板边_铜到板边' → ('铜到板边', '铜到板边')；'Chip焊盘_焊盘间距_Max[1206]' → 保留末段。"""
    parts = [p for p in full.split("_") if p]
    if len(parts) <= 1:
        return full, full
    return parts[0], "_".join(parts[1:])


def to_mm(value: float | None, unit: str | None) -> float | None:
    if value is None:
        return None
    return float(value) * 0.0254 if unit == "mil" else float(value)


def parse_report(pdf_path: str) -> tuple[list[dict], dict]:
    """返回 (items, meta)。items 字段：page/name/category/rule_text/rule_numbers/unit/
    value_text/value/value_mm/count/level/coord。"""
    doc = pymupdf.open(pdf_path)
    items, pages = [], []
    start = 3 if doc.page_count > 3 else 0
    for pno in range(start, doc.page_count):
        ws = [w for w in doc[pno].get_text("words")
              if w[1] > 30 and w[4] not in HEAD]
        if not ws:
            continue
        pages.append(pno + 1)
        ws.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
        blocks, cur, last = [], [], None
        for w in ws:
            yc = (w[1] + w[3]) / 2
            if last is not None and yc - last > 18:
                blocks.append(cur)
                cur = []
            cur.append(w)
            last = yc
        if cur:
            blocks.append(cur)
        for b in blocks:
            cells = {}
            for w in b:
                k = cell_of(w)
                if k:
                    cells.setdefault(k, []).append(w)
            if "level" not in cells:
                continue
            full = join(cells, "name")
            cat, name = split_name(full)
            rule = join(cells, "rule")
            val = join(cells, "value")
            unit_m = UNIT.search(rule) or UNIT.search(val)
            unit = unit_m.group(1) if unit_m else None
            nums = [float(x) for x in NUM.findall(rule)]
            vnums = NUM.findall(val)
            value = float(vnums[0]) if vnums else None
            items.append({
                "page": pno + 1, "name": name, "category": cat, "full_name": full,
                "rule_text": rule, "rule_numbers": nums, "unit": unit,
                "value_text": val, "value": value, "value_mm": to_mm(value, unit),
                "count": join(cells, "count"), "level": join(cells, "level"),
                "coord": join(cells, "coord"),
            })
    meta = {"source": pdf_path, "pages_scanned": pages,
            "items": len(items),
            "with_value": sum(1 for it in items if it["value"] is not None),
            "with_thresholds": sum(1 for it in items if len(it["rule_numbers"]) == 3)}
    return items, meta
