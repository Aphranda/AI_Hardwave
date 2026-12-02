"""wf.pcb.spacing-probe：从 .brd 副本抽取两层/两网络的铜皮多边形，算最小间距。

做法（无需改约束、无需 GUI）：
  1. 复制 .brd 到 <run>/；
  2. 生成 Skill 脚本：按 layer + net 导出 shape 多边形顶点到 verts.txt；
  3. `allegro -p . -expert -nographic -s load.scr <copy>` 执行；
  4. Python 计算两个网络所有 shape 两两之间的最小线段距离与最近点；
  5. 可选 --netlist：join 网表，列出两网络的引脚/器件。
输出：<run>/{verts.txt, findings.json, receipt.json}。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "common"))
WF_ID, WF_VERSION = "wf.pcb.spacing-probe", 1
DEFAULT_CDSROOT = os.environ.get("CDSROOT") or r"D:\Hardware\Cadence\SPB_24.1"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_verts(path: str) -> dict:
    """解析 verts.txt：NET <name> / SHAPE <name> / 顶点行 / END，返回 {net: [[(x,y)...], ...]}。"""
    sec, cur_net, cur_shape = {}, None, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            t = line.strip()
            if not t:
                continue
            if t.startswith("NET "):
                cur_net = t[4:].strip()
                sec.setdefault(cur_net, [])
            elif t.startswith("SHAPE "):
                cur_net = t[6:].strip()
                cur_shape = []
                sec.setdefault(cur_net, []).append(cur_shape)
            elif t == "END":
                cur_shape = None
            elif cur_net is not None and cur_shape is not None:
                parts = t.split()
                if len(parts) == 2:
                    cur_shape.append((float(parts[0]), float(parts[1])))
    return sec


def _pt_seg(p, a, b) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    if L == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def seg_dist(p, q, r, s) -> float:
    return min(_pt_seg(p, r, s), _pt_seg(q, r, s), _pt_seg(r, p, q), _pt_seg(s, p, q))


def _proj(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    if L == 0:
        return (ax, ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return (ax + t * dx, ay + t * dy)


def seg_closest(p, q, r, s):
    """两线段最近点对：返回 (cp1, cp2, dist)。"""
    cands = [(p, _proj(p, r, s)), (q, _proj(q, r, s)),
             (r, _proj(r, p, q)), (s, _proj(s, p, q))]
    cp1, cp2 = min(cands, key=lambda c: math.hypot(c[0][0] - c[1][0], c[0][1] - c[1][1]))
    return cp1, cp2, math.hypot(cp1[0] - cp2[0], cp1[1] - cp2[1])


def min_gap(sec: dict, net_a: str, net_b: str) -> dict:
    """最近点对与间距；points 为真实最近点（a/b），edges 保留所在边用于追溯。"""
    best = {"distance_mm": None, "points": None, "edges": None,
            "shapes_a": 0, "shapes_b": 0}
    A = sec.get(net_a) or []
    B = sec.get(net_b) or []
    best["shapes_a"], best["shapes_b"] = len(A), len(B)
    for sa in A:
        for sb in B:
            if len(sa) < 2 or len(sb) < 2:
                continue
            for i in range(len(sa)):
                a1, a2 = sa[i], sa[(i + 1) % len(sa)]
                for j in range(len(sb)):
                    b1, b2 = sb[j], sb[(j + 1) % len(sb)]
                    cp1, cp2, d = seg_closest(a1, a2, b1, b2)
                    if best["distance_mm"] is None or d < best["distance_mm"]:
                        best = {"distance_mm": round(d, 6),
                                "points": {"a": [round(cp1[0], 4), round(cp1[1], 4)],
                                           "b": [round(cp2[0], 4), round(cp2[1], 4)]},
                                "edges": {"a": [a1, a2], "b": [b1, b2]},
                                "shapes_a": len(A), "shapes_b": len(B)}
    return best


def net_pins(netlist_dir: str, names: list[str]) -> dict:
    """可选：从 pstxnet 取两网络的引脚（refdes.pin）。"""
    try:
        import pst_netlist
    except Exception:
        return {}
    path = netlist_dir
    if os.path.isdir(path):
        path = os.path.join(path, "pstxnet.dat")
    if not os.path.isfile(path):
        return {}
    data = pst_netlist.load(path)
    out = {n: [] for n in names}
    for net in data["nets"]:
        nm = net.get("name") or ""
        if nm in out:
            out[nm] = sorted(f"{nd['refdes']}.{nd['pin']}" for nd in net["nodes"])
    return out


def build_skill(layer: str, nets: list[str], out_file: str) -> str:
    lines = ['p = outfile("%s" "w")' % out_file.replace("\\", "/")]
    for n in nets:
        lines.append('fprintf(p "NET %s\\n")' % n)
    lines.append('foreach(s axlDBGetShapes("%s")' % layer)
    lines.append("  when(s->net")
    lines.append("    foreach(nm list(%s)" % " ".join('"%s"' % n for n in nets))
    lines.append("      when(s->net->name == nm")
    lines.append('        poly = car(axlPolyFromDB(s))')
    lines.append('        fprintf(p "SHAPE %s\\n" nm)')
    lines.append("        foreach(v poly->vertices")
    lines.append("          xy = car(v)")
    lines.append('          fprintf(p "%g %g\\n" car(xy) cadr(xy))')
    lines.append("        )")
    lines.append('        fprintf(p "END\\n")')
    lines.append("      )")
    lines.append("    )")
    lines.append("  )")
    lines.append(")")
    lines.append("close(p)")
    return "\n".join(lines) + "\n"


def build_marker_skill(layer_sub: str, req_mm: float, point, actual_mm: float,
                       count_file: str) -> str:
    x, y = point
    return (
        'axlDBCreateExternalDRC(list("Shape to Shape" "%gmm" "%s") list(%g %g) "%s" nil nil "%g mm")\n'
        'c = axlDRCGetCount()\n'
        'p2 = outfile("%s" "w")\n'
        'fprintf(p2 "%%d\\n" c)\n'
        'close(p2)\n'
        'axlSaveDesign()\n'
        % (req_mm, layer_sub, x, y, layer_sub, actual_mm, count_file.replace("\\", "/")))


def build_skill_all(layer: str, out_file: str) -> str:
    """导出该层所有带网络的 shape 顶点（用于全层扫描）。"""
    lines = ['p = outfile("%s" "w")' % out_file.replace("\\", "/"),
             'foreach(s axlDBGetShapes("%s")' % layer,
             "  when(s->net",
             "    nm = s->net->name",
             "    poly = car(axlPolyFromDB(s))",
             '    fprintf(p "SHAPE %s\\n" nm)',
             "    foreach(v poly->vertices",
             "      xy = car(v)",
             '      fprintf(p "%g %g\\n" car(xy) cadr(xy))',
             "    )",
             '    fprintf(p "END\\n")',
             "  )",
             ")",
             "close(p)"]
    return "\n".join(lines) + "\n"


def sweep_gaps(sec: dict, threshold_mm: float) -> list[dict]:
    """所有网络两两最小间距（≤ 阈值），按间距升序；bbox 预筛加速。"""
    names = sorted(sec)
    out = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = sec[names[i]], sec[names[j]]
            best = None
            for sa in a:
                for sb in b:
                    d = poly_gap(sa, sb, limit=threshold_mm)
                    if d is not None and (best is None or d < best):
                        best = d
            if best is not None and best <= threshold_mm:
                out.append({"a": names[i], "b": names[j], "distance_mm": round(best, 6),
                            "shapes_a": len(a), "shapes_b": len(b)})
    out.sort(key=lambda x: x["distance_mm"])
    return out


def voltage_of(name: str) -> str:
    m = re.search(r"(\d+(?:\.\d+)?)\s*V", name or "")
    return m.group(1) + "V" if m else "—"


def triage_rows(pairs: list[dict], pins_by_net: dict, min_mm: float = 0.2032,
                rec_mm: float = 0.5) -> list[dict]:
    """把扫描对转成处置清单：缺口、电压、引脚数、建议动作。"""
    rows = []
    for p in pairs:
        gap = p["distance_mm"]
        deficit = max(0.0, min_mm - gap)
        if gap < min_mm:
            action = "按 L3 下限 %.4f 外扩 %.3f mm（或书面豁免）" % (min_mm, deficit)
        elif gap < rec_mm:
            action = "低于推荐 %.3f，记录豁免或外扩 %.3f mm" % (rec_mm, rec_mm - gap)
        else:
            action = "达标"
        rows.append({
            "a": p["a"], "b": p["b"], "gap_mm": gap,
            "voltage_a": voltage_of(p["a"]), "voltage_b": voltage_of(p["b"]),
            "deficit_min_mm": round(deficit, 4),
            "deficit_rec_mm": round(max(0.0, rec_mm - gap), 4),
            "pins_a": len(pins_by_net.get(p["a"], [])),
            "pins_b": len(pins_by_net.get(p["b"], [])),
            "action": action,
        })
    rows.sort(key=lambda r: r["gap_mm"])
    return rows


def render_triage(rows: list[dict], layer: str) -> str:
    lines = ["# 分割面处置清单（%s）" % layer, "",
             "| # | 网络 A | 网络 B | 间距 mm | 电压 | 缺口(min 0.2032) | 引脚 A/B | 建议 |",
             "|---|---|---|---:|---|---:|---:|---|"]
    for i, r in enumerate(rows, 1):
        lines.append("| %d | %s | %s | %.4f | %s/%s | %.3f | %d/%d | %s |" % (
            i, r["a"], r["b"], r["gap_mm"], r["voltage_a"], r["voltage_b"],
            r["deficit_min_mm"], r["pins_a"], r["pins_b"], r["action"]))
    return "\n".join(lines) + "\n"


def build_skill_layers(layers: list[str], out_file: str) -> str:
    """多层：每个层写一行 'LAYER <name>'，再按 net 写 SHAPE/顶点。"""
    lines = ['p = outfile("%s" "w")' % out_file.replace("\\", "/")]
    for layer in layers:
        lines.append('fprintf(p "LAYER %s\\n")' % layer)
        lines.append('foreach(s axlDBGetShapes("%s")' % layer)
        lines.append("  when(s->net")
        lines.append("    nm = s->net->name")
        lines.append("    poly = car(axlPolyFromDB(s))")
        lines.append('    fprintf(p "SHAPE %s\\n" nm)')
        lines.append("    foreach(v poly->vertices")
        lines.append("      xy = car(v)")
        lines.append('      fprintf(p "%g %g\\n" car(xy) cadr(xy))')
        lines.append("    )")
        lines.append('    fprintf(p "END\\n")')
        lines.append("  )")
        lines.append(")")
    lines.append("close(p)")
    return "\n".join(lines) + "\n"


def parse_verts_by_layer(path: str) -> dict:
    """解析含 'LAYER' 标记的顶点文件：{layer: {net: [polys]}}。"""
    out: dict = {}
    cur_layer, cur_net, cur_shape = None, None, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            t = line.strip()
            if not t:
                continue
            if t.startswith("LAYER "):
                cur_layer = t[6:].strip()
                out.setdefault(cur_layer, {})
                cur_net, cur_shape = None, None
            elif t.startswith("SHAPE "):
                cur_net = t[6:].strip()
                cur_shape = []
                out.setdefault(cur_layer or "", {}).setdefault(cur_net, []).append(cur_shape)
            elif t == "END":
                cur_shape = None
            elif cur_net is not None and cur_shape is not None:
                parts = t.split()
                if len(parts) == 2:
                    cur_shape.append((float(parts[0]), float(parts[1])))
    return out


def _bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _bbox_gap(b1, b2) -> float:
    dx = max(0.0, max(b1[0], b2[0]) - min(b1[2], b2[2]))
    dy = max(0.0, max(b1[1], b2[1]) - min(b1[3], b2[3]))
    return (dx * dx + dy * dy) ** 0.5


def poly_gap(sa, sb, limit=None):
    """两个多边形的最小线段距离；给定 limit 时先用 bbox 预筛。"""
    if len(sa) < 2 or len(sb) < 2:
        return None
    if limit is not None and _bbox_gap(_bbox(sa), _bbox(sb)) > limit:
        return None
    best = None
    for i in range(len(sa)):
        a1, a2 = sa[i], sa[(i + 1) % len(sa)]
        for j in range(len(sb)):
            b1, b2 = sb[j], sb[(j + 1) % len(sb)]
            d = seg_dist(a1, a2, b1, b2)
            if best is None or d < best:
                best = d
    return best


def build_tighten_skill(layer_sub: str, req_mm: float, out_file: str) -> str:
    """在会话内收紧 shape_shape 间距 → 重算 DRC → 记录 before/set/update/count。

    注意：约束改动只在会话内存生效（axlSaveDesign 不持久化约束），所以 DRC 必须在同一会话里重算。
    """
    p = out_file.replace("\\", "/")
    return "\n".join([
        'b = axlCNSGetSpacing("" "%s" \'shape_shape)' % layer_sub,
        's = axlCNSSetSpacing(nil "%s" \'shape_shape %g)' % (layer_sub, req_mm),
        'u = axlDRCUpdate(t)',
        'c = axlDRCGetCount()',
        'p = outfile("%s" "w")' % p,
        'fprintf(p "before=%s\\n" sprintf(nil "%L" b))',
        'fprintf(p "set=%s\\n" sprintf(nil "%L" s))',
        'fprintf(p "update=%s\\n" sprintf(nil "%L" u))',
        'fprintf(p "count=%s\\n" sprintf(nil "%L" c))',
        'close(p)',
    ]) + "\n"


def parse_tighten(path: str) -> dict:
    out = {}
    if not os.path.isfile(path):
        return out
    for line in open(path, encoding="utf-8", errors="replace"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            out[k] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{WF_ID} v{WF_VERSION}")
    ap.add_argument("--brd", required=True)
    ap.add_argument("--layer", default="ETCH/PWR03")
    ap.add_argument("--net-a", default="", help="网络 A（单对模式必填）")
    ap.add_argument("--net-b", default="", help="网络 B（单对模式必填）")
    ap.add_argument("--sweep", action="store_true", help="全层扫描：所有网络两两最小间距")
    ap.add_argument("--layers", default="", help="多层扫描：逗号分隔层名（如 ETCH/GND02,ETCH/BOTTOM）")
    ap.add_argument("--threshold", type=float, default=0.5, help="扫描阈值（mm，默认 0.5）")
    ap.add_argument("--triage", action="store_true", help="把扫描结果转成处置清单（TRIAGE.md）")
    ap.add_argument("--netlist", default="", help="可选：pstxnet.dat 或其目录")
    ap.add_argument("--cdsroot", default=DEFAULT_CDSROOT)
    ap.add_argument("--out-root", default=os.path.join(REPO, "out", "pcb", "spacing"))
    ap.add_argument("--mark-drc", action="store_true", help="把实测间距写成 Allegro 外部 DRC 标记（副本）")
    ap.add_argument("--req-mm", type=float, default=0.2032, help="标记使用的规则阈值（mm）")
    ap.add_argument("--drc", action="store_true", help="标记后跑 batch_drc 验证 marker 被计入")
    ap.add_argument("--tighten", action="store_true",
                    help="会话内把 shape_shape 收紧到 --req-mm 并重算 DRC（约束不落盘）")
    args = ap.parse_args(argv)
    if not (args.sweep or args.layers) and not (args.net_a and args.net_b):
        print("[ERROR] 单对模式需要 --net-a 与 --net-b（或用 --sweep / --layers）")
        return 2

    brd = os.path.abspath(args.brd)
    exe = os.path.join(args.cdsroot, "tools", "bin", "allegro.exe")
    run = os.path.abspath(os.path.join(args.out_root, time.strftime("%Y%m%d-%H%M%S") + ("-%03d" % (time.time_ns() // 1_000_000 % 1000))))
    os.makedirs(run, exist_ok=True)
    steps = []
    verdict = "FAIL"
    if not os.path.isfile(brd):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": "brd 不存在"})
        findings = {"schema": "pcb.spacing-probe.v1", "verdict": verdict, "steps": steps}
    elif not os.path.isfile(exe):
        steps.append({"id": "s1_precheck", "status": "FAIL", "reason": f"allegro 不存在: {exe}"})
        findings = {"schema": "pcb.spacing-probe.v1", "verdict": verdict, "steps": steps}
    else:
        steps.append({"id": "s1_precheck", "status": "DONE"})
        copy = os.path.join(run, os.path.basename(brd))
        shutil.copy2(brd, copy)
        verts = os.path.join(run, "verts.txt")
        il = os.path.join(run, "dump.il")
        if args.sweep:
            open(il, "w", encoding="utf-8").write(build_skill_all(args.layer, verts))
        elif args.layers:
            open(il, "w", encoding="utf-8").write(build_skill_layers(
                [s.strip() for s in args.layers.split(",") if s.strip()], verts))
        else:
            open(il, "w", encoding="utf-8").write(build_skill(args.layer, [args.net_a, args.net_b], verts))
        scr = os.path.join(run, "load.scr")
        open(scr, "w", encoding="utf-8").write('skill load("%s")\nexit\n' % il.replace("\\", "/"))
        env = dict(os.environ, CDSROOT=args.cdsroot, CDS_INST_DIR=args.cdsroot)
        env["PATH"] = os.path.join(args.cdsroot, "tools", "bin") + ";" + env.get("PATH", "")
        t0 = time.time()
        proc = subprocess.run([exe, "-p", ".", "-expert", "-nographic", "-s", scr, copy],
                              cwd=run, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=1800)
        elapsed = round(time.time() - t0, 1)
        steps.append({"id": "s2_skill", "status": "DONE" if proc.returncode == 0 else "FAIL",
                      "rc": proc.returncode, "elapsed_s": elapsed})
        sec = parse_verts(verts) if os.path.exists(verts) else {}
        pins = {}
        pairs = []
        triage = []
        layers_report = []
        if args.layers:
            by_layer = parse_verts_by_layer(verts) if os.path.exists(verts) else {}
            union = sorted({n for s0 in by_layer.values() for n in s0})
            pins_all = net_pins(args.netlist, union) if args.netlist else {}
            for lname, s0 in by_layer.items():
                lp = sweep_gaps(s0, args.threshold)
                lt = triage_rows(lp, pins_all) if (args.triage and lp) else []
                for r in lt:
                    r["layer"] = lname
                layers_report.append({"layer": lname, "nets": len(s0),
                                      "shapes": sum(len(v) for v in s0.values()),
                                      "pairs": lp, "triage": lt})
                triage.extend(lt)
            all_pairs = [p for r in layers_report for p in r["pairs"]]
            all_pairs.sort(key=lambda p: p["distance_mm"])
            pairs = all_pairs
            gap = ({"distance_mm": all_pairs[0]["distance_mm"], "points": None,
                    "shapes_a": 0, "shapes_b": 0}
                   if all_pairs else {"distance_mm": None, "points": None,
                                      "shapes_a": 0, "shapes_b": 0})
            if triage:
                parts = [render_triage(r["triage"], r["layer"])
                         for r in layers_report if r["triage"]]
                open(os.path.join(run, "TRIAGE.md"), "w", encoding="utf-8").write("\n".join(parts))
                steps.append({"id": "s6_triage", "status": "DONE", "rows": len(triage)})
        elif args.sweep:
            pairs = sweep_gaps(sec, args.threshold)
            gap = ({"distance_mm": pairs[0]["distance_mm"], "points": None,
                    "shapes_a": pairs[0]["shapes_a"], "shapes_b": pairs[0]["shapes_b"]}
                   if pairs else {"distance_mm": None, "points": None,
                                  "shapes_a": 0, "shapes_b": 0})
            if args.triage and pairs:
                names = sorted({p["a"] for p in pairs} | {p["b"] for p in pairs})
                pins_all = net_pins(args.netlist, names) if args.netlist else {}
                triage = triage_rows(pairs, pins_all)
                open(os.path.join(run, "TRIAGE.md"), "w", encoding="utf-8").write(
                    render_triage(triage, args.layer))
                steps.append({"id": "s6_triage", "status": "DONE", "rows": len(triage)})
        else:
            gap = min_gap(sec, args.net_a, args.net_b)
            pins = net_pins(args.netlist, [args.net_a, args.net_b]) if args.netlist else {}
        ok = gap["distance_mm"] is not None
        verdict = "PASS" if ok else "FAIL"
        steps.append({"id": "s3_gap", "status": "DONE" if ok else "FAIL",
                      "distance_mm": gap["distance_mm"]})
        marker, drc, tighten = None, None, None
        if ok and args.tighten:
            sub = args.layer.split("/")[-1]
            til = os.path.join(run, "tighten.il")
            open(til, "w", encoding="utf-8").write(
                build_tighten_skill(sub, args.req_mm, os.path.join(run, "tighten.txt")))
            tscr = os.path.join(run, "tighten.scr")
            open(tscr, "w", encoding="utf-8").write('skill load("%s")\nexit\n' % til.replace("\\", "/"))
            t1 = time.time()
            tp = subprocess.run([exe, "-p", ".", "-expert", "-nographic", "-s", tscr, copy],
                                cwd=run, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=1800)
            steps.append({"id": "s4_tighten", "status": "DONE" if tp.returncode == 0 else "FAIL",
                          "rc": tp.returncode, "elapsed_s": round(time.time() - t1, 1)})
            tighten = parse_tighten(os.path.join(run, "tighten.txt"))
            tighten["req_mm"] = args.req_mm
            tighten["layer"] = sub
            # 收紧后的约束随 axlSaveDesign 写回 cwd 下的副本，再用 batch_drc 跨进程复现
            dp = subprocess.run([os.path.join(args.cdsroot, "tools", "bin", "batch_drc.exe"),
                                 "-nographic", copy, "batch_drc.log"],
                                cwd=run, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=1800)
            lp = os.path.join(run, "batch_drc.log")
            errs = None
            if os.path.exists(lp):
                m = re.search(r"Total number of DRC errors\s+(\d+)",
                              open(lp, encoding="utf-8", errors="replace").read())
                errs = int(m.group(1)) if m else None
            tighten["drc_errors"] = errs
            tighten["copy_sha256"] = sha256(copy) if os.path.exists(copy) else None
            steps.append({"id": "s5_tighten_drc",
                          "status": "DONE" if dp.returncode == 0 else "FAIL",
                          "rc": dp.returncode, "drc_errors": errs})
        if ok and args.mark_drc:
            sub = args.layer.split("/")[-1]
            mil = os.path.join(run, "mark.il")
            cnt = os.path.join(run, "marker_count.txt")
            open(mil, "w", encoding="utf-8").write(
                build_marker_skill(sub, args.req_mm, gap["points"]["a1"], gap["distance_mm"], cnt))
            mscr = os.path.join(run, "mark.scr")
            open(mscr, "w", encoding="utf-8").write('skill load("%s")\nexit\n' % mil.replace("\\", "/"))
            t1 = time.time()
            mp = subprocess.run([exe, "-p", ".", "-expert", "-nographic", "-s", mscr, copy],
                                cwd=run, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=1800)
            steps.append({"id": "s4_marker", "status": "DONE" if mp.returncode == 0 else "FAIL",
                          "rc": mp.returncode, "elapsed_s": round(time.time() - t1, 1)})
            session_count = None
            if os.path.exists(cnt):
                txt = open(cnt, encoding="utf-8", errors="replace").read().strip()
                session_count = int(txt) if txt.isdigit() else None
            marker = {"skill": mil, "method": "axlDBCreateExternalDRC",
                      "req_mm": args.req_mm, "actual_mm": gap["distance_mm"],
                      "session_drc_count": session_count}
            if args.drc:
                lp = os.path.join(run, "batch_drc.log")
                dp = subprocess.run([os.path.join(args.cdsroot, "tools", "bin", "batch_drc.exe"),
                                     "-nographic", copy, "batch_drc.log"],
                                    cwd=run, env=env, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=1800)
                txt = open(lp, encoding="utf-8", errors="replace").read() if os.path.exists(lp) else ""
                m = re.search(r"Total number of DRC errors\s+(\d+)", txt)
                drc = {"returncode": dp.returncode, "errors": int(m.group(1)) if m else None, "log": lp}
                steps.append({"id": "s5_drc", "status": "DONE" if dp.returncode == 0 else "FAIL",
                              "errors": drc["errors"]})
        findings = {
            "schema": "pcb.spacing-probe.v1",
            "workflow": WF_ID, "run": run,
            "brd": {"path": brd, "sha256": sha256(brd)},
            "layer": args.layer, "nets": [args.net_a, args.net_b],
            "gap": gap, "pins": pins,
            "pairs": pairs if (args.sweep or args.layers) else [],
            "layers": layers_report,
            "triage": triage,
            "marker": marker, "drc": drc, "tighten": tighten,
            "vertices_file": verts, "verdict": verdict, "steps": steps,
        }
    json.dump(findings, open(os.path.join(run, "findings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    receipt = {"schema": "wf.pcb.spacing-probe.receipt.v1",
               "workflow": {"id": WF_ID, "version": WF_VERSION},
               "run": run, "steps": steps, "verdict": verdict,
               "outputs": {"findings": os.path.join(run, "findings.json")},
               "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(receipt, open(os.path.join(run, "receipt.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("verdict=%s gap=%s run=%s" % (verdict, findings.get("gap", {}).get("distance_mm"), run))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
