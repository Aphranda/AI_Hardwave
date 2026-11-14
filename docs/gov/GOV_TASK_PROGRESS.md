# GOV 任务进度

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_TASK_PROGRESS.md`
Related: `docs/gov/GOV_TODO.md`, `docs/gov/GOV_ARCHITECTURE.md`, `out/gov/`
Last updated: 2026-11-13

## 文档接口

只追加的执行证据日志；不冻结契约、不替代 TODO 状态、不改写旧失败。
新条目写在“当前 checkpoint”之后，按时间倒序（最新在上）。
单文件上限 200 KB，超过后最旧连续段归档到 `legacy/gov/`。

### G-20261114-001：Git 纳入与提交前门禁

- **任务**：GOV-M1-04
- **动作**：`git init`；`core.hooksPath=.githooks`；hook 自动探测带 numpy 的解释器（`AW_PYTHON` 可覆盖）；
  `.gitignore` 只跟踪自有资产（`input/` 与大部分 `out/` 忽略，`out/archive/`、`out/gov/`、`out/reports/*.pdf` 保留）
- **验证**：首提交 `f6cb9b5` 触发 hook → doc-gate/tool-gate/29 tests 全绿；`git log` 可见
- **证据**：提交 `f6cb9b5`；`out/gov/audit/20261114-01/audit.md`（根目录残留已归档）

## 当前 checkpoint

GOV-M1 主体完成：入口、索引、两域三件套、契约登记表、只读门禁与正反用例均已落地并跑通。
阻塞：契约仍为 `pending`（缺独立复核）；门禁未接提交前。

## 记录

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
