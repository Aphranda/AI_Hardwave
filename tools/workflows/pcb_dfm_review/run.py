"""wf.pcb.dfm-review：把 HQDFM 的 brd 检查结果对齐到“HQDFM 规则阈值 + IPC-2221B”并出结论。

输入（二选一）：
  --items <json>  结构化 DFM 条目（本项目 dfm_items.json 或 {items:[{name,value_mm,level}]}）
  --report <pdf>  可选：HQDFM 报告 PDF；仅用于校验条目来源（解析明细仍以 --items 为准）
输出：<out-root>/<run-id>/{findings.json, report.md, receipt.json}

步骤：s1 读条目 → s2 规则匹配 → s3 判定 → s4 凭证。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WF_ID, WF_VERSION = "wf.pcb.dfm-review", 1
RULES_PATH = os.path.join(HERE, "hqdfm_rules.json")

# IPC-2221B + DFM 推荐值（mm）：min / rec；与 RULES/IPC2221B_DFM_设计规则.md 对齐
IPC = {
    "L1": ("内层走线-走线/焊盘", 0.127, 0.1524),
    "L2": ("内层铜皮-铜皮", 0.2032, 0.254),
    "L3": ("内层电源分割", 0.2032, 1.016),
    "L4": ("外层走线未涂覆", 0.15, 0.20),
    "L5": ("外层走线涂覆", 0.127, 0.1524),
    "L6": ("外层铜皮-铜皮", 0.20, 0.20),
    "L7": ("过孔环宽", 0.05, 0.10),
    "L8": ("孔到铜皮", 0.2032, 0.25),
    "L9": ("孔到孔", 0.25, 0.50),
    "L10": ("铜到板边", 0.50, 0.50),
    "L11": ("板边到孔", 0.50, 1.00),
}


def norm(s: str) -> str:
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def to_mm(value, unit: str):
    if value is None:
        return None
    if unit == "mil":
        return float(value) * 0.0254
    return float(value)


def load_rules(path=RULES_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def match_rule(name: str, rules: list[dict]) -> dict | None:
    n = norm(name)
    best = None
    for r in rules:
        rn = norm(r["name"])
        if rn and (rn in n or n in rn):
            if best is None or len(rn) > len(norm(best["name"])):
                best = r
    return best


def eval_item(item: dict, rule: dict | None) -> dict:
    """返回 HQDFM 等级与 IPC 判定。

    三档阈值的语义（由 MTS-500 报告实测反推并逐条核对）：
      min 类：< t0 → 危险；< t1 → 警告；否则通过。
      max 类：> t0 → 危险；== t0 或 > t1 → 警告；否则通过。
    """
    mm = item.get("measured_mm")
    if mm is None:
        mm = to_mm(item.get("value"), item.get("unit", "mm"))
    out = {"hqdfm_level": "人工复核", "hqdfm_limit_mm": None,
           "ipc_id": None, "ipc_verdict": "—", "ipc_value": None}
    if rule is None:
        out["hqdfm_level"] = "未匹配"
        return out
    if rule["kind"] in ("info", "none") or not rule.get("thresholds"):
        return out
    unit = rule.get("unit") or "mm"
    th = [to_mm(t, unit) for t in rule["thresholds"]]
    if mm is None:
        out["hqdfm_level"] = "缺实测值"
        return out
    out["hqdfm_limit_mm"] = round(th[0], 4)
    if rule["kind"] == "min":
        if mm < th[0] - 1e-9:
            out["hqdfm_level"] = "危险"
        elif mm < th[1] - 1e-9:
            out["hqdfm_level"] = "警告"
        else:
            out["hqdfm_level"] = "通过"
    else:  # max
        if mm > th[0] + 1e-9:
            out["hqdfm_level"] = "危险"
        elif abs(mm - th[0]) <= 1e-9 or mm > th[1] + 1e-9:
            out["hqdfm_level"] = "警告"
        else:
            out["hqdfm_level"] = "通过"
    if rule.get("ipc"):
        rid = rule["ipc"]
        _, vmin, vrec = IPC[rid]
        out["ipc_id"] = rid
        out["ipc_value"] = "%s min %.4f / rec %.4f" % (IPC[rid][0], vmin, vrec)
        if mm < vmin - 1e-9:
            out["ipc_verdict"] = "不符合"
        elif mm < vrec - 1e-9:
            out["ipc_verdict"] = "低于推荐"
        else:
            out["ipc_verdict"] = "符合"
    return out


def load_items(path: str) -> tuple[list[dict], str]:
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    src = doc.get("schema", "")
    items = doc.get("items", doc if isinstance(doc, list) else [])
    return items, src


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--items", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "pcb", "dfm-review"))
    args = ap.parse_args(argv)

    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000)))
    os.makedirs(run, exist_ok=True)
    steps = []
    src = ""
    items, meta = [], {}
    rules = {"rules": []}
    if args.items:
        if not os.path.exists(args.items):
            steps.append({"id": "s1_source", "status": "FAIL", "reason": "items 不存在"})
            items = []
        else:
            rules = load_rules()
            items, src = load_items(args.items)
            steps.append({"id": "s1_source", "status": "DONE", "mode": "items",
                          "count": len(items), "schema": src})
    elif args.report:
        if not os.path.exists(args.report):
            steps.append({"id": "s1_source", "status": "FAIL", "reason": "report 不存在"})
        else:
            import pdf_parse  # 同目录；延迟导入，items 模式不依赖 pymupdf
            rules = load_rules()
            parsed, meta = pdf_parse.parse_report(args.report)
            items = [{"id": "R-%02d" % (i + 1), "item": p["name"],
                      "measured_mm": p["value_mm"], "level": p["level"],
                      "count": p["count"], "page": p["page"], "coord": p["coord"],
                      "rule_text": p["rule_text"]}
                     for i, p in enumerate(parsed)]
            src = "hqdfm.pdf.parsed"
            steps.append({"id": "s1_source", "status": "DONE", "mode": "report",
                          "count": len(items), "parsed": meta})
    else:
        steps.append({"id": "s1_source", "status": "FAIL", "reason": "需要 --items 或 --report"})

    if items:
        rows = []
        for it in items:
            name = it.get("item") or it.get("name") or ""
            rule = match_rule(name, rules["rules"])
            res = eval_item(it, rule)
            rows.append({
                "id": it.get("id", ""), "item": name, "level": it.get("level", ""),
                "count": it.get("count", ""), "measured_mm": it.get("measured_mm"),
                "page": it.get("page"), "coord": it.get("coord", ""),
                "hqdfm_rule": rule["name"] if rule else None,
                "hqdfm_rule_id": rule["id"] if rule else None,
                **res,
            })
        steps.append({"id": "s2_match", "status": "DONE",
                      "matched": sum(1 for r in rows if r["hqdfm_rule"])})
        bad = [r for r in rows if r["hqdfm_level"] == "危险" or r["ipc_verdict"] == "不符合"]
        warn = any(r["hqdfm_level"] in ("警告", "人工复核", "未匹配") for r in rows)
        verdict = "FAIL" if bad else ("WARN" if warn else "PASS")
        steps.append({"id": "s3_eval", "status": "DONE", "fail": len(bad)})

        findings = {
            "schema": "pcb.dfm-review.v1",
            "source_items": os.path.abspath(args.items) if args.items else None,
            "source_report": os.path.abspath(args.report) if args.report else None,
            "parse_meta": meta or None,
            "source_schema": src,
            "report": os.path.abspath(args.report) if args.report else None,
            "hqdmf_rules": os.path.basename(RULES_PATH),
            "counts": {
                "items": len(rows),
                "hqdfm_danger": sum(1 for r in rows if r["hqdfm_level"] == "危险"),
                "hqdfm_warn": sum(1 for r in rows if r["hqdfm_level"] == "警告"),
                "ipc_fail": sum(1 for r in rows if r["ipc_verdict"] == "不符合"),
                "unmatched": sum(1 for r in rows if r["hqdfm_level"] in ("未匹配", "人工复核")),
            },
            "verdict": verdict,
            "rows": rows,
        }
        json.dump(findings, open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

        lines = ["# HQDFM 规则对齐（PCB/DFM）", "",
                 f"- 条目：`{args.items}`（schema `{src}`，{len(rows)} 条）",
                 f"- 规则：`{RULES_PATH}`（{len(rules['rules'])} 条）",
                 f"- 判定：{verdict}（HQDFM 危险 {findings['counts']['hqdfm_danger']} / 警告 {findings['counts']['hqdfm_warn']}，"
                 f"IPC 不符合 {findings['counts']['ipc_fail']}，人工复核 {findings['counts']['unmatched']}）",
                 "", "| ID | 检查项 | 实测 mm | HQDFM 规则 | HQDFM 等级 | IPC | IPC 判定 |",
                 "|---|---|---:|---|---|---|---|"]
        for r in rows:
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                r["id"], r["item"], r["measured_mm"], r["hqdfm_rule"] or "—",
                r["hqdfm_level"], r["ipc_id"] or "—", r["ipc_verdict"]))
        open(os.path.join(run, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

        receipt = {
            "schema": "wf.pcb.dfm-review.receipt.v1",
            "workflow": {"id": WF_ID, "version": WF_VERSION},
            "run": run, "steps": steps, "verdict": verdict,
            "inputs": {"items": os.path.abspath(args.items) if args.items else None,
                       "report": os.path.abspath(args.report) if args.report else None,
                       "parse_meta": meta or None},
            "outputs": {"findings": os.path.join(run, "findings.json"),
                        "report": os.path.join(run, "report.md")},
            "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        steps.append({"id": "s4_receipt", "status": "DONE"})
        print("verdict=%s items=%d review=%d run=%s" % (
            verdict, len(rows), findings["counts"]["unmatched"], run))
        return 0 if verdict != "FAIL" else 1
    json.dump({"schema": "wf.pcb.dfm-review.receipt.v1", "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "steps": steps, "verdict": verdict},
              open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("verdict=FAIL run=%s" % run)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
