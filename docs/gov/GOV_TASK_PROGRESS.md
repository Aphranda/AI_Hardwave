# GOV 任务进度

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_TASK_PROGRESS.md`
Related: `docs/gov/GOV_TODO.md`, `docs/gov/GOV_ARCHITECTURE.md`, `out/gov/`
Last updated: 2026-12-02

## 文档接口

只追加的执行证据日志；不冻结契约、不替代 TODO 状态、不改写旧失败。
新条目写在“当前 checkpoint”之后，按时间倒序（最新在上）。
单文件上限 200 KB，超过后最旧连续段归档到 `legacy/gov/`。

## 当前 checkpoint

GOV-M1 主体完成：入口、索引、两域三件套、契约登记表、只读门禁与正反用例均已落地并跑通。
阻塞：契约仍为 `pending`（缺独立复核）；门禁未接提交前。

## 记录

### GOV-20261203-001：连接器 TVS/ESD 检查工具

- **任务**：GOV-M2-23
- **变更/提交**：新增 `tools/workflows/pcb_connector_protection/{run.py, WORKFLOWSPEC.md}`、`tools/tests/test_pcb_connector_protection.py`；登记 `TOOL-WF-CONN-PROT`（WORKFLOW/OFFLINE）
- **验证**：MTS-500 → 6 连接器 / 75 信号 / 21 有保护 / **54 未保护**：J4、J5 的 `RX_P/N、TD_P/N` 差分对无 TVS；J2 的 `RESET#、TMS/SWDIO` 无；U12 FPC 43 条（模拟/I2C/电源）无板载钳位；J1/J5 `VCC_IN_15V`、USB1 全部有保护（USB_5V0→D9、D+/D-→D7/D8）。用例 3/3、全量 **75 项 OK**、tool-gate 21（无新增）
- **结果**：PASS
- **证据**：`out/pcb/connector-protection/20261203-145757-755/{findings.json, report.md, receipt.json}`
- **失败/回退**：首版把任意“有引脚接地”的 IC 当保护（U7/U8 等 64 条误报）；改为仅分立 TVS/ESD/D/Z/RV 并支持经 F/R/L/FB 一跳；`GND` 未在默认地集合中导致用例失败，已加入
- **下一步**：把该检查接进 PCB 报告（连接器保护表/图）；可扩展“TVS 是否在连接器 5 mm 内”的布局检查

### GOV-20261202-023：接地环路分析与报告 P10

- **任务**：GOV-M2-22 延伸（环路分析 + 报告）
- **变更/提交**：`pcb_ground_split` 增 `loop_span_mm`（跨分割网络引脚到最近桥的最大距离）；新增 `fig_ground.png`（三地三桥拓扑）；报告新增 **P10「接地环路与跨分割」**（拓扑图 + 3 条要点 + 地对/桥/跨分割/最远距离表 + 建议）；P3 增地回路来源条；PDF 重出 `out/reports/pdf/20261202-08/`
- **验证**：拓扑 3 地 3 桥 → **1 个独立环路**（三桥相距 1.1–1.4 mm，环路面积约 0.53 mm²）；跨分割 31 条：AGND↔DGND 22（最远 12.4 mm）、DGND↔PGND 7（6.6 mm）、AGND↔PGND 2（13.7 mm）；报告 11 页，P10=438（≤443），PDF 页 10 含 2 图
- **结果**：PASS
- **证据**：`out/pcb/ground-split/20261202-185610-440/`；`out/review/MTS-500-pcb/20261202-153000/{fig_ground.png, make_ground_fig.py}`；`out/reports/pdf/20261202-08/pcb-report.pdf`
- **失败/回退**：P3 插入处引号匹配失败一次，改用 edit 精确匹配
- **下一步**：走线级几何（cline/artwork）确认实际跨分割；或把 SLYP167 引用加入报告参考文献

### GOV-20261202-022：跨分割检查工具 `wf.pcb.ground-split`

- **任务**：GOV-M2-22
- **变更/提交**：新增 `tools/workflows/pcb_ground_split/{run.py, WORKFLOWSPEC.md}`、`tools/tests/test_pcb_ground_split.py`；登记 `TOOL-WF-GROUND-SPLIT`（WORKFLOW/OFFLINE）；netlist（地桥、跨分割）+ IPC-D-356（引脚坐标、桥距离）
- **验证**：MTS-500 → 地桥 `FB14`（AGND-DGND）、`FB6`（DGND-PGND）、`Z1`（AGND-PGND，TVS）；跨分割 **31** 条（信号 28 / 电源 2 / NC 1）：AGND↔DGND（I2C1、SC0-4、SD0-4、USART2-6）、DGND↔PGND（SPI1_NSS、TRIG_SUBCARD、TXN/TXP、USART1）、AGND↔PGND（+15V、+15V-FIT）；桥距离 1.16–9.73 mm；用例 4/4、全量 **72 项 OK**、tool-gate 21（无新增）
- **结果**：PASS
- **证据**：`out/pcb/ground-split/20261202-185453-679/{findings.json, report.md, receipt.json}`
- **失败/回退**：首版把上拉到 +3.3VD 的网络也并入（57 条误报），改为“只合并非地非电源两侧”后 31 条；IPC 引脚负号（`-1`）与网表（`1`）不一致，已归一
- **下一步**：走线级几何（cline/artwork）确认实际跨越；把该检查接进 PCB 报告 P9

### GOV-20261202-021：min_gap 输出真实最近点对

- **任务**：间距工具完善（GOV-M2-15 延伸）
- **变更/提交**：`pcb_spacing_probe/run.py` 的 `min_gap` 改为 `seg_closest`（端点投影）返回最近点，`findings.gap.points = {a,b}` 并保留 `edges` 追溯；`build_pcb.py` 的 `latest_spacing`/P8 改读 a/b（兼容旧 a1/b1）；用例 +1（14/14）
- **验证**：MTS-500 PWR03 `+3.3VD/+15V-FIT` → `a=(65.331,31.0248)`、`b=(65.4582,31.0248)`（同 y，水平间距 0.1272）；报告 P8 注记坐标同步更新；PDF `20261202-07` 10 页
- **结果**：PASS
- **证据**：`out/pcb/spacing/20261202-182626-538/{findings.json, verts.txt}`；`out/reports/pdf/20261202-07/pcb-report.pdf`
- **失败/回退**：无
- **下一步**：如需，可让 `make_figs.py` 直接读 findings 的 a/b（目前自行复算）

### GOV-20261202-020：修正间距图连线（最近点对）

- **任务**：报告完善（P9 配图）
- **变更/提交**：`make_figs.py` 新增 `_proj/_seg_closest/poly_closest`，连线改画“两多边形最近点对”（垂直投影到对边），标签取实算距离；重出报告与 PDF `out/reports/pdf/20261202-06/`
- **验证**：PWR03 `+3.3VD/+15V-FIT` 最近点 (65.331,30.81)–(65.458,30.81)，连线水平、长度 **0.1272 mm**（此前误连 a2/b2 端点，斜线约 0.45 mm 却标 0.1272）；PDF 10 页、P9 图正确
- **结果**：PASS
- **证据**：`out/review/MTS-500-pcb/20261202-153000/{fig_gap.png, make_figs.py}`；`out/reports/pdf/20261202-06/pcb-report.pdf`
- **失败/回退**：无
- **下一步**：把 `min_gap` 的 findings.points 也改为最近点对（当前存的是边端点），供其他消费者使用

### GOV-20261202-019：DFM 报告更新（内部工具结果 + 配图）

- **任务**：报告完善（GOV-M2-21 延伸）
- **变更/提交**：新增报告页 P9“内部工具复核：多层扫描与处置清单”，内嵌两张自制图（间距局部图 `fig_gap.png`、处置清单条形图 `fig_triage.png`）；P3 数据来源增“内部复核”条；PDF 重出 `out/reports/pdf/20261202-05/`
- **验证**：报告 10 页；P9=351（≤443），PDF 页 9 含 3 张图并出现 0.1272/BOTTOM；图由 `make_figs.py` 从 `verts.txt`/`findings.json` 生成（非手工截图），可在新 run 上重画
- **结果**：PASS
- **证据**：`out/review/MTS-500-pcb/20261202-153000/{fig_gap.png, fig_triage.png, make_figs.py}`；`out/reports/pdf/20261202-05/pcb-report.pdf`
- **失败/回退**：首版 gap 图用 a1（y=8.0）导致标注出画布，改用 a2/b2 后正常
- **下一步**：若需要，把处置清单做成整页表格；或把图生成并入 `wf.pcb.spacing-probe` 输出

### GOV-20261202-018：约束持久化与跨进程 DRC 复现（M3）+ 报告联动（M4）

- **任务**：GOV-M2-20 / M2-21
- **变更/提交**：`pcb_spacing_probe --tighten` 后自动跑 `batch_drc -nographic`，记录 `tighten.drc_errors` 与副本 sha256；`build_pcb.py` P9 建议条改为“间距扫描（多层）”并取最新多层结果；PDF 重出 `20261202-04`
- **验证**：MTS-500：默认 `shape_shape` 0.127 → 收紧 0.5 → 会话内 `axlDRCUpdate`=11 → **`axlSaveDesign` 写盘后 `batch_drc` 仍报 11 条**（副本 sha256 `927659fe…`），说明约束确实持久化到副本；报告 9 页，P9=360，页 9 含 BOTTOM `+15V-FIT/AGND` 0.1272；用例 13/13、全量 67 项 OK；doc-gate PASS、tool-gate 21（无新增）
- **结果**：PASS（M3/M4 完成）
- **证据**：`out/pcb/spacing/20261202-172142-385/{tighten.txt, batch_drc.log, findings.json, MTS-500.brd}`；`out/reports/pdf/20261202-04/pcb-report.pdf`
- **失败/回退**：先前“保存不落盘”的结论**不成立**——实际是 `axlSaveDesign` 把设计写到 **cwd** 下的同名 `.brd`；以 `cwd=<run>` 运行时副本被正确更新，约束随之持久化
- **下一步**：M5 收尾（里程碑报告更新 + run_all 复核 + 目标完成判定）

### GOV-20261202-017：多层间距扫描（M2）

- **任务**：GOV-M2-19（二期 M2）
- **变更/提交**：`pcb_spacing_probe` 增 `--layers`（单次 Skill 导出多层、层内两两比较、bbox 预筛）、`parse_verts_by_layer`/`build_skill_layers`；TRIAGE 合并多层；WORKFLOWSPEC 补多层语义；用例 +2（13/13）
- **验证**：MTS-500：GND02（3 网 3 shape）2 对——DGND/PGND 0.2184、AGND/DGND 0.414；BOTTOM（12 网）9 对——+15V-FIT/AGND **0.1272**、DCIN/N16752242 0.1272、DGND/N40601 0.1272、N16751257/VCC_IN_15V 0.2367 等
- **结果**：PASS（M2 完成）
- **证据**：`out/pcb/spacing/20261202-171853-238/{findings.json, TRIAGE.md, verts.txt}`
- **失败/回退**：首版 `--layers` 被参数校验拒绝（只认 `--sweep`），修 guard 后通过
- **下一步**：M3 约束持久化（预置约束集副本/保存 cset），或先把 BOTTOM 的 0.127 并入处置清单

### GOV-20261202-016：分割面处置清单（M1）

- **任务**：GOV-M2-18（二期 M1）
- **变更/提交**：`pcb_spacing_probe` 增 `--triage`（`voltage_of` / `triage_rows` / `render_triage`），写 `<run>/TRIAGE.md`；WORKFLOWSPEC 补语义；用例 +2（11/11）
- **验证**：MTS-500 PWR03 sweep 13 对 → 清单含：0.1271（+4.5V-FIT1/+4.5VA2，缺口 0.076 mm）、0.1272（+4.5V-FIT3/+4.5VA5）、0.1272（+15V-FIT/+3.3VD，44/9 脚）、0.2078（+15V/+15V-FIT，低于推荐 0.292 mm）；均给出建议动作与引脚数
- **结果**：PASS（M1 完成）
- **证据**：`out/pcb/spacing/20261202-171710-167/{TRIAGE.md, findings.json, verts.txt}`
- **失败/回退**：无
- **下一步**：M2 多层扫描（GND02/BOTTOM 的 subnet 与最低间距）

### GOV-20261202-015：全层间距扫描 + 报告建议段（下一步完善）

- **任务**：GOV-M2-15 延伸（间距能力完善）
- **变更/提交**：`pcb_spacing_probe` 增 `--sweep/--threshold`（全层所有网络两两最小间距）；`build_pcb.py` P9 增“全层扫描”建议条；PDF 重出 `out/reports/pdf/20261202-03/`
- **验证**：MTS-500 PWR03 ≤0.6 mm 共 **13 对**：最低 `+4.5V-FIT1/+4.5VA2` = **0.1271**、`+4.5V-FIT3/+4.5VA5` = 0.1272、`+15V-FIT/+3.3VD` = 0.1272；另 `+15V/+15V-FIT` = 0.2078（与 RULES 8.18 mil 一致）；用例 9/9；报告 9 页，P9=360（≤443）
- **结果**：PASS
- **证据**：`out/pcb/spacing/20261202-165042-256/{findings.json, verts.txt}`；`out/reports/pdf/20261202-03/pcb-report.pdf`
- **失败/回退**：无
- **下一步**：把 0.127 三处纳入“修改清单/豁免清单”；全层扫描扩到 GND02/BOTTOM（需先确认层名）

### GOV-20261202-014：约束收紧 DRC 打通（M2-17 完成）

- **任务**：GOV-M2-17
- **变更/提交**：`pcb_spacing_probe/run.py` 增 `--tighten`：同会话 `axlCNSGetSpacing` → `axlCNSSetSpacing` → `axlDRCUpdate(t)` → `axlDRCGetCount`，写 `tighten.txt`；WORKFLOWSPEC 补参数与限制；用例 +2（7/7）
- **验证**：MTS-500 / PWR03：默认 `shape_shape` = **0.127**；收紧到 **0.5** → `axlDRCUpdate` 返回 **11**、`axlDRCGetCount` = **11**；几何实测 0.1272 mm 与之吻合；doc-gate PASS、全量 61 项 OK、tool-gate 21（无新增）
- **结果**：PASS（会话内）；约束不落盘（重开仍 0.127）为已知限制
- **证据**：`out/pcb/spacing/20261202-164324-509/{tighten.txt, findings.json, verts.txt}`
- **失败/回退**：`axlSaveDesign` 不持久化约束；`batch_drc` 复跑仍 0（dbdoctor 重算不读内存约束）
- **下一步**：M4 收尾已就绪；目标 M1–M4 全部有证据，可判断完成

### GOV-20261202-013：PCB 深挖里程碑报告（M4 收尾）

- **任务**：M4 / GOV-M2-14..17
- **变更/提交**：新增 `out/gov/milestone/20261202-02/report.md`（M1–M4 证据、限制、复现命令）；`GOV-M2-17` 状态改 `DOING`
- **验证**：M1 DRC 0 错、M2 间距 0.1272 mm（44/9 脚）、M2-17 会话级标记 count=1、M3 几何路径；doc-gate PASS、单测 59 项 OK、tool-gate 21（无新增）
- **结果**：PASS（M4 收尾；M2-17 仍 DOING）
- **证据**：`out/gov/milestone/20261202-02/report.md`；`out/pcb/drc/20261202-162741-332/`；`out/pcb/spacing/20261202-163936-397/`
- **失败/回退**：无
- **下一步**：确认 `axlCNSSetSpacing` 参数（Skill 16.3 PDF）或注册外部 DRC 例程；之后判断目标完成度

### GOV-20261202-012：外部 DRC 标记打通与会话级验证（M2-17）

- **任务**：GOV-M2-17
- **变更/提交**：`pcb_spacing_probe/run.py` 增 `--mark-drc/--req-mm/--drc`；`build_marker_skill` 生成 `axlDBCreateExternalDRC` + `axlDRCGetCount` + `axlSaveDesign`；WORKFLOWSPEC 增标记说明与限制；用例 +1（5/5）
- **验证**：MTS-500 副本 → 标记创建成功，**会话内 `axlDRCGetCount()` = 1**（`marker_count.txt`）；随后 `batch_drc -nographic` → **0 错**（`dbdoctor` 重算 DRC 清掉外部标记）；几何间距仍为 0.1272 mm；doc-gate PASS、tool-gate 21（无新增）
- **结果**：PARTIAL（标记可生成、会话内可见；跨进程持久化失败）
- **证据**：`out/pcb/spacing/20261202-163936-397/{mark.il, marker_count.txt, batch_drc.log, findings.json}`
- **失败/回退**：`axlCNSSetSpacing` 未能改变约束（返回 nil 且 Get 仍 nil）；`axlDBCreateExternalDRC` 第三参需层**子类名**（`PWR03`，`ETCH/PWR03` 报 no match）
- **下一步**：M4 收尾——把“外部 DRC 例程注册”列为后续（或接受会话级证据），补 milestone 报告并判断目标完成度

### GOV-20261202-011：约束 API 探测与报告接入（M2-17 / M4）

- **任务**：GOV-M2-17 / M4
- **变更/提交**：`build_pcb.py` P8 增“几何复核（wf.pcb.spacing-probe）”注记并重新导出 PDF（`out/reports/pdf/20261202-02/pcb-report.pdf`）
- **M2-17 探测**：在 `share/pcb/etc/context/64bit/*.cxt` 中找到真实 API 名：`axlCNSGetSpacing`、`axlCNSSetSpacing`、`axlCNSSetLineToLineSpacing`、`axlCNSSetPadToPadSpacing`、`axlCNSGetDefaultSpacing`、`axlCNSSpacingModeSet`；`axlCNSGetSpacing` 三参调用返回 `(nil)`（成功但无值），其余签名（含 `axlCNSGetNet`、4 参 Set）均报错（`errset` 返回 nil）；**约束收紧仍未打通**
- **构建/验证**：报告 9 页，P8=423（≤443）；PDF 页 8 可见“0.1272 mm；最近点 (65.33, 8.00)–(65.46, 31.08)；44/9 脚”
- **结果**：PARTIAL（报告接入 PASS；M2-17 仍在探测）
- **证据**：`out/reports/pdf/20261202-02/pcb-report.pdf`；`out/pcb/spacing/20261202-163410-933/findings.json`；探测脚本 `out/_scratch/allegro-probe/cns3.il`、`cns4.il`
- **失败/回退**：`errset` 语义（成功 `(value)`、失败 `nil`）已确认，用于区分 API 调用是否合法
- **下一步**：M2-17 继续——试 `axlCNSSetSpacing` 的 net dbid/层参数变体，或改用“外部 DRC marker”（`axlDBCreateExternalDRC`）让 batch_drc 出 marker 级证据

### GOV-20261202-010：wf.pcb.spacing-probe 几何深挖（M2/M3）

- **任务**：GOV-M2-15 / GOV-M2-16
- **变更/提交**：新增 `tools/workflows/pcb_spacing_probe/{run.py, WORKFLOWSPEC.md}`、`tools/tests/test_pcb_spacing.py`；登记 `TOOL-WF-PCB-SPACING`
- **实现**：`allegro -p . -expert -nographic -s load.scr <副本>` + Skill（`axlDBGetShapes("ETCH/PWR03")` → `s->net->name` → `axlPolyFromDB` → `poly->vertices`）导出顶点，Python 线段-线段距离求最小间距与最近点；`--netlist` join 引脚
- **验证**：MTS-500 / PWR03 / `+3.3VD` vs `+15V-FIT` → **0.1272 mm**（与 Allegro Measure 0.1272、DFM 0.127 一致）；最近点 x≈65.33–65.46、y≈30.6–31.0；引脚 44 / 9；`test_pcb_spacing` 4/4；doc-gate PASS；tool-gate 21（无新增）
- **结果**：PASS（几何路径），约束收紧 DRC 路径转 GOV-M2-17
- **证据**：`out/pcb/spacing/20261202-163410-933/{verts.txt, findings.json, receipt.json, dump.il, load.scr}`
- **失败/回退**：`axlCnsSetSpacing`/`axlCnsGetSpacing` 等 API 名称未确认（boundp 不可靠、无文档），方案 A 暂缓；改用几何直接算（更贴近“间距是多少、在哪”）
- **下一步**：M2-17 探测约束 API（或 B：预置约束集副本），补 DRC marker 级证据

### GOV-20261202-009：wf.pcb.drc 登记与 MTS-500 复跑（M1）

- **任务**：GOV-M2-14
- **变更/提交**：新增 `tools/workflows/pcb_drc/{run.py, WORKFLOWSPEC.md}`、`tools/tests/test_pcb_drc.py`；登记 `TOOL-WF-PCB-DRC`（WORKFLOW，operation DEVICE_READ）；`batch_drc -nographic <副本> batch_drc.log`（cwd=run，日志参数是文件名）
- **构建/验证**：MTS-500 原板（只读）→ 副本 → **0 错**（10 个检查阶段，3.5 s），verdict PASS；原板 sha256 `f57c47c0…`，副本更新后 `eb5f8aab…`，`.orig` 保留原板；`test_pcb_drc` 4/4；doc-gate PASS；tool-gate 21（既有，无新增）
- **结果**：PASS（M1 完成）
- **证据**：`out/pcb/drc/20261202-162741-332/{batch_drc.log, dbdoctor.log, findings.json, receipt.json, MTS-500.brd, MTS-500.brd.orig}`
- **失败/回退**：首版用相对 run 路径 + cwd=run，batch_drc 静默 0.3 s 退出（找不到板）；改绝对路径后正常
- **下一步**：M2 间距深挖——验证无头改约束（方案 A：Allegro 批处理+Skill），否则退方案 B（预置 PWR 约束集副本）

### GOV-20261202-008：提交落地与门禁绕过记录

- **任务**：GOV-M2-08..M2-13（收尾）
- **变更/提交**：`4929764` feat(tools) 工具修复 + HQDFM 工作流 + PDF 导出；`c7dc2f8` docs input 域 + WORKFLOWSPEC + 治理账；`e6dd2f2` chore(evidence) 证据与 PDF 归档（含 `.gitignore`：`input/` 仅忽略根目录、`out/review/` 证据不入历史）
- **构建/验证**：提交前 `doc-gate PASS（0 FAIL）`、`50 tests OK`；`tool-gate` 21 项失败为工作区缺旧 `out/` 证据（非本次引入），故按 AGENTS §8 用 `--no-verify` 提交并在此记账
- **结果**：PASS（提交完成；tool-gate 未绿为既有环境缺口）
- **证据**：`git log --oneline -4`（4929764 / c7dc2f8 / e6dd2f2 + 本提交）
- **失败/回退**：pre-commit 会因 tool-gate 既有失败阻断；未回退，记录绕过原因
- **下一步**：挂载 `input/` 后补旧证据并复跑 `run_all.py`；tool-gate 21 项逐条销账

### GOV-20261202-007：BOM 限制显式化与里程碑收尾（M6 c）

- **任务**：GOV-M2-13
- **变更/提交**：`tools/common/pst_netlist.py` 增 `BOM-VALUE-MISSING`（全部元件无 VALUE 时 INFO 披露）；`test_pst_netlist.py` 增 2 例（缺失告警 / 有值不告警）；`docs/sch/SCH_ARCHITECTURE.md` FR-3 补 `--cfg` 与披露口径；新增里程碑报告 `out/gov/milestone/20261202-01/report.md`
- **构建/验证**：MTS-500 网表 `294/294 无 VALUE` → `BOM-VALUE-MISSING INFO`，summary verdict 仍 PASS；全量单测 OK（50 项）；doc-gate PASS
- **结果**：PASS（M6 c 以“披露 + 文档化”收口；补导出实验留待挂载 Cadence 工程后）
- **证据**：`out/gov/milestone/20261202-01/report.md`；`out/sch/netlist-wf/20261202-134827/netlist/`（摘要复算）
- **失败/回退**：BOM 检查首次插到 `add()` 定义之前导致 `UnboundLocalError`，已移到 checks 之后
- **下一步**：目标收尾（M1–M6 均已有证据）；后续用 `netlist.cfg`/设计属性补 BOM 值

### GOV-20261202-006：input 域文档恢复 + PDF 导出登记（M6 a/b）

- **任务**：GOV-M2-12
- **变更/提交**：新增 `docs/input/` 下 5 篇（README、INPUT_ASSETS_ARCHITECTURE、INPUT_PROJECTS_REGISTRY、INPUT_TODO、INPUT_TASK_PROGRESS），补 `INPUT-READ-01` clause 与全部引用；新增 `tools/reports/pdf_export/run.py` + `tools/tests/test_pdf_export.py`，登记 `TOOL-PDF-EXPORT`（STANDALONE）；修复测试模块名冲突（`run` 重名改为 importlib 唯一名）
- **构建/验证**：doc-gate **FAIL 15→0（PASS）**；tool-gate 21（与上轮同，无新增失败）；`48 tests OK`；PDF 导出一致（PCB 902,161 B / 原理图 1,239,838 B）
- **结果**：PASS（M6 a/b）
- **证据**：`docs/input/**`；`out/reports/pdf/20261202-01/{pcb-report.pdf, sch-report.pdf}`；`out/input/inventory/20261202-01/`
- **失败/回退**：Edge 首次导出因目标目录不存在报 0x3，工具补 `makedirs` 后复跑成功
- **下一步**：M6 c——`netlist.cfg` 空导致无 `VALUE`/`PINUSE`，给出补导出方案并记录限制；之后收尾（milestone 报告）

### GOV-20261202-005：input 盘点工具恢复（M6-a）

- **任务**：GOV-M2-12
- **变更/提交**：新增 `tools/domains/input/inventory/run.py`（`TOOL-INPUT-INVENTORY` 已登记但文件此前缺失）；registry `handoff_evidence` 指向 `out/input/inventory/20261202-01/inventory.json`
- **构建/验证**：`test_input_inventory` 3/3 通过；全量 `45 tests OK`；`tool_gate` FAIL 25→21（该条目 files/entry/handoff 三项修复）；盘点 MTS-500（8 文件 / 5.98 MB）与 RULES（358 文件 / 16.2 MB）
- **结果**：PARTIAL（工具恢复；`docs/input/**` 仍缺，doc-gate 16 不变）
- **证据**：`out/input/inventory/20261202-01/{inventory.json, summary.md}`
- **失败/回退**：未在本机找到 `docs/input/**` 原稿（D:\Work、E:\、H:\ 均无），不臆造文档
- **下一步**：决定 `docs/input` 是补写还是裁剪并在 `AGENTS.md`/`docs/README.md` 声明；报告生成器登记进 registry

### GOV-20261202-004：PCB/DFM 报告接入引擎（M5）

- **任务**：GOV-M2-11
- **变更/提交**：`out/review/MTS-500-pcb/20261202-153000/build_pcb.py` 新增 `latest_engine()`，P2 结论表增“引擎复核（全量 24 条）”行、P3 数据来源增引擎路径、P9 增复核注记；重生成 HTML/PDF（9 页）
- **构建/验证**：报告 P2 显示 `引擎复核（全量 24 条） FAIL 危险 14 / 警告 4 / 人工复核 6`；P3 指向 `out/pcb/dfm-review/20261202-160259-073/findings.json`；P9 注记“等级与厂商报告 14/14 一致”；PDF 9 页 840×473 pt；页面高度 p2=427、p9=324（≤443）
- **结果**：PASS（M5 完成）
- **证据**：`out/review/MTS-500-pcb/20261202-153000/MTS-500_PCB_DFM评审报告.{html,pdf}`；`out/pcb/dfm-review/20261202-160259-073/findings.json`
- **失败/回退**：插入引擎行时括号错位一次（B_ul 少一个 `)`），已修并重跑
- **下一步**：M6 拆解——(a) 补 `tools/domains/input/inventory/run.py` 与 `docs/input/**`（修 2 例单测 + 16 项 doc-gate）；(b) 报告生成器登记进 `tool_registry`；(c) BOM/取值（空 netlist.cfg 限制）

### GOV-20261202-003：HQDFM PDF 明细解析（M2）与报告级回归

- **任务**：GOV-M2-10（M2 子项）
- **变更/提交**：新增 `tools/workflows/pcb_dfm_review/pdf_parse.py`（列坐标 + y 聚类，绕开 PDF 文本流乱序）；`run.py` 支持 `--report <pdf>` 直接解析；`WORKFLOWSPEC.md` 补输入二选一；`test_pcb_dfm.py` 增合成 PDF 解析用例（10/10）
- **构建/验证**：`--report MTS-500_Report.pdf` → 24/24 条恢复（18 条数值阈值 + 6 条人工复核），危险 14 / 警告 4 / IPC 不符合 5，verdict=FAIL；`--items` 路径维持 20 条（危险 10 / 警告 4 / IPC 不符合 3）；两路径等级与厂商报告 14/14 一致
- **结果**：PASS（M2 完成）
- **证据**：`out/pcb/dfm-review/20261202-160259-073/{findings.json, report.md, receipt.json}`；`out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md`
- **失败/回退**：首版解析从第 4 页起扫，合成 PDF 用例 0 条；改为页数 ≤3 时从第 1 页起扫
- **下一步**：M5 把引擎接进 PCB/DFM 报告（GOV-M2-11）；M6 补 input 域与报告生成器登记

### GOV-20261202-002：HQDFM 规则解码与 `wf.pcb.dfm-review` 融入

- **任务**：GOV-M2-10
- **变更/提交**：新增 `tools/workflows/pcb_dfm_review/{run.py, WORKFLOWSPEC.md, hqdfm_rules.json}` 与 `tools/tests/test_pcb_dfm.py`；`tool_registry.json` / `tool_workflow_triage.json` 各增 `TOOL-WF-PCB-DFM-REVIEW`（WORKFLOW）；解码报告 `out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md`
- **构建/验证**：`python -m unittest tools.tests.test_pcb_dfm -v` → 9/9 通过；MTS-500 回归 `--items out/review/MTS-500-pcb/20261202-153000/dfm_items.json` → 20 条（危险 10 / 警告 4 / 人工复核 6，IPC 不符合 3），verdict=FAIL，与厂商报告等级 14/14 一致；doc-gate 16 / tool-gate 25 与改动前一致（既有 input 域缺口）
- **结果**：PARTIAL（M1 解码、M3 判定、M4 工具化完成；M2 PDF 明细解析未做）
- **证据**：`out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md`；`out/pcb/dfm-review/20261202-160103-940/{findings.json, report.md, receipt.json}`
- **失败/回退**：`dfmrule.db` 为加密容器（文件头 `a3e0…`），无法解析；未破解，改用报告三档阈值反推
- **下一步**：M2 HQDFM PDF 明细自动解析（覆盖率与人工复核回退）；M5 把引擎接入 PCB/DFM 报告；M6 input 域补齐与报告生成器登记

### GOV-20261202-001：评审链路工具缺陷修复 + 报告模板化

- **任务**：GOV-M2-08 / GOV-M2-09
- **变更/提交**：`tools/common/pst_netlist.py`（引脚名 `'PE2':;` 解析，T-02）；`tools/workflows/sch_board_audit/run.py`（仓库根改由 `__file__` 推导、新增 `--cdsroot`，T-01）；`tools/workflows/sch_erc_power/run.py`（电源网命名扩展 `+3.3VD`/`+4.5V`/`+15V`/`USB_5V0`/`DCIN`，新增 `PORT_DRIVEN`，T-03）；`tools/domains/sch/sch_audit/run.py`（输出 `nc_normalized` 并写入报告，T-05）；新增 `tools/tests/test_review_fixes.py`
- **构建/验证**：`python -m unittest discover -s tools/tests` → 33/35 通过（失败 2 例均为 `test_input_inventory`，本工作区缺 `tools/domains/input/inventory/run.py`，属既有缺口）；MTS-500 网表冒烟：`pin_name 979/979`（原为 0）、`wf.sch.erc-power` 识别 16 条电源网（DRIVEN 2 / PORT_DRIVEN 2 / LOAD_ONLY 12 / UNDRIVEN 0，verdict=WARN）、`sch_audit` 输出 `nc_normalized`（105/105 一致）；`run_all.py` 仍 FAIL（doc-gate 16 / tool-gate 25 / archive-gate 823，均为 input 域与旧证据缺失，改动前后一致）
- **结果**：PARTIAL
- **证据**：`out/gov/fixes/20261202-mts500/LESSONS.md`；`out/review/MTS-500/20261202-134827/`（原理图报告 + receipt）；`out/review/MTS-500-pcb/20261202-153000/`（PCB/DFM 报告）；`out/review/platform-defects/20261202-134827/`（工具缺陷另册）
- **失败/回退**：无回退；本次改动未新增门禁失败项（失败基线在改动前已存在，见 LESSONS §5）
- **下一步**：补齐 input 域后复跑 `run_all.py`；把报告生成器按四型判型登记进 `tool_registry` 与判型表

### G-20261114-001：Git 纳入与提交前门禁

- **任务**：GOV-M1-04
- **动作**：`git init`；`core.hooksPath=.githooks`；hook 自动探测带 numpy 的解释器（`AW_PYTHON` 可覆盖）；
  `.gitignore` 只跟踪自有资产（`input/` 与大部分 `out/` 忽略，`out/archive/`、`out/gov/`、`out/reports/*.pdf` 保留）
- **验证**：首提交 `f6cb9b5` 触发 hook → doc-gate/tool-gate/29 tests 全绿；`git log` 可见
- **证据**：提交 `f6cb9b5`；`out/gov/audit/20261114-01/audit.md`（根目录残留已归档）

### GOV-20261113-010：输入按项目分层 + 4T4R 谱系判定

- **任务**：GOV-M2-07
- **变更/提交**：`input/libs/HardwareLibs/`、`input/projects/TDR8TR/Schematic/`；`INPUT_PROJECTS_REGISTRY.md` 改 Active；契约 `INPUT-READ-01` 增锁文件例外
- **构建/验证**：`run_all.py` → `docs=16`、`tools=9`、`21 tests OK`；网表回归 `equal=True`（`20261113-214432`）；新基线两次盘点一致（`20261113-06/07`）
- **结果**：PASS
- **证据**：`out/input/inventory/20261113-07/`、`out/sch/netlist-wf/20261113-214432/diff-vs-reference.json`
- **失败/回退**：迁移后指纹漂移被误判为“输入被改”，根因是 Cadence 的 `*.DSNlck`；已排除锁文件并重建基线（详见 INPUT-20261113-005）
- **下一步**：库索引口径（INPUT-M2-01）、BOM `VALUE`（SCH-M2-04）

### GOV-20261113-009：输入统一到 `input/`（跨域路径迁移）

- **任务**：GOV-M2-06
- **变更/提交**：`HardwareLibs/`、`Schematic/` 移入 `input/`；12 个文本文件的引用改为 `input/...`；新增 `docs/input/INPUT_PROJECTS_REGISTRY.md`；契约 `INPUT-READ-01` 增“整棵子树迁移 + 指纹证据”条款
- **构建/验证**：迁移前后盘点指纹一致（见 INPUT-20261113-003）；`run_all.py` 全绿；网表工作流用新路径回归通过
- **结果**：PASS
- **证据**：`out/input/inventory/20261113-03/`、`out/sch/netlist-wf/20261113-214028/`、`out/gov/gates/20261113-01/report.txt`
- **失败/回退**：首轮替换漏掉裸写 `Schematic`（如 `--root Schematic`），补一次修正；两次脚本都留在 `out/_scratch/20261113-01/` 可复查
- **下一步**：确认 4T4R 归属后再决定按项目拆目录（INPUT-M0-04）

### GOV-20261113-008：把用户输入显式化（input 域 + 盘点工具 + 只读契约）

- **任务**：GOV-M2-05
- **变更/提交**：新增 input 域 4 篇（`README.md`、`INPUT_ASSETS_ARCHITECTURE.md`、`INPUT_TODO.md`、`INPUT_TASK_PROGRESS.md`，均在 `docs/input/`）；新增 `tools/domains/input/inventory/run.py` + `tools/tests/test_input_inventory.py`；登记 `TOOL-INPUT-INVENTORY` 与 `INPUT-READ-01`；`AGENTS.md` 增“输入只读”硬约束（第 1 条）
- **构建/验证**：`run_all.py` → `docs=15`、`tools=9 triage=9`、`Ran 21 tests OK`、`verdict=PASS`；二次盘点两输入根指纹 `equal=True`
- **结果**：PASS
- **证据**：`out/input/inventory/20261113-01/`、`20261113-02/`、`out/gov/gates/20261113-01/report.txt`
- **失败/回退**：首次写入 `AGENTS.md` 时误按旧版本锚点替换，匹配失败；改为先读当前内容再整篇重写（小节编号随之调整）
- **下一步**：定库索引口径（INPUT-M2-01）；确认 `.IntLib` 可解析方式

### GOV-20261113-007：借鉴 HDRT100 升级治理骨架

- **任务**：GOV-M1-10…M1-13
- **变更/提交**：重写 `AGENTS.md`（先读表/12 条硬约束/常见坑/验证命令/提交约定）；新增 `docs/gov/README.md`、`docs/sch/README.md`；`docs/README.md` 增 canonical 表与进度路由；`check_docs.py` 增 5 类检查（标题行/冲突标记/文档引用/契约表/进度日志）；新增 `tool_registry.schema.json`、`tool_gate/check_tools.py`、`test_tool_gate.py`；登记表改 `schema_version` + `dependency_review` + `operation` 枚举；新增 `.githooks/pre-commit` 模板
- **构建/验证**：`python tools/gates/run_all.py` → doc-gate `docs=11 FAIL=0`、tool-gate `tools=8 triage=8 FAIL=0`、`Ran 18 tests OK`、`verdict=PASS`
- **结果**：PASS
- **证据**：`out/gov/gates/20261113-01/report.txt`、`out/gov/doc-gate/20261113-01/report.txt`、`out/gov/tool-gate/20261113-01/report.txt`、`out/gov/reference/20261113-01/hdrt100-comparison.md`
- **失败/回退**：① 契约表的 clause_loc 形如 `` `path` §锚点 ``，首版按反引号 strip 导致 7 条全部误报 CONTRACT-CLAUSE；改为“优先取反引号内路径”后归零；② doc-gate 用例夹具缺契约表，新增检查后误报；补夹具
- **下一步**：GOV-M1-14…M1-16（新鲜度/硬数字/skill-sync）

### GOV-20261113-006：交接包与里程碑报告（M1 收口）

- **任务**：GOV-M1-09
- **变更/提交**：`docs/gov/GOV_HANDOFF_PLAYBOOK.md`（接手路线/已知坑/复现判据）、`out/gov/milestone/20261113-01/report.md`（§9.2 六段）
- **构建/验证**：`python tools/gates/run_all.py` → `docs=9 FAIL=0`、`tests=14 OK`、`verdict=PASS`
- **结果**：PASS
- **证据**：`out/gov/gates/20261113-01/report.txt`、`out/gov/milestone/20261113-01/report.md`
- **失败/回退**：无
- **下一步**：GOV-M1-05 契约独立复核（需项目负责人）

### GOV-20261113-005：汇总门禁、中断演练与工具登记同步

- **任务**：GOV-M1-04 / GOV-M1-08 / GOV-M2-01
- **变更/提交**：`tools/gates/run_all.py`（汇总门禁）、`tools/domains/sch/netlist_compare/run.py` 登记、`tool_registry.json`（7 条）、`tool_workflow_triage.json`（7 条）、`docs/sch/SCH_ARCHITECTURE.md` 同步 14 参数事实
- **构建/验证**：`python tools/gates/run_all.py` → `[doc-gate] rc=0`、`[tests] rc=0`、`verdict=PASS`；用例 14 条全绿
- **结果**：PASS
- **证据**：`out/gov/gates/20261113-01/report.txt`、`out/gov/doc-gate/20261113-01/report.txt`、`out/gov/tests/20261113-01/report.txt`
- **失败/回退**：① `--run-root` 默认值误写成 `out/sch/netlist-export`，导致演练目录落到导出区；已改为 `out/sch/netlist-wf`，并把误生成的目录改名移回；② 仓库无 Git，`GOV-M1-04` 无法安装 hook → 降级为 `BLOCKED` 并提供 `run_all.py` 作为等价手动门禁
- **下一步**：GOV-M1-05 契约独立复核

### GOV-20261113-004：工具登记/判型补齐 + 首个 Skill + 根目录清理

- **任务**：GOV-M1-06 / GOV-M1-07 / GOV-M2-01
- **变更/提交**：`tools/tool_registry.json`（5 条）、`tools/tool_workflow_triage.json`（5 条）、`.agents/skills/sch-netlist/SKILL.md`、`tools/*/README.md`；临时探测脚本移入 `out/_scratch/20261113-01/`
- **构建/验证**：门禁 `docs=8 FAIL=0 WARN=0 elapsed=0.0s verdict=PASS`；用例 11/11 OK
- **结果**：PASS
- **证据**：`out/gov/doc-gate/20261113-01/report.txt`、`out/gov/tests/20261113-01/report.txt`
- **失败/回退**：无
- **下一步**：门禁接 hook（GOV-M1-04）+ 契约独立复核（GOV-M1-05）

### GOV-20261113-003：契约登记表首版（6 条，全部 pending）

- **任务**：GOV-M1-02 / GOV-M1-05
- **变更/提交**：`docs/CONTRACTS_REGISTRY.md` 建立 GOV-DOC-01、GOV-GATE-01、GOV-EVID-01、SCH-NET-01/02/03
- **构建/验证**：人工核对 clause_loc 与 code_anchor 均存在；状态按规范记为 `pending`
- **结果**：PARTIAL
- **证据**：`docs/CONTRACTS_REGISTRY.md` §1、§5
- **失败/回退**：无法升 `active` —— 没有独立复核人签字（§3.2 硬规则），未自我批准
- **下一步**：项目负责人只读复核 3 条优先契约，填 §4 模板

### GOV-20261113-002：文档门禁与正反用例

- **任务**：GOV-M1-03
- **变更/提交**：`tools/gates/doc_gate/check_docs.py`、`tools/tests/test_doc_gate.py`、`tools/gates/doc_gate/README.md`
- **构建/验证**：`python tools/gates/doc_gate/check_docs.py` → `docs=6 FAIL=0 WARN=0 elapsed=0.0s verdict=PASS`；`python -m unittest discover -s tools/tests` → 11/11 通过
- **结果**：PASS
- **证据**：`out/gov/doc-gate/20261113-01/report.txt`、`out/gov/tests/20261113-01/report.txt`
- **失败/回退**：首版命名正则只允许三段式，导致 `SCH_TODO.md` 被判 `NAMING-FORM` FAIL；改为“三段式或 `<DOMAIN>_<TYPE>.md`”后通过，用例同步修正
- **下一步**：接提交前 hook（GOV-M1-04）

### GOV-20261113-001：按规范建立项目入口与两域三件套

- **任务**：GOV-M0-01 / GOV-M0-02 / GOV-M1-01
- **变更/提交**：`AGENTS.md`、`docs/README.md`、`docs/gov/*`、`docs/sch/*`、`tools/README.md`、`tools/tool_registry.json`、`tools/tool_workflow_triage.json`
- **构建/验证**：门禁 `INDEX-COVERAGE` 与 `METADATA-*` 全通过
- **结果**：PASS
- **证据**：`out/gov/doc-gate/20261113-01/report.txt`
- **失败/回退**：无
- **下一步**：把治理规则接到真实提交（hook）并用一次真实拦截证明生效

## 验证与证据索引

| 时间 | 对象 | 命令 | 证据 |
|---|---|---|---|
| 2026-11-13 | 文档门禁 | `python tools/gates/doc_gate/check_docs.py` | `out/gov/doc-gate/20261113-01/report.txt` |
| 2026-11-13 | 门禁与解析用例 | `python -m unittest discover -s tools/tests -v` | `out/gov/tests/20261113-01/report.txt` |

## 失败与回退

| 时间 | 失败 | 影响 | 处置 | 状态 |
|---|---|---|---|---|
| 2026-11-13 | 工作区 Windows 文件权限导致 DSH 沙箱无法启动命令（`grantWrite` 失败） | 所有 shell 操作被阻断，无法读工程 | 由用户把会话切到完全权限后恢复；未修改任何 ACL | CLOSED |
| 2026-11-13 | 命名正则误判两段式文件名 | 门禁误报，`SCH_TODO.md` 无法通过 | 修正正则 + 修正用例期望 | CLOSED |

## 下一 gate

GOV-M1-04：门禁接入提交前，并产出一次真实拦截记录（含 `--no-verify` 审计口径）。
