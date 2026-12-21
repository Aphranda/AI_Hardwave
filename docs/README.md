# AI_Hardwave 文档总索引

Status: Active
Domain: gov
Canonical: `docs/README.md`
Related: `AGENTS.md`, `docs/CONTRACTS_REGISTRY.md`, `docs/gov/GOV_ARCHITECTURE.md`
Last updated: 2026-12-21

本文件是唯一的文档索引：任何受治文档新增、改名、移动、归档，必须在同一次变更里更新本表。
索引只有一个写者（主控），其他角色通过提交请求变更。结构借鉴 HDRT100 的 `docs/README.md`。

## 1. 先读什么

[仓库首页与图示评审快速入口](../README.md) 可查看 DSN 预检、复核清单出图和事件监听的命令。

1. `AGENTS.md` —— 项目入口、权威顺序、硬规则
2. 本文件 —— 找到当前的事实、owner、下一步
3. 对应域的 `*_ARCHITECTURE.md`（稳定语义）→ `*_TODO.md`（状态）→ `*_TASK_PROGRESS.md`（证据）

## 2. 域目录入口

| 目录 | 入口 | 当前作用 |
|---|---|---|
| `docs/` | `docs/README.md` | 总索引、契约登记、路由 |
| `docs/gov/` | `docs/gov/README.md` | 治理：文档/契约/工具/门禁/交接 |
| `docs/input/` | `docs/input/README.md` | 输入资产：`input/libs/HardwareLibs/`、`input/projects/TDR8TR/Schematic/` 的边界与盘点 |
| `docs/sch/` | `docs/sch/README.md` | 原理图网表链路：导出、读取、比对 |
| `docs/review/` | `docs/review/README.md` | 原理图审查域：判据、任务、证据与报告 |

## 3. Canonical 主文档

| 领域 | canonical | 说明 |
|---|---|---|
| GOVERNANCE | `docs/gov/GOV_ARCHITECTURE.md` | 治理体系落点、owner、不变量、失败与恢复、验证映射 |
| INPUTS | `docs/input/INPUT_ASSETS_ARCHITECTURE.md` | 输入边界（只读）、清单快照、指纹与失败处理 |
| CONTRACTS | `docs/CONTRACTS_REGISTRY.md` | 跨边界承诺唯一事实源；门禁校验 clause 与 anchor |
| REVIEW | `docs/review/REVIEW_ARCHITECTURE.md` | 审查域范围、判据来源、verdict 语义、输出 |
| SCHEDULE | `docs/sch/SCH_ARCHITECTURE.md` | `.DSN` → 网表 → JSON 的边界、参数、不变量与失败模式 |
| HANDOVER | `docs/gov/GOV_HANDOFF_PLAYBOOK.md` | 接手路线、已知坑、复现判据 |
| WORKFLOW | `tools/workflows/sch_netlist/WORKFLOWSPEC.md` | `wf.sch.netlist-export` 的 WorkflowSpec（非文档域） |
| TOOLS | `tools/tool_registry.json` | 工具身份登记（schema 见 `tools/tool_registry.schema.json`） |
| TRIAGE | `tools/tool_workflow_triage.json` | 工具四型判型 |

## 4. 受治文档清单

| 路径 | 类型 | 唯一职责 |
|---|---|---|
| `AGENTS.md` | 入口 | 权威顺序、硬约束与路由 |
| `docs/README.md` | 索引 | 全库导航与覆盖 |
| `docs/CONTRACTS_REGISTRY.md` | 登记表 | 跨边界承诺（唯一事实源） |
| `docs/gov/README.md` | 域入口 | 治理域导航 |
| `docs/gov/GOV_ARCHITECTURE.md` | 稳定语义 | 治理体系与本项目落点 |
| `docs/gov/GOV_TODO.md` | 计划状态 | 治理侧里程碑与任务 |
| `docs/gov/GOV_TASK_PROGRESS.md` | 执行证据 | 治理侧只追加日志 |
| `docs/gov/GOV_HANDOFF_PLAYBOOK.md` | 交接包 | 接手路线、已知坑、复现判据 |
| `docs/input/README.md` | 域入口 | 输入域导航与红线 |
| `docs/input/INPUT_ASSETS_ARCHITECTURE.md` | 稳定语义 | 输入清单、只读不变量、失败与验证 |
| `docs/input/INPUT_PROJECTS_REGISTRY.md` | 项目映射 | 项目 ↔ 输入路径 ↔ canonical 设计/板图 |
| `docs/input/INPUT_TODO.md` | 计划状态 | 输入侧里程碑与任务 |
| `docs/input/INPUT_TASK_PROGRESS.md` | 执行证据 | 输入盘点与指纹记录 |
| `docs/sch/README.md` | 域入口 | 网表域导航 |
| `docs/sch/SCH_ARCHITECTURE.md` | 稳定语义 | 网表链路结构与失败边界 |
| `docs/sch/SCH_TODO.md` | 计划状态 | 网表域里程碑与任务 |
| `docs/sch/SCH_TASK_PROGRESS.md` | 执行证据 | 网表域证据索引 |
| `docs/review/README.md` | 域入口 | 审查域导航与边界 |
| `docs/review/REVIEW_ARCHITECTURE.md` | 稳定语义 | 审查范围、判据来源、verdict 语义、输出 |
| `docs/review/versiondiff/README.md` | 子域：版本审图（Draft） |
| `docs/review/polarity/README.md` | 子域：差分极性 |
| `docs/review/board/README.md` | 子域：图↔板一致性 |
| `docs/review/pcb/README.md` | 子域：PCB 审查（占位） |
| `docs/review/REVIEW_TODO.md` | 计划状态 | 审查域里程碑与任务状态 |
| `docs/review/REVIEW_TASK_PROGRESS.md` | 执行证据 | 审查域只追加日志 |

## 5. 进度记录路由

| 领域 | 进度入口 | 规则 |
|---|---|---|
| GOVERNANCE | `docs/gov/GOV_TASK_PROGRESS.md` | 治理、门禁、契约登记的执行证据写入本文件 |
| SCHEMATIC | `docs/sch/SCH_TASK_PROGRESS.md` | 网表导出/读取/比对的运行证据写入本文件 |
| INPUTS | `docs/input/INPUT_TASK_PROGRESS.md` | 输入盘点、指纹与只读核验写入本文件 |
| 其他领域 | 新建 `<DOMAIN>_TASK_PROGRESS.md` | 先建三件套再开工，不追加到别域日志 |

## 6. 非文档资产

| 路径 | 说明 |
|---|---|
| `tools/tool_registry.json` | 工具身份登记 |
| `tools/tool_workflow_triage.json` | 工具四型判型 |
| `tools/README.md` | 工具导航 |
| `.agents/skills/sch-netlist/SKILL.md` | 网表导出/读取的 Skill（指向权威，不复制规则） |
| `out/` | 运行证据（只追加，不入库为输入） |

## 7. 维护规则

- 每份文档标题后 5 个字段固定顺序，`Canonical` 必须等于自身路径。
- 受治文档必须出现在 §4；否则门禁 `INDEX-COVERAGE` 报 FAIL。
- 文档中引用的 `docs/**.md` 必须存在；契约表的 `clause_loc`/`code_anchor` 必须真实。
- 过期文档由季度复审处理，只归档到 `legacy/`，不删除。

## 8. 工具平台与审查域

### 审查子域三件套

| 文档 | 用途 |
|---|---|
| `docs/review/polarity/REVIEW_POLARITY_ARCHITECTURE.md` | 差分极性子域：架构 |
| `docs/review/polarity/REVIEW_POLARITY_TODO.md` | 差分极性子域：待办 |
| `docs/review/polarity/REVIEW_POLARITY_TASK_PROGRESS.md` | 差分极性子域：进度 |
| `docs/review/board/REVIEW_BOARD_ARCHITECTURE.md` | 图↔板一致性子域：架构 |
| `docs/review/board/REVIEW_BOARD_TODO.md` | 图↔板一致性子域：待办 |
| `docs/review/board/REVIEW_BOARD_TASK_PROGRESS.md` | 图↔板一致性子域：进度 |
| `docs/review/versiondiff/REVIEW_VERSIONDIFF_ARCHITECTURE.md` | 版本审图子域：架构 |
| `docs/review/versiondiff/REVIEW_VERSIONDIFF_TODO.md` | 版本审图子域：待办 |
| `docs/review/versiondiff/REVIEW_VERSIONDIFF_TASK_PROGRESS.md` | 版本审图子域：进度 |
| `docs/review/pcb/REVIEW_PCB_ARCHITECTURE.md` | PCB 审查子域：架构 |
| `docs/review/pcb/REVIEW_PCB_TODO.md` | PCB 审查子域：待办 |
| `docs/review/pcb/REVIEW_PCB_TASK_PROGRESS.md` | PCB 审查子域：进度 |


| 文档 | 用途 |
|---|---|
| `docs/gov/GOV_TOOL_PLATFORM_ARCHITECTURE.md` | 工具平台分层、契约、登记与扩展清单 |
| `docs/review/REVIEW_ARCHITECTURE.md` | 原理图审查域：范围、判据来源、verdict 语义、输出 |
| `docs/review/REVIEW_TODO.md` | 审查域任务状态（M1 已交付 / M2 计划 / M3 阻塞 / M4 占位） |
| `docs/review/REVIEW_TASK_PROGRESS.md` | 审查域执行证据日志 |
| `docs/review/README.md` | 审查域入口 |

### 审查子域：ERC

| 文档 | 用途 |
|---|---|
| docs/review/erc/REVIEW_ERC_ARCHITECTURE.md | ERC 子域：架构 |
| docs/review/erc/REVIEW_ERC_TODO.md | ERC 子域：待办 |
| docs/review/erc/REVIEW_ERC_TASK_PROGRESS.md | ERC 子域：进度 |

| docs/review/versiondiff/REVIEW_TOPOLOGY_METRICS_DESIGN.md | 拓扑特征与上层判定（统计/流动）设计稿 |
