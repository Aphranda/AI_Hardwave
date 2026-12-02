"""工作流 wf.sch.erc-power：电源网络是否被驱动（ERC-02）。

判据（启发式，可扩展规则表）：
  - 电源网络：网名含 VDD/VCC/3V3/1V8/2V5/VREF/VIN/AVDD/DVDD，或 `+3.3VD`/`+4.5V`/`USB_5V0` 这类带前缀命名，
    或节点引脚名为电源类；
  - 驱动源：引脚名形如 VOUT/OUT/SW/LX/PWR_OUT，或所在器件型号像稳压器（TPS/LM/ADP/LT/MIC/MAX/ISL/MP/SY）；
  - 无驱动源但含连接器（J*）节点 → PORT_DRIVEN（WARN，端口供电未建模）；
  - 既非驱动源、也无其它节点的电源网络 → UNDRIVEN（FAIL）；
  - 有节点但全部为负载（如仅电容 + 一个 IC 电源脚）→ LOAD_ONLY（WARN）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "common"))
import pst_netlist  # noqa: E402

WF_ID, WF_VERSION = "wf.sch.erc-power", 1
RAIL_NAME = re.compile(
    r"(^\+|VDD|VCC|3V3|3\.3V|5V0|1V8|1V2|2V5|VREF|AVDD|DVDD|PVDD|VCORE"
    r"|USB_5V0|VBUS|15V|4\.5V|_V\d|\bDCIN\b)",
    re.I)
PWR_PIN = re.compile(r"^(VDD|VCC|VDDIO|AVDD|DVDD|PVDD|VREF$|VREF\+|VIN|VBAT|VSYS|V\+)", re.I)
DRIVER_PIN = re.compile(r"^(VOUT|OUT|SW|LX|PH|PWR_OUT|VREG|VO)", re.I)
REG_PART = re.compile(r"(TPS|LM\d|ADP|LT\d|MIC\d|MAX\d|ISL|MP\d|SY\d|NCV|LDO|REG)", re.I)
CONNECTOR = re.compile(r"^(J|USB)\d", re.I)
GROUND_NAME = re.compile(r"^(A|D|P)?GND$", re.I)
AUTO_NAME = re.compile(r"^N\d+$", re.I)


def is_power_net(name: str, pins: list[dict]) -> bool:
    n = (name or "").strip()
    if not n or GROUND_NAME.match(n) or n.upper() == "NC":
        return False
    if RAIL_NAME.search(n):
        return True
    # 自动命名网（N####）只按网名判定，避免把稳压器 VIN 等中间节点算成电源网
    if AUTO_NAME.match(n):
        return False
    return any(PWR_PIN.match((p.get("pin_name") or ""))for p in pins)


def driver_of(node: dict, prim: str) -> str:
    pin_name = (node.get("pin_name") or "").upper()
    if DRIVER_PIN.match(pin_name):
        return f"引脚 {pin_name}"
    # 型号兜底仅用于拿不到引脚名的旧网表，避免把稳压器的 VIN 误判为驱动
    if not pin_name and REG_PART.search(prim or ""):
        return f"器件 {prim[:24]}"
    return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--project", default="")
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "sch", "erc-power"))
    args = ap.parse_args(argv)

    run = os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000)))
    os.makedirs(run, exist_ok=True)
    steps, rows = [], []
    counts = {"DRIVEN": 0, "UNDRIVEN": 0, "LOAD_ONLY": 0, "PORT_DRIVEN": 0}

    if not os.path.exists(args.netlist):
        steps.append({"id": "s1_precheck", "status": "FAIL"})
        verdict = "FAIL"
    else:
        steps.append({"id": "s1_precheck", "status": "DONE"})
        d = pst_netlist.load(args.netlist)
        prim = {p["refdes"].upper(): p.get("primitive", "") for p in d["parts"]}
        for net in d["nets"]:
            nodes = net["nodes"]
            if not is_power_net(net.get("name", ""), nodes):
                continue
            drv = ""
            for nd in nodes:
                drv = driver_of(nd, prim.get(nd["refdes"].upper(), ""))
                if drv:
                    break
            if drv:
                counts["DRIVEN"] += 1
                continue
            conn = [n for n in nodes if CONNECTOR.match(n["refdes"] or "")]
            if conn and len(nodes) > 1:
                counts["PORT_DRIVEN"] += 1
                kind = "PORT_DRIVEN"
                why = ("电源网络由连接器 %s 供电（端口未建模，需人工确认）"
                       % "、".join(sorted({n["refdes"] for n in conn})))
            elif len(nodes) <= 1:
                counts["UNDRIVEN"] += 1
                kind, why = "UNDRIVEN", "电源网络仅 1 个节点且无驱动源（孤立电源脚）"
            else:
                counts["LOAD_ONLY"] += 1
                kind, why = "LOAD_ONLY", f"电源网络 {len(nodes)} 个节点但均为负载（可能由电源端口/平面驱动）"
            rows.append({"net": net.get("name", ""), "kind": kind, "reason": why,
                         "nodes": [f"{n['refdes']}.{n['pin']}" for n in nodes[:8]]})
        steps.append({"id": "s2_check", "status": "DONE"})
        undriven = sum(1 for r in rows if r["kind"] == "UNDRIVEN")
        verdict = "FAIL" if undriven else ("WARN" if rows else "PASS")

    steps.append({"id": "s3_receipt", "status": "DONE"})
    receipt = {"schema": "wf.sch.erc-power.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION}, "run": run,
               "inputs": {"netlist": args.netlist, "project": args.project},
               "steps": steps, "counts": counts, "total": len(rows),
               "verdict": verdict, "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "unverified_scope": ["驱动源靠引脚名/型号启发式识别，未解析 pstchip 电气类型",
                                    "电源符号/端口不建模，可能漏判驱动"]}
    json.dump({"schema": "sch.erc.power.v1", "rows": rows},
              open(os.path.join(run, "findings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["# 电源网络驱动检查", "", f"- 网表：`{args.netlist}`",
             f"- 检查电源网：{sum(counts.values())}（DRIVEN {counts['DRIVEN']} / "
             f"PORT_DRIVEN {counts['PORT_DRIVEN']} / LOAD_ONLY {counts['LOAD_ONLY']} / "
             f"UNDRIVEN {counts['UNDRIVEN']}）",
             f"- verdict：{verdict}", "", "| 网络 | 节点 | 说明 |", "|---|---|---|"]
    for r in rows[:200]:
        lines.append(f"| {r['net'][:56]} | {', '.join(r['nodes'][:4])} | {r['reason'][:44]} |")
    open(os.path.join(run, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"verdict={verdict} power_nets={sum(counts.values())} counts={counts} run={run}")
    return 0 if verdict == "PASS" else 4


if __name__ == "__main__":
    raise SystemExit(main())
