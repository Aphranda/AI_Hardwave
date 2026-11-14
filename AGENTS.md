# Agent 常设命令（AI_Hardwave）

Status: Active
Domain: gov
Canonical: `AGENTS.md`
Related: `docs/README.md`, `docs/gov/GOV_ARCHITECTURE.md`, `docs/input/INPUT_ASSETS_ARCHITECTURE.md`
Last updated: 2026-11-14

本文件是仓库唯一入口。**任何 AI/人动手前先读 §0**；违反约束由门禁拦截。
结构借鉴 HDRT100（`D:\Work\HDRT100\AGENTS.md`），规则按本项目裁剪。

## 0. 先读（改文档/改工具前必须）

| 文件 | 内容 |
|---|---|
| `docs/README.md` | 总索引：域入口、canonical 表、进度路由 |
| `docs/input/INPUT_ASSETS_ARCHITECTURE.md` | 输入边界：哪些目录只读、指纹与失败处理 |
| `docs/gov/GOV_ARCHITECTURE.md` | 治理语义：边界、owner、失败与恢复、验证映射 |
| `docs/CONTRACTS_REGISTRY.md` | 契约登记表（唯一事实源），门禁会校验锚点 |
| `docs/sch/SCH_ARCHITECTURE.md` | 网表链路：14 参数、失败模式、不变量 |
| `docs/gov/GOV_HANDOFF_PLAYBOOK.md` | 接手路线、已知坑、复现判据 |

## 1. 体系（30 秒）

```
输入：input/libs/HardwareLibs/、input/projects/TDR8TR/Schematic/（只读，指纹可复核）
事实线：AGENTS.md → 域 *_ARCHITECTURE.md → CONTRACTS_REGISTRY.md
状态线：域 *_TODO.md（task ID + 状态 + 退出门禁）
证据线：域 *_TASK_PROGRESS.md（只追加）+ out/<task>/<run-id>/
执行线：tools/domains/**、tools/workflows/**、tools/gates/**
门禁：run_all.py = doc-gate + tool-gate + 用例，任一 FAIL 阻断
```

## 2. 这个项目是什么

用户给定的输入只有两个目录（**只读**，详见 `docs/input/`）：

| 输入 | 内容 | 规模（快照，以 `out/input/inventory/<run-id>/` 为准） |
|---|---|---|
| `input/libs/HardwareLibs/` | Allegro `.dra/.psm`、Altium `.IntLib/.PcbLib/.SchLib`、PC 模型 `.pad`、ADS 模型 `.mdd/.atf`、STEP、Gerber 模板 | 10,760 文件 / 2,285.3 MB |
| `input/projects/TDR8TR/Schematic/` | `.DSN`、`.opj`、`.brd`、参考网表 `pst*.dat`、Gerber、PDF、PSpice/ADS 模型 | 422 文件 / 2,349.9 MB |

其余（`tools/`、`docs/`、`out/`）都是本仓库自有资产。目标：用脚本 + 文件驱动 Cadence，把输入变成
可复跑、可审计的数据与检查；首个链路是 `.DSN` → 网表 → 结构化 JSON（见 `docs/sch/`）。

事实边界（已验证，2026-11-13，数字为快照）：

- 环境：Cadence SPB 24.1 在 `D:\Hardware\Cadence\SPB_24.1`（另有 25.1）
- 设计：`input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN`（12,930,560 B）
- 参考网表：`input/projects/TDR8TR/Schematic/allegro/pst*.dat`（2026-03-26，PSTWRITER 24.1.0）
- 无 GUI 导出：可用，单次约 5.5 s，与参考网表逐项一致

## 3. 硬约束（违反 = 门禁 FAIL）

1. **输入只读**：`input/libs/HardwareLibs/`、`input/projects/TDR8TR/Schematic/` 不得写入、改名、删除；不复制进 `out/` 当事实源。
2. **5 字段元数据**（Status/Domain/Canonical/Related/Last updated）在标题后 7 行内，顺序固定；`Canonical` 必须等于自身路径。
3. **第一行必须是一级标题** `# 标题`；文档中不得出现冲突标记。
4. **新 .md 必须命名合规**（`<DOMAIN>_<SUBJECT>_<TYPE>.md` 或 `<DOMAIN>_<TYPE>.md`），并在 `docs/README.md` 加索引行。
5. **文档里引用的 `docs/**.md` 必须真实存在**（代码块、表格中的引用同样校验）。
6. **契约不可物理删除**，只能转 `superseded`；状态只能 `pending/active/superseded/VIOLATED`。
7. **`pending` 不得写成 `active` 或 ✅**；没有独立复核记录不得升 `active`。
8. **`*_TASK_PROGRESS.md` ≤200KB**，条目按日期倒排（新的在上），必须有 `## 当前 checkpoint`；超限只归档最旧条目。
9. **临时内容（评审快照/草稿）不得登记为契约**，放 `out/` 或 `docs/**/reviews/` 并标 `Status: Draft`。
10. **证据只追加**：新运行用新 run-id，不覆盖旧失败。
11. **禁止回滚/删除/覆盖既有证据**；确需撤销先归档并说明。
12. **不手改二进制**：`.DSN`/`.brd` 只经 Cadence 工具读写；写设计前必须复制带时间戳副本。
13. **工具先判型再使用**：`tools/tool_registry.json` + `tools/tool_workflow_triage.json` 缺一行即不得进入依赖。
14. **只归档，不删除、不回滚**：任何文件不得物理删除，也不得回退到旧内容。需要撤下时移到 `out/archive/<原相对路径>`，并在原处留一行说明；`archive-gate` 按 `docs/gov/ARCHIVE_MANIFEST.json` 校验，清单内文件消失即 FAIL，受保护文件（输入/契约/章程）内容变化即 FAIL。

## 4. 改东西的流程

- **改文档**：改语义 → 更新 `Last updated` → `python tools/gates/run_all.py` 全绿。
- **改契约**：先在 `CONTRACTS_REGISTRY.md` 登记/改状态 → 跑门禁（会校验 clause 文件与 code_anchor）→ 升级时附独立复核单。
- **改工具**：先判型 → 登记（schema 见 `tools/tool_registry.schema.json`）→ 补用例 → 跑 `run_all.py`。
- **跑链路**：`python tools/workflows/sch_netlist/run.py --design <DSN>`，产物进 `out/sch/netlist-wf/<run-id>/`。
- **盘点输入**：`python tools/domains/input/inventory/run.py --root input/libs/HardwareLibs --root input/projects/TDR8TR/Schematic --out out/input/inventory/<run-id>`。

## 5. 常见坑

- 元数据窗口：额外字段会挤掉必填 5 项，必须放最前。
- `code_anchor` 必须是真实文件（曾把 `orDb_Dll_Tcl64.dll` 写到 `tools\capture`，实际在 `tools\bin`）。
- 导出参数：`orExecutePst` 必须 14 个参数且 `partTypeLength=255`，否则长网络名被截断。
- 一个 `tclsh` 进程只能导出一次（第二次 `0xC0000409`）。
- `pstchip.dat` 没有 `VALUE`：BOM 取不到，别拿网表当 BOM。
- Capture 导出会写 `.DSNlck`；`wf.sch.netlist-export` 收尾自动归档到 `out/archive/dsnlck/<run-id>/`，并记入 `receipt.byproducts`（见 `docs/input/INPUT_ASSETS_ARCHITECTURE.md` 副产物处置）。
- 输入目录里有大量历史版本（45 个 `.brd`、4 个 `.DSN`）：`TDR_4T4R_*` 是 8TR 的中间版本，不是独立项目；canonical 只有一份（见 `docs/input/INPUT_PROJECTS_REGISTRY.md`）。
- 仓库已纳入 Git：`core.hooksPath=.githooks`，提交前自动跑 doc-gate/tool-gate/tests；也可手动跑 `run_all.py`（含 archive-gate）。hook 需带 numpy 的解释器，可用 `AW_PYTHON` 指定。

## 6. 验证命令（改完必跑）

```powershell
python tools/gates/run_all.py
python tools/gates/doc_gate/check_docs.py
python tools/gates/tool_gate/check_tools.py
python -m unittest discover -s tools/tests -v
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/<run>/netlist
sh .githooks/pre-commit   # 仅在 git init 后可用（模板已备）
```

## 7. 当前状态（不手写条数，以登记表为准）

- 契约：见 `docs/CONTRACTS_REGISTRY.md`，目前全部 `pending`（缺独立复核，`GOV-M1-05`）。
- 工具：`tools/tool_registry.json` 与判型表条目一一对应，由 `TOOL-GATE-TOOLS` 校验。
- 链路：网表导出与 2026-03 GUI 产物逐项一致（`netlist_compare` `equal=True`）。
- 输入：已按 `libs/` + `projects/TDR8TR/` 分层，指纹基线在 `out/input/inventory/20261113-07/`（锁文件已排除）。
- 阻塞：`SCH-M2-04`（BOM/`VALUE`）、`SCH-M2-03`（PCB 侧）；Git 已纳入（`GOV-M1-04` DONE）。

## 8. 提交约定

- 文档/契约变更与代码变更**分离提交**。
- 提交信息带 `contract_id`（若改契约）或 run-id（若带证据）。
- 允许绕过门禁，但必须写日志并每周审计（无 Git 阶段先在进度日志记录）。

## 9. 长期目标里程碑汇报

六段模板与硬规则见 `out/gov/milestone/20261113-01/report.md` 的用法；每次续轮第一段必须“复议上轮下一步”，
用本轮新证据判定成立/部分成立/不成立，不得复述上轮结论。门禁 ❌ 不进入下一子项。
