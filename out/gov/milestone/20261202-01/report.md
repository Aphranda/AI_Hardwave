# 里程碑报告：HQDFM 解码与 PCB/DFM 评审链路（M1–M6）

Status: Draft
Domain: gov
日期：2026-12-02

## 1. 目标与结论

目标：把 HQDFM（华秋 DFM 4.9.3.0，`E:\Hardwave\HQDFM`）对 `.brd` 的可制造性分析反向解码并融入
AI_Hardwave，形成可复跑、可审计的 PCB/DFM 评审链路，并按 STANDARDS 补齐登记/判型/用例/证据/账。

**结论：M1–M6 全部落地。** 链路为 `HQDFM 报告 PDF --(解析)--> 结构化条目 --(规则+IPC 双口径)--> findings/receipt
--(报告模板)--> HTML/PDF`；两条入口（`--report` 全量、`--items` 过滤后）在 MTS-500 上均复现厂商等级。

## 2. 里程碑与证据

| 里程碑 | 内容 | 证据 |
|---|---|---|
| M1 规则解码 | 24 条规则 + 三档阈值语义 + IPC L1–L11 映射；`dfmrule.db` 加密未破解 | `tools/workflows/pcb_dfm_review/hqdfm_rules.json`、`out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md` |
| M2 报告解析 | 按列坐标 + y 聚类；MTS-500 **24/24** 条恢复（18 数值 + 6 人工复核） | `tools/workflows/pcb_dfm_review/pdf_parse.py`、`out/pcb/dfm-review/20261202-160259-073/` |
| M3 判定引擎 | HQDFM 三档（危险/警告/通过/人工复核）+ IPC（不符合/低于推荐/符合） | `run.py`、`report.md`、`receipt.json` |
| M4 工具化 | registry + triage（WORKFLOW）+ WORKFLOWSPEC + 10 项用例 + 证据 | `tools/tool_registry.json`、`tools/tool_workflow_triage.json`、`tools/tests/test_pcb_dfm.py` |
| M5 报告接入 | PCB/DFM 报告 P2/P3/P9 引用引擎 findings；HTML/PDF 9 页 | `out/review/MTS-500-pcb/20261202-153000/` |
| M6 平台加固 | `docs/input/**` 5 篇 + inventory 工具恢复（doc-gate 0）；`TOOL-PDF-EXPORT` 登记；BOM 限制显式化 | `docs/input/**`、`out/reports/pdf/20261202-01/`、`tools/common/pst_netlist.py` |

## 3. 关键数字

- 规则：24 条（18 条有数值阈值 + 6 条人工复核）；三档语义由报告反推并经 14/14 等级核对。
- 全量解析：24 条 → 危险 14 / 警告 4 / 人工复核 6；IPC 不符合 5（L10/L11/L8）。
- 过滤视图：20 条 → 危险 10 / 警告 4；IPC 不符合 3；verdict=FAIL。
- 门禁：doc-gate **PASS（0 FAIL）**；tool-gate 21（既有旧证据路径缺失，本轮无新增）；单测 **50 项 OK**。
- 报告：HTML/PDF 9 页 840×473 pt；P2/P3/P9 含引擎引用。

## 4. 限制与未做

1. `dfmrule.db` 为加密容器（文件头 `a3e0…`），未解析；规则来自报告反推，非官方导出。
2. 6 条无阈值项（无效过孔、阻焊开窗、极性/字符覆盖等）仍需人工复核，引擎标 `人工复核`。
3. HQDFM 未覆盖 IPC L2/L3/L4/L6/L7（内层铜皮/电源分割/外层未涂覆/外层铜皮/过孔环宽），需 DRC 交叉。
4. BOM/取值：空 `netlist.cfg` 导出无 `VALUE`，`netlist_read` 输出 `BOM-VALUE-MISSING`（INFO）披露；未做补导出实验。
5. tool-gate 21 项为工作区缺少旧 `out/` 证据，非本轮引入。

## 5. 复现

```powershell
python tools/workflows/pcb_dfm_review/run.py --report H:\14.OVLWork\OVLINK_REVIEW\MTS-500\MTS-500_Report.pdf --out-root out\pcb\dfm-review
python tools/workflows/pcb_dfm_review/run.py --items out\review\MTS-500-pcb\20261202-153000\dfm_items.json --out-root out\pcb\dfm-review
python tools/reports/pdf_export/run.py --html out\review\MTS-500-pcb\20261202-153000\MTS-500_PCB_DFM评审报告.html --pdf out\reports\pdf\20261202-01\pcb-report.pdf
python tools/gates/run_all.py
```

## 6. 下一步（超出本里程碑）

- 用 Cadence 重新导出带 `VALUE` 的网表（配置 `netlist.cfg` 或补设计属性），把 BOM 核对纳入自动链路；
- 把 L2/L3/L4/L6/L7 接到 Allegro DRC 结果，补 PCB 侧“DFM 未覆盖”的交叉核验；
- 如 HQDFM 规则库将来可导出（非破解），用其替换反推阈值并加回归。
