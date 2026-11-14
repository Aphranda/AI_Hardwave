# REVIEW 原理图审查架构（框架）

Status: Active
Domain: review
Canonical: `docs/review/REVIEW_ARCHITECTURE.md`
Related: `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`, `docs/review/README.md`
Last updated: 2026-11-14

## 0. 本文件的定位

本文件固定**框架级语义**：审查域由哪些子域构成、子域之间的接口约定、通用判据与 verdict 口径、
证据与报告的最小要求。**不写**某个子域的具体流程与规则——那属于各子域的
`REVIEW_<SUB>_ARCHITECTURE.md`。

## 1. 框架模型

```
                 ┌──────────── 域级（本文件）────────────┐
                 │ 子域划分 · 通用判据 · verdict 总则    │
                 │ 输出契约 · 扩展流程 · 治理规则        │
                 └───────────────┬──────────────────────┘
      ┌──────────────┬───────────┼───────────┬──────────────┐
  polarity/        board/     versiondiff/    erc/        pcb/
  （极性语义）    （连接一致） （版本拓扑）  （电气规则） （PCB 占位）
```

每个子域必须提供三件套：`ARCHITECTURE`（范围与判据）、`TODO`（任务）、`TASK_PROGRESS`（证据）。

## 2. 子域清单与边界

| 子域 | 负责 | 不负责 |
|---|---|---|
| polarity | 差分对极性、引脚功能、跨层端口、端到端路径 | 版间变化、板级几何 |
| board | 原理图 ↔ 板级 IPC 的连接一致性 | 几何/约束、器件选型 |
| versiondiff | 两版之间的**拓扑结构**变化与分级 | 单版内的对错判定 |
| erc | 电气规则（单点网、电源、命名、层次标签） | 极性语义（归 polarity） |
| pcb | 约束、参考平面、PLL 禁孔 | 原理图连接与极性 |

**原则**：一个检查项只能归属一个子域；跨子域的组合检查（如“极性 + 版间变化”）由上层编排，不在子域内耦合。

## 3. 通用判据约定

1. 判据必须可追溯（datasheet/规范，带文档号与页码）；
2. 未登记器件不假设导通，记 `unmodeled`；
3. `unmodeled/unverified` 不计入通过；
4. 不做板级特殊豁免（每板不同，豁免会固化假 PASS）；
5. 只报“与规范/依据不符”，不判设计意图。

## 4. verdict 总则

| 级别 | 框架含义 |
|---|---|
| FAIL | 有确定缺陷（依据可追溯到 datasheet/规范，或拓扑骨架级破坏） |
| WARN | 需人工判断或需签字确认 |
| PASS | 无上述项 |

具体触发条件由各子域定义，但**不得改变三级的语义**；契约 `SCH-DIFF-01` 固定 polarity 的映射。

## 5. 输出契约（所有子域一致）

| 产物 | 要求 |
|---|---|
| `findings.json` / `diff.json` | 带 `schema` 版本；每条含位置、依据、严重度 |
| `receipt.json` | 输入指纹、步骤状态、counts、verdict、未覆盖范围 |
| `report.md` / `report.html` | 人读；外发版另出 A4 PDF |
| 证据目录 | `out/<域>/<能力>/<run-id>/`，只追加 |

## 6. 扩展流程（新增子域）

1. 建 `docs/review/<sub>/` 三件套，写清范围、输入、输出、verdict 映射；
2. 在 §2 表登记，并在 `docs/README.md` 建索引；
3. 工具按 `tools/domains/sch/<sub>/` 独立目录，登记 `tool_registry` + 判型；
4. 至少一条正常 + 一条失败用例；接入 `run_all`；
5. 若改变域级语义（verdict/输出契约），先改本文件，再改子域。

## 7. 治理规则

- 审查只读，不改图；改图属下游工作流；
- 证据只追加，失败保留原始错误；
- 契约状态只能 `pending/active/superseded/VIOLATED`，无独立复核不得升 `active`。
