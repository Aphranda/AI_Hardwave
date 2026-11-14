# 项目治理对标审计（对照《项目管理系统架构》标准）

Status: Draft
Domain: gov
Canonical: `out/gov/audit/20261114-03/standards-compliance.md`
Related: `out/gov/audit/20261114-01/audit.md`, `AGENTS.md`, `docs/README.md`
Last updated: 2026-11-14

## 0. 审计口径

- 依据：`STANDARDS_PROJECT_MANAGEMENT_SYSTEM_ARCHITECTURE(1).docx`（11 章 + 附录 A–H，127 条标题、93 条规范性语句）；
- 方法：只读扫描仓库（文档/契约/工具/证据/GUI）+ 逐章比对；
- 结论口径：**FAIL** = 违反硬性规定；**WARN** = 结构不符合或存在漂移风险；**PASS** = 符合。

## 1. 结论

| 级别 | 数量 | 摘要 |
|---|---|---|
| FAIL | 2 | 输入目录被写、证据被覆盖 |
| WARN | 4 | 进度日志兼做决策记录、索引缺 owner、架构含易漂移数字、缺 Skill 治理 |
| PASS | 7 | 三件套/元数据/命名/索引覆盖/契约状态/工具登记/里程碑 |

## 2. 逐项

| 级别 | 对标条款 | 现状 | 证据 | 修正 |
|---|---|---|---|---|
| **FAIL** | 第 7 章 证据与验收；AGENTS §3-1 输入只读 | `input/` 下出现本次运行产生的 `.DSNlck`、`allegro.jrl`、`signoise.log`、`backup.brd` | 见 `audit.md`（20261114-01） | 清理衍生文件；导出前复制 DSN 到 `out/_work/`；门禁加 `input-immutability` |
| **FAIL** | 第 7 章：证据只追加，失败保留原始错误 | `out/sch/review-diff/20261114-111941/report.*` 在同一 run 目录被重写 3 次 | 同上 | 渲染产物改落 `out/reports/<run-id>/`，run 目录只追加 |
| **WARN** | 第 2 章：四类文档按职责分离，禁止一类承担多种职责 | `docs/review/REVIEW_TASK_PROGRESS.md` 内含 D1–D11 **决策记录表**（语义/边界决策写在证据日志里） | D1–D11 | 决策迁入 `REVIEW_ARCHITECTURE.md` 附录或独立 `*_DECISIONS.md`；进度日志只留证据 |
| **WARN** | 2.5 索引须含“路径、定位、owner/域” | `docs/README.md` 各表为「路径｜类型/说明」，**无 owner/域 列** | 索引表头 | 增加 owner 列或在表头说明“owner=域” |
| **WARN** | 2.7 禁止架构文档写会漂移的数字 | 架构 §8 与 metrics 设计正文直接写 `z=3σ`、`MAD 下限 2%`、`KS=0.5` | `REVIEW_VERSIONDIFF_ARCHITECTURE.md` §8 | 数字只留 `metrics-baseline.json` 一处，文档改为“见基线文件” |
| **WARN** | 第 5 章 Skill 管理 | 仓库无 skill 登记/审查；当前依赖外部 DSH skills，未声明边界 | 无 `skill_registry` | 建最小 `tools/skill_registry.json` 或在 GOV 文档声明“不托管 Skill” |
| PASS | 2.2 三件套 | review 域及各子域均有 ARCHITECTURE/TODO/TASK_PROGRESS，互相引用 | `docs/review/**` | — |
| PASS | 2.3 元数据 | doc-gate 校验 5 字段、顺序、Canonical=自身 | `run_all` PASS | — |
| PASS | 2.4 命名与目录 | `<DOMAIN>_<SUBJECT>_<TYPE>.md`；子域目录已放宽并校验 | doc-gate | — |
| PASS | 2.5 索引覆盖 | 43 份受治文档全部在索引；无重复行 | 审计脚本 | — |
| PASS | 第 3 章 契约 | 9 条契约状态合法（全 `pending`），clause/code_anchor 存在 | `CONTRACTS_REGISTRY.md` | 升 `active` 需独立复核（`REVIEW-M3-02`） |
| PASS | 第 4 章 工具 | 登记表与判型表 1:1（16/16），引用文件存在 | `tool_registry.json` | — |
| PASS | 第 9 章 里程碑 | 里程碑报告存在 | `out/gov/milestone/20261113-01/report.md` | — |

## 2.1 修复记录（2026-11-14）

| 原项 | 状态 | 证据 |
|---|---|---|
| FAIL 输入只读（.DSNlck 等） | 部分修复：残留已归档；rd_ipc 改 cwd=输出目录，运行后 input/ 新增 0 文件；门禁 rchive-gate 已拦截删除/改写 | out/archive/root-artifacts/20261114/、out/sch/brd-ipc/20261114-114000/ |
| FAIL 证据被覆盖 | **已修复**：报告渲染落 out/reports/<run-id>/，run 目录只追加 | 提交 d1091e6、out/reports/20261114-111941/ |
| WARN 决策与证据混放 | 未修 | — |
| WARN 索引缺 owner | 未修 | — |
| WARN 架构含漂移数字 | 未修 | — |
| WARN 缺 Skill 治理 | 未修 | — |

## 3. 优先修正顺序

1. 输入只读（FAIL）——影响“事实源可信”，最高优先；
2. 证据只追加（FAIL）——影响可审计性；
3. 决策与证据分离（WARN）——防止语义漂移；
4. 索引 owner 列（WARN）——影响责任归属；
5. 数字单一来源（WARN）——阈值只留基线文件；
6. Skill 边界声明（WARN）——明确不托管或补登记。
