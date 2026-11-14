# 工具平台架构（可扩展）

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_TOOL_PLATFORM_ARCHITECTURE.md`
Related: `AGENTS.md`, `tools/tool_registry.json`, `tools/tool_workflow_triage.json`, `docs/gov/GOV_ARCHITECTURE.md`
Last updated: 2026-11-13

面向“后续持续加功能”的工具平台约定。目标是：**加一个新工具/新域，只改登记表和它自己的目录，不动别人的代码**。

## 1. 分层（只允许向下依赖）

```
tools/gui/**        编排层：只读调用 domain / workflow，不做判定
tools/workflows/**  编排层：多步流程，产出 receipt，可续跑
tools/domains/**    单域能力：一个目录一个能力，CLI 稳定
tools/common/**     共享库：解析、IO、校验；无业务判定
tools/gates/**      只读门禁：不写业务数据
```

规则：
- `domains` 不得 import `workflows`/`gui`；
- `common` 不得 import 任何上层；
- GUI 与 workflow 只通过 **CLI + 文件产物**通信，不互相 import 内部函数。

## 2. 工具契约（每个 tools/ 条目必须满足）

1. 一个入口：`run.py`（或明确命名的 `.py`），支持 `--help`；
2. 机器可读输出：核心结果写 JSON，字段带 `schema` 版本；
3. 凭证：`receipt.json`（输入指纹、步骤状态、counts、verdict、未覆盖范围）；
4. 只读输入：不写 `input/`；写操作只落在 `out/<域>/<能力>/<run-id>/`；
5. 失败可读：异常转 `WARN/FAIL` + reason，不抛裸 traceback 给调用方（GUI/编排层）；
6. 幂等：同输入重跑结果一致；时间戳只进 run-id，不进判定。

## 3. 登记与判型（新工具的唯一入口）

新增工具三步：

1. `tools/tool_registry.json` 增条目：`id / purpose / domain / operation / entrypoints / files / depends_on / dependency_review / validation`；
   - `operation` 枚举：`OFFLINE`、`DEVICE_READ`；
   - `dependency_review`：`PENDING` → 复核后 `COMPLETE`；
2. `tools/tool_workflow_triage.json` 增一行：`tool / form / entry / evidence_root / reason`；
   - `form` 枚举：`LIBRARY`、`STANDALONE`、`STEP`、`WORKFLOW`；
3. 补目录内 `README.md`（用途/用法/产物/退出码/依赖），并跑 `run_all.py`。

> 门禁会校验：id 唯一、判型覆盖、入口存在、schema 字段合法。缺一项即 FAIL。

## 4. 版本与兼容

- 每个 workflow 有 `WF_VERSION`，`--run` 续跑时版本不符即 fail-closed；
- 输出 schema 变更必须升版本号（`sch.netlist.v1` → `v2`），并保留旧字段一个周期；
- 数据表（pinmap/passthrough/baseline/waivers）是**数据不是代码**：改动要写原因，基线更新要能解释差异。

## 5. 新增一个域的检查清单

```
tools/domains/<domain>/<capability>/{run.py,README.md}
tools/tests/test_<capability>.py           # 至少 2 条：正常 + 失败
docs/<domain>/<DOMAIN>_ARCHITECTURE.md     # 边界与不变量
docs/<domain>/{<DOMAIN>_TODO,<DOMAIN>_TASK_PROGRESS}.md
docs/CONTRACTS_REGISTRY.md                 # 跨边界承诺才登记契约
```

## 6. GUI 平台与页签（tab）

GUI 是**大型工具（平台）**：主界面用页签（tab）承载功能，`tools/gui/app.py` 提供外壳（样式/导航/日志/状态），每个页签是一个能力入口（`tabs/<id>/tab.json` + `page.py`），内部通过工作流的 `api.py` 调用，GUI 不复制流程逻辑。

1. 在 `tools/gui/` 下加页面模块，复用同一套 `ttk` 样式（clam / #f3f4f6 / 白卡片 / 青绿主色）；
2. 页面只调用**已登记**的工具，不直接 import domain 内部；
3. 结果展示引用子工具的 `receipt.json`/`findings.json`，不自行判定。

## 6.1 GUI 自检（进 run_all）

`python tools/gui/app.py --self-check --light` 由 run_all 的 gui-gate 调用：
断言页签数量/顺序/主按钮存在，0.3–0.5 s；全量自检（跑三条工作流）手动执行。

## 7. 测试与门禁分级

| 级别 | 内容 | 触发 |
|---|---|---|
| L1 | 纯函数单测（解析/分类/去重） | 每次改动 |
| L2 | 单工具集成（CLI 跑夹具，断言 JSON/receipt） | 每次改动 |
| L3 | 工作流级（多步 + 续跑 + 版本校验） | 每次改动 |
| L4 | 证据回归（baseline 漂移为 0） | 发布前 |

`run_all.py` = doc-gate + tool-gate + L1/L2；L3/L4 由 `tools/tests/test_*_integration.py` 承担。

## 8. 扩展路线（占位）

| 方向 | 预期新增 | 依赖 |
|---|---|---|
| PCB 侧 | `brd_ipc` → `sch_audit` 自动化前置 | 已具备 |
| BOM | `pstchip` 无 VALUE，需 Allegro 侧导出 | 待数据 |
| 端到端路径 | FT601/连接器直通模型 | 需 datasheet |
| GUI | 结果面板、历史 run 列表 | 平台就绪后 |
