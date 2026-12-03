# GOV 待办

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_TODO.md`
Related: `docs/gov/GOV_ARCHITECTURE.md`, `docs/gov/GOV_TASK_PROGRESS.md`, `docs/sch/SCH_TODO.md`
Last updated: 2026-12-02

## 文档接口与状态规则

本文件只写治理域的里程碑与任务状态，不写语义（进架构）、不写单次结果（进进度日志）。
状态枚举：`TODO` / `DOING` / `BLOCKED` / `DONE`；`DONE` 必须有证据路径。
task ID 稳定，格式 `GOV-M<里程碑>-<NN>`。

## 已有基线

- 规范来源：`STANDARDS_PROJECT_MANAGEMENT_SYSTEM_ARCHITECTURE(1).docx` v1.0（2026-11-06）已读并裁剪。
- M0 基线盘点完成：仓库为 Cadence 工程 + 器件库，包含 `.DSN`、`.brd`、Gerber、ADS 模型。
- 入口 `AGENTS.md`、索引 `docs/README.md`、两域三件套、契约登记表已建立。
- 门禁 `tools/gates/doc_gate/check_docs.py` 与 6 条正反用例已通过。

## 当前主线

M1：把文档与契约从“已建立”推进到“可机检、被真实使用”，并让每个结论都能追到证据。

## 里程碑总览

| 里程碑 | 目标 | 退出门禁 |
|---|---|---|
| GOV-M0 基线 | 盘点、选点、建入口 | 知道有什么、缺什么 |
| GOV-M1 文档与契约 | 元数据/索引/契约可机检 | 新文档 100% 过门禁，≥3 条契约登记 |
| GOV-M2 工具与工作流 | 工具登记 + 判型 + 1 条可恢复 workflow | 试点流程可中断恢复、有 receipt |
| GOV-M3 协作与评审 | 角色/写域/独立复核 | 关键改动有独立复核记录 |
| GOV-M4 规模化 | 度量与审计节奏 | 门禁不靠人盯 |

## 分阶段任务

| ID | 任务 | 状态 | 完成或退出门禁 |
|---|---|---|---|
| GOV-M0-01 | 读规范并裁剪出本项目范围 | DONE | `GOV_ARCHITECTURE.md` §范围与边界 |
| GOV-M0-02 | 建 `AGENTS.md` 入口与 `docs/README.md` 索引 | DONE | 门禁 `INDEX-COVERAGE` 通过 |
| GOV-M1-01 | 建立 gov/sch 两域三件套 | DONE | 6 份文档过元数据检查 |
| GOV-M1-02 | 契约登记表首版（≥3 条） | DONE | 每条有 clause_loc + code_anchor + check |
| GOV-M1-03 | 文档门禁 + 正反用例 | DONE | `tools/tests/test_doc_gate.py` 6/6 通过 |
| GOV-M1-04 | 门禁接入提交前（pre-commit 或等价） | DONE | Git 已初始化；`core.hooksPath=.githooks`，hook 自动选带 numpy 的解释器（可用 `AW_PYTHON` 覆盖）；首提交 `f6cb9b5` 通过 |
| GOV-M1-05 | 契约独立复核（3 条 pending → active/VIOLATED） | TODO | 复核单含证据与结论 |
| GOV-M1-06 | 首个 Skill（`sch-netlist`）落地并指针化 | DONE | `.agents/skills/sch-netlist/SKILL.md` 只指权威、命令可跑 |
| GOV-M1-07 | 根目录清理：临时脚本移入 `out/_scratch/` | DONE | 根目录只剩入口、总索引来源、规范原文 |
| GOV-M1-08 | 汇总门禁 `run_all.py`（文档门禁 + 用例） | DONE | `python tools/gates/run_all.py` → `verdict=PASS`，退出码 0 |
| GOV-M1-09 | 交接包（接手路线/已知坑/复现判据） | DONE | `docs/gov/GOV_HANDOFF_PLAYBOOK.md` 6 段齐全 |
| GOV-M1-10 | 门禁增强：契约锚点、文档引用、冲突标记、进度日志 | DONE | `check_docs.py` 新增 5 类检查，门禁全绿 |
| GOV-M1-11 | 域入口 README + 索引 canonical/进度路由表 | DONE | `docs/gov/README.md`、`docs/sch/README.md`、`docs/README.md` §2/§3/§5 |
| GOV-M1-12 | 工具登记 schema + 工具门禁 | DONE | `tool_registry.schema.json`、`tools/gates/tool_gate/check_tools.py`、`test_tool_gate.py` |
| GOV-M1-13 | pre-commit 模板（按改动分类路由） | DONE | `.githooks/pre-commit`；待 `git init` 后激活 |
| GOV-M1-14 | 新鲜度检查：契约冻结后顶层文档 7 天内刷新 | TODO | 借鉴 HDRT100 环1；门禁新增 FRESHNESS 检查 |
| GOV-M1-15 | 硬数字校验：文档常量须登记或标“快照” | TODO | 借鉴 HDRT100 `--constants` |
| GOV-M1-16 | Skill 与权威同步检查（skill-sync） | TODO | 借鉴 HDRT100；冲突时修 skill |
| GOV-M2-01 | 工具登记 + 四型判型覆盖 | DONE | `tools/tool_registry.json` 5 条、`tool_workflow_triage.json` 5 条，入口一一对应 |
| GOV-M2-02 | 网表 workflow 可中断恢复 | DONE | `out/sch/netlist-wf/<run>/receipt.json` |
| GOV-M2-03 | workflow 恢复演练（中断后续跑） | DONE | 完成态续跑 + 输入不匹配拒绝，见 `SCH_TASK_PROGRESS.md` SCH-20261113-005 |
| GOV-M2-05 | 输入域三件套 + 只读契约 + 盘点工具 | DONE | `docs/input/**` 4 篇、`TOOL-INPUT-INVENTORY`、`INPUT-READ-01`，二次盘点指纹 `equal=True` |
| GOV-M2-06 | 输入统一到 `input/` + 项目映射清单 | DONE | 迁移前后指纹一致；见 INPUT-20261113-003 |
| GOV-M2-07 | 输入按项目分层（libs / projects/TDR8TR）+ 4T4R 谱系判定 | DONE | `INPUT_PROJECTS_REGISTRY.md` Active；网表回归 `equal=True`；见 INPUT-20261113-004/005 |
| GOV-M2-08 | 评审链路工具缺陷修复（T-01/02/03/05）+ 回归用例 | DONE | `tools/tests/test_review_fixes.py`；经验见 `out/gov/fixes/20261202-mts500/LESSONS.md` |
| GOV-M2-09 | 评审报告模板化（HTML/PDF）与 DFM×RULES 对比 | DONE | `out/review/MTS-500/20261202-134827/`、`out/review/MTS-500-pcb/20261202-153000/` |
| GOV-M2-10 | HQDFM 规则解码 + `wf.pcb.dfm-review` 融入 | DONE | `tools/workflows/pcb_dfm_review/`、`out/pcb/hqdfm-decode/20261202-1/HQDFM_RULES.md`、`out/pcb/dfm-review/20261202-160259-073/` |
| GOV-M2-11 | PCB/DFM 报告接入 `wf.pcb.dfm-review`（M5） | DONE | `out/review/MTS-500-pcb/20261202-153000/`（P2/P3/P9 引用 `out/pcb/dfm-review/20261202-160259-073/findings.json`；HTML/PDF 9 页） |
| GOV-M2-12 | 平台加固（M6 a/b）：input 文档与工具、HTML→PDF 导出登记 | DONE | `docs/input/**` 5 篇（doc-gate PASS 0）、`tools/domains/input/inventory/run.py`、`TOOL-PDF-EXPORT`、`out/reports/pdf/20261202-01/` |
| GOV-M2-13 | 平台加固（M6 c）：BOM/取值限制（空 `netlist.cfg` 无 `VALUE`/`PINUSE`） | DONE | `netlist_read` 增 `BOM-VALUE-MISSING`（INFO）+ 单测；`SCH_ARCHITECTURE.md` FR-3 补 `--cfg` 与披露；里程碑报告 `out/gov/milestone/20261202-01/report.md` |
| GOV-M2-14 | DRC 能力登记：`wf.pcb.drc`（`dbdoctor`/`batch_drc` 批处理，解析日志 → JSON） | DONE | `out/pcb/drc/20261202-162741-332/`（MTS-500 副本 0 错）；registry/triage/WORKFLOWSPEC/用例齐 |
| GOV-M2-15 | 内层间距深挖：`wf.pcb.spacing-probe`（几何路径） | DONE | `out/pcb/spacing/20261202-163410-933/`：PWR03 上 `+3.3VD` vs `+15V-FIT` = **0.1272 mm**（最近点 x≈65.33–65.46、y≈30.6–31.0），引脚 44/9；registry/triage/WORKFLOWSPEC/用例齐 |
| GOV-M2-16 | 几何级分析预研：IPC-2581/ODB++ 或 Gerber 抽取 + 异网距离计算 | DONE | 已用 Skill `axlPolyFromDB` 顶点抽取 + 线段距离验证（见 M2-15）；IPC-2581 路径作为后续可选 |
| GOV-M2-17 | 约束收紧 DRC 路径（方案 A/B）：探测 `axlCNS*` API / 预置约束集副本 | DONE | `out/pcb/spacing/20261202-164324-509/tighten.txt`：默认 0.127 → 收紧 0.5 → **DRC 11 条**（会话内 `axlDRCUpdate`）；约束不落盘（重开仍 0.127），跨进程需另存约束集 |
| GOV-M2-18 | 分割面处置清单：sweep + triage → `TRIAGE.md` | DONE | `out/pcb/spacing/20261202-171710-167/TRIAGE.md`（13 对，含电压/缺口/引脚/建议） |
| GOV-M2-19 | 多层扫描：GND02 / BOTTOM 的 subnet 与最低间距 | DONE | `out/pcb/spacing/20261202-171853-238/`：GND02 2 对（DGND/PGND 0.2184）、BOTTOM 9 对（+15V-FIT/AGND 0.1272 等） |
| GOV-M2-20 | 约束持久化：预置约束集副本 / 保存 cset | DONE | `out/pcb/spacing/20261202-172142-385/`：收紧 0.5 → `axlSaveDesign` 写盘 → `batch_drc` 复现 **11 条**（`findings.tighten.drc_errors=11`） |
| GOV-M2-21 | 报告联动：处置清单页/建议段 | DONE | 报告 P9 增“间距扫描（多层）”建议条（含 BOTTOM `+15V-FIT/AGND` 0.1272），PDF `out/reports/pdf/20261202-04/` |
| GOV-M2-22 | 跨分割检查 `wf.pcb.ground-split`（地桥/跨分割网络/桥距离） | DONE | `out/pcb/ground-split/20261202-185453-679/`：地桥 FB14/FB6/Z1；跨分割 31 条（信号 28/电源 2/NC 1） |
| GOV-M2-23 | 连接器 TVS/ESD 检查 `wf.pcb.connector-protection` | DONE | `out/pcb/connector-protection/20261203-145757-755/`：6 连接器 / 75 信号 / 21 有保护 / 54 未保护（J4/J5 差分对、J2 SWD、U12 FPC 43 条） |
| GOV-M3-01 | 写域与角色表落地到评审单模板 | TODO | `docs/gov/GOV_*_REVIEW.md` 模板存在且用过一次 |
| GOV-M4-01 | 度量脚本（新鲜度/契约覆盖/门禁通过率） | TODO | 只读脚本 + 首份月度报告 |

## 当前阻塞

1. **独立复核人缺失**：契约仍为 `pending`，按规范 §3.2 不能升 `active`。需要项目负责人以只读方式复核并签字。
2. ~~门禁未接提交~~：已 git init + `core.hooksPath=.githooks`，hook 跑 doc/tool/tests（`GOV-M1-04` DONE）。

## 完成定义

一个 GOV 任务算完成，必须同时满足：

- 产物存在且路径写进本表；
- 证据在 `out/gov/<task>/<run-id>/` 或 `docs/gov/GOV_TASK_PROGRESS.md` 可追；
- 相关索引/契约已同步；
- 若改变语义，先改 `GOV_ARCHITECTURE.md` 并登记契约。
