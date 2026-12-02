# WORKFLOWSPEC：wf.pcb.dfm-review

- 目的：把 HQDFM（华秋 DFM）对 `.brd` 的输出条目，按 **HQDFM 三档阈值** 与 **IPC-2221B** 双口径重新判定，
  形成可复跑的 PCB/DFM 评审证据（不重做几何计算）。
- 输入（二选一）：
  - `--report <pdf>`：直接解析 HQDFM 报告明细页（按列坐标 + y 聚类），恢复
    检查项/三档阈值/实测值/数量/等级/坐标；MTS-500 报告实测 **24/24 条**恢复，
    其中 18 条有数值阈值、6 条为人工复核项（无效过孔、阻焊开窗、极性标记覆盖等）。
  - `--items <json>`：结构化条目（本项目 `dfm_items.json` 或 `{items:[{name,value_mm}]}`），
    适合已人工核对/过滤过的清单（如剔除 0.00 mil 条目后的 20 条）。
- 步骤：s1 读来源 → s2 规则匹配 → s3 双口径判定 → s4 凭证。
- 规则：`tools/workflows/pcb_dfm_review/hqdfm_rules.json`（24 条，解码自 HQDFM 4.9.3.0 报告的三档阈值；
  解码方法与边界见 `out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md`）。
- 判定：
  - **min 类**：实测 < t0 → `危险`；< t1 → `警告`；否则 `通过`。
  - **max 类**：实测 > t0 → `危险`；等于 t0 或 > t1 → `警告`；否则 `通过`。
  - 无阈值的条目（无效过孔、阻焊开窗、极性标记覆盖等）→ `人工复核`。
  - IPC 映射（L1–L11）单独给 `不符合 / 低于推荐 / 符合`。
- verdict：任一 `危险` 或 IPC `不符合` → **FAIL**；仅有 `警告 / 人工复核 / 未匹配` → **WARN**；否则 PASS。
- 产物：`<out-root>/<run-id>/{findings.json, report.md, receipt.json}`；默认 `out/pcb/dfm-review/`。
- 验证：`tools/tests/test_pcb_dfm.py`（规则匹配、三档语义、IPC 判定、单位换算）。
- 边界：不解析 HQDFM 的加密 `dfmrule.db`（文件头 `a3e0…`，非 SQLite），规则以报告实测反推；
  不替代厂商 DFM 报告，只做口径统一与可复跑留痕。
