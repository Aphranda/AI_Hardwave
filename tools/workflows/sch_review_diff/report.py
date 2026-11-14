"""把一次 review-diff 运行渲染成“双层判定”报告（HTML + Markdown）。

用法：python report.py --run out/sch/review-diff/<run-id>
"""

from __future__ import annotations

import argparse
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

FEATURE_CN = {
    "lambda2": "谱隙 λ2", "clustering": "聚类系数", "spectral_energy": "谱能量",
    "deg_mean": "平均度", "deg_var": "度方差", "n_components": "连通分量数",
    "cluster_size_mean": "簇规模均值", "cluster_size_var": "簇规模方差",
    "energy_per_part": "单位元件谱能量", "n_parts": "元件数",
}
ROLE_CN = {"BYPASS":"去耦","BYPASS_RAIL":"轨间去耦","FILTER_RC":"RC 滤波","FILTER_LC":"LC 滤波",
           "SERIES_R":"串联电阻","SERIES_L":"串联电感","DIFF_TERM":"差分端接",
           "AC_COUPLE":"交流耦合","PULLUP":"上拉","PULLDOWN":"下拉",
           "DAMPING":"阻尼","OPEN":"悬空","TRUNCATED":"超深截断"}
TYPE_CN = {
    "CORE_ADDED": "核心器件新增", "CORE_REMOVED": "核心器件删除",
    "CLUSTER_ADDED": "拓扑簇新增", "CLUSTER_REMOVED": "拓扑簇删除",
    "CLUSTER_COUNT_CHANGED": "同型簇数量变化", "CLUSTER_SIZE_CHANGED": "簇规模变化",
}

CSS = """
@page{size:A4 landscape;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:"Microsoft YaHei",Arial,sans-serif;color:#1b2233;font-size:11px;line-height:1.5}
.page{width:297mm;height:207mm;padding:12mm 14mm;page-break-after:always;position:relative}
.brand{display:flex;justify-content:space-between;align-items:flex-start;border-bottom:2px solid #1f3864;padding-bottom:3mm}
.logo{font-weight:700;font-size:15px;color:#1f3864;letter-spacing:1px}
.logo span{color:#d60037}
.meta{text-align:right;color:#6b7280;font-size:9px}
h1{font-size:24px;margin:8mm 0 3mm;color:#172033}
h2{font-size:15px;margin:0 0 3mm;color:#1f3864;border-left:5px solid #d60037;padding-left:8px}
h3{font-size:12px;margin:5mm 0 2mm;color:#1f3864}
.lead{font-size:12px;color:#374151;margin:3mm 0 5mm}
.kpi{display:flex;gap:6mm;margin:4mm 0 2mm}
.kpi div{flex:1;border:1px solid #dbe3ef;border-radius:4px;padding:4mm;background:#fbfcfe}
.kpi b{display:block;font-size:26px;color:#d60037;line-height:1.1}
.kpi i{font-style:normal;color:#6b7280;font-size:9.5px}
table{width:100%;border-collapse:collapse;font-size:10px}
th{background:#1f3864;color:#fff;font-weight:600;padding:2.5mm 3mm;text-align:left}
td{padding:2mm 3mm;border-bottom:1px solid #e6ebf4;vertical-align:top}
tr:nth-child(even) td{background:#fafbfe}
.tag{display:inline-block;padding:0.5mm 2mm;border-radius:2px;font-size:9px}
.warn{background:#fff4e0;color:#b45309}
.fail{background:#fde8ea;color:#b91c1c}
.ok{background:#e8f5e9;color:#2e7d32}
.note{background:#f6f8fc;border-left:4px solid #1f3864;padding:3mm 4mm;margin:4mm 0;font-size:10.5px}
.foot{position:absolute;left:14mm;right:14mm;bottom:6mm;border-top:1px solid #dbe3ef;padding-top:2mm;
      font-size:8.5px;color:#8a94a6;display:flex;justify-content:space-between}
"""


def load(run, name):
    p = os.path.join(run, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def role_text(cluster: str) -> str:
    parts = [p for p in cluster.replace("|", ",").split(",") if p]
    seen, out = set(), []
    for p in parts:
        cn = ROLE_CN.get(p, p)
        if cn not in seen:
            seen.add(cn)
            out.append(cn)
    return "、".join(out) or "—"


def feature_text(items):
    out = []
    for k, v in list(items)[:2]:
        out.append(f"{FEATURE_CN.get(k, k)}({v:+.1f}σ)" if isinstance(v, (int, float)) else f"{k}={v}")
    return "、".join(out) or "—"


def verdict_sentence(c):
    if c.get("core_change"):
        return "本次变更包含<b>核心改动</b>：核心器件或核心链路发生变化，属方案级调整，需设计负责人确认。"
    if c.get("upper_shift"):
        return "本次变更以<b>局部修订</b>为主，但有芯片的外围拓扑相对同族显著偏离，建议人工复核。"
    if c.get("design_revision"):
        return "本次变更属<b>局部修订</b>：原有拓扑骨架未变，仅簇的增删或规模调整，常规评审即可。"
    return "本次未发现拓扑差异。"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", help="输出目录（默认 out/reports/<run-id>/）")
    args = ap.parse_args(argv)
    run = args.run

    out_dir = args.out or os.path.join(REPO, "out", "reports", os.path.basename(run.rstrip("/\\")))
    os.makedirs(out_dir, exist_ok=True)
    receipt = load(run, "receipt.json")
    diff = load(run, "diff.json").get("records", [])
    upper = load(run, "upper.json")
    counts = receipt.get("counts", {})
    up_rows = upper.get("rows", [])
    shifts = [r for r in up_rows if r.get("shift")]
    groups = upper.get("group_shift", [])
    struct = [r for r in diff if r.get("severity") == "CORE_CHANGE"]
    revs = [r for r in diff if r.get("severity") == "DESIGN_REVISION"]

    struct_rows = "\n".join(
        f"<tr><td><span class='tag {'fail' if r['severity']=='CORE_CHANGE' else 'warn'}'>"
        f"{'核心改动' if r['severity']=='CORE_CHANGE' else '设计修订'}</span></td>"
        f"<td><b>{r['chip']}</b></td><td>{TYPE_CN.get(r['type'], r['type'])}</td>"
        f"<td>旧 {r.get('old','-')} → 新 {r.get('new','-')}</td>"
        f"<td>{role_text(r.get('cluster',''))}</td></tr>"
        for r in (struct + revs)[:25])

    shift_rows = "\n".join(
        f"<tr><td><b>{r['chip']}</b></td><td>{r.get('z_max')}σ</td>"
        f"<td>{feature_text(r.get('features', {}).items())}</td></tr>"
        for r in shifts[:20]) or "<tr><td colspan='3'>无单芯片显著偏离</td></tr>"

    group_rows = "\n".join(
        f"<tr><td>{g.get('primitive','')[:46]}</td><td>{g.get('n')}</td>"
        f"<td>{g.get('ks')}</td><td>{g.get('wasserstein')}</td><td>{g.get('js')}</td></tr>"
        for g in groups[:15]) or "<tr><td colspan='5'>无同族分布迁移（KS ≤ 0.5）</td></tr>"

    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>版本审图双层判定</title><style>{CSS}</style></head><body>

<div class="page">
 <div class="brand"><div class="logo">DHRT<span>100</span> · 原理图审查</div>
  <div class="meta">版本审图 · 双层判定<br>2026-11-14</div></div>
 <h1>版本审图结论</h1>
 <div class="lead">{verdict_sentence(counts)}</div>
 <div class="kpi">
  <div><b>{counts.get('core_change', 0)}</b><i>核心改动（方案级）</i></div>
  <div><b>{counts.get('design_revision', 0)}</b><i>设计修订（局部）</i></div>
  <div><b>{counts.get('upper_shift', 0)}</b><i>统计显著偏离</i></div>
  <div><b>{upper.get('counts', {}).get('group_shift', 0)}</b><i>同族分布迁移</i></div>
 </div>
 <h2>怎么读这份报告</h2>
 <div class="note">
  <b>结构层</b>回答“有没有变”：把每个核心器件的外围电路切成连通簇，逐簇比较增删与规模——
  它不漏，但会把“并联加一颗去耦”也记成变化。<br>
  <b>统计层</b>回答“是不是同类”：把每颗芯片的拓扑折算成图特征（谱隙、聚类系数、簇规模等），
  在同族器件内做稳健 z 分数（阈值 3σ）——它不吵，但只在显著偏离时才说话。<br>
  两层结论互补：<b>结构层不漏，统计层不吵</b>。
 </div>
 <div class="foot"><span>Accurate · Simple · Fast · Agile | General Test Systems Inc.</span>
  <span>run {os.path.basename(run)}</span></div>
</div>

<div class="page">
 <h2>一、结构层：拓扑差异</h2>
 <table><thead><tr><th style="width:16%">分级</th><th style="width:12%">核心器件</th>
  <th style="width:22%">变化类型</th><th style="width:14%">数量</th><th>角色构成</th></tr></thead>
  <tbody>{struct_rows or "<tr><td colspan='4'>未发现结构差异</td></tr>"}</tbody></table>
 <div class="note">“核心改动”指核心器件或核心链路增删；“设计修订”指原有骨架内的簇增删与规模调整。
 “删最后一颗去耦”按约定维持 <span class="tag warn">WARN</span>。</div>
 <div class="foot"><span>结构层 · 簇级对比</span><span>共 {len(struct)+len(revs)} 条</span></div>
</div>

<div class="page">
 <h2>二、统计层：同族显著偏离</h2>
 <table><thead><tr><th style="width:14%">芯片</th><th style="width:14%">偏离强度</th><th>最偏离的拓扑特征</th></tr></thead>
  <tbody>{shift_rows}</tbody></table>
 <h3>同族分布迁移</h3>
 <table><thead><tr><th style="width:44%">器件族</th><th style="width:10%">样本</th>
  <th style="width:14%">KS</th><th style="width:16%">Wasserstein</th><th>JS</th></tr></thead>
  <tbody>{group_rows}</tbody></table>
 <div class="note"><b>阈值：</b>z = 3σ；MAD 下限 2%·|中位数|；KS = 0.5；最小样本 4；
  连接器（<code>J*</code>）作为直通件排除。统计层只提示“值得看”，不替代结构层定位。</div>
 <div class="foot"><span>统计层 · 同族稳健 z</span><span>run {os.path.basename(run)}</span></div>
</div>

</body></html>"""
    out_html = os.path.join(out_dir, "report.html")
    open(out_html, "w", encoding="utf-8").write(html)

    md = ["# 版本审图结论", "", verdict_sentence(counts).replace("<b>", "**").replace("</b>", "**"), "",
          f"- 核心改动：{counts.get('core_change', 0)}",
          f"- 设计修订：{counts.get('design_revision', 0)}",
          f"- 统计显著：{counts.get('upper_shift', 0)}",
          f"- 同族迁移：{upper.get('counts', {}).get('group_shift', 0)}", "",
          "| 分级 | 芯片 | 变化类型 | 簇 |", "|---|---|---|---|"]
    for r in (struct + revs)[:25]:
        md.append(f"| {'核心改动' if r['severity']=='CORE_CHANGE' else '设计修订'} | {r['chip']} | "
                  f"{TYPE_CN.get(r['type'], r['type'])} | {r.get('cluster','')} |")
    open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("written", out_html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
