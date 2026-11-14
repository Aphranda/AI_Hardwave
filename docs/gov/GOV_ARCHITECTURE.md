# GOV 治理架构

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_ARCHITECTURE.md`
Related: `AGENTS.md`, `docs/README.md`, `docs/CONTRACTS_REGISTRY.md`, `tools/tool_registry.json`
Last updated: 2026-11-13

## 文档接口

本文件是治理域的 canonical 语义文档，回答“体系怎么落在这个仓库里”。
来源规范：`STANDARDS_PROJECT_MANAGEMENT_SYSTEM_ARCHITECTURE(1).docx`（v1.0，2026-11-06）。
本文件不复制规范全文，只写本项目落点、owner、不变量与失败边界；冲突以规范与本文件较高者为准。

## 范围与边界

覆盖：文档体系、契约登记、工具登记与判型、证据与门禁、里程碑汇报模板。
不覆盖：硬件设计与工程决策（阻抗/叠层/EMC/成本）、Cadence 软件许可与安装、`.DSN`/`.brd` 二进制内部格式。

本仓库的裁剪依据规范 §10.3（3–5 人团队）：保留三件套、契约表、工具登记、门禁与轮值复核；省略专职审计与复杂度量。

## Owner 与不变量

| 项 | Owner | 不变量 |
|---|---|---|
| 文档索引 `docs/README.md` | 主控（单写者） | 受治文档 100% 在索引中 |
| 契约登记 `docs/CONTRACTS_REGISTRY.md` | 域 owner 提案、主控登记 | 只增不删；状态只能按生命周期流转 |
| 工具登记与判型 | 工具维护角色 | 无判型行不得进入正式依赖 |
| 证据目录 `out/` | 每个 workflow | 只追加，不覆盖旧失败 |
| 门禁 `tools/gates/` | 主控 | 只读、≤5 s、有正反用例 |

角色（本仓库最小集）：

- **主控**：范围、优先级、不可逆操作、索引与契约的唯一写者。
- **域 owner（sch / gov）**：本域语义与任务状态；不写别人的 canonical。
- **独立复核者**：只读取证，给 APPROVE / PASS_WITH_CHANGES / REJECT；当前由项目负责人担任。
- **Worker（AI 子代理）**：只写指定文件集，不改索引与契约。

## 数据/状态模型

```
真相层：AGENTS.md → docs/*/*_ARCHITECTURE.md → docs/CONTRACTS_REGISTRY.md
状态层：docs/*/*_TODO.md（task ID + 状态 + 进入/退出门禁）
证据层：docs/*/*_TASK_PROGRESS.md（只追加）+ out/<task>/<run-id>/
执行层：tools/domains/**（单域工具）、tools/workflows/**（编排）、tools/gates/**（只读门禁）
```

- 每份受治文档 5 字段元数据，顺序固定：Status / Domain / Canonical / Related / Last updated。
- 状态枚举：Draft / Active / Frozen / Deprecated。
- 契约状态：pending / active / superseded / VIOLATED；没有独立复核记录不得写 active。
- 证据目录固定结构：`command.txt`、`environment.json`、`logs/`、`raw/`、`summary.json`、`receipt.json`（按需裁剪，但 receipt 与 summary 必须有）。

## 跨域契约

治理域对外承诺 3 条（正文与检查见 [契约登记表](../CONTRACTS_REGISTRY.md)）：

- `GOV-DOC-01`：受治文档元数据与索引可机检。
- `GOV-GATE-01`：门禁只读、快速、可解释，且自身有测试。
- `GOV-EVID-01`：关键改动留下可复跑证据与 receipt。

## 失败与恢复

| 失败 | 检测 | 恢复 |
|---|---|---|
| 文档漏登记 | 门禁 `INDEX-COVERAGE` | 补索引行，同一次提交 |
| 元数据漂移 | 门禁 `METADATA-*` | 修字段，不改语义 |
| 门禁被绕过 | 提交记录与 `--no-verify` 日志 | 每周审计，记录原因与到期日 |
| 契约自审自批 | 登记表审核列为空 | 视为 VIOLATED，补独立复核 |
| 证据被覆盖 | 同一 run 目录被复用 | 新 run-id 重跑，旧目录保留 |
| 工具无判型 | 门禁/评审发现 | 补判型行或移出正式依赖 |

## 验证映射

| 不变量 | 验证方式 | 证据位置 |
|---|---|---|
| 文档元数据/索引/命名/链接/引用/契约锚点/进度日志 | `python tools/gates/doc_gate/check_docs.py` | stdout + `out/gov/doc-gate/<run-id>/` |
| 工具登记 schema/唯一/判型覆盖/入口存在 | `python tools/gates/tool_gate/check_tools.py` | `out/gov/tool-gate/<run-id>/` |
| 门禁 + 用例（汇总） | `python tools/gates/run_all.py` | `out/gov/gates/<run-id>/report.txt` |
| 门禁自身正确 | `python -m unittest discover -s tools/tests -v` | `out/gov/tests/<run-id>/` |
| 工具登记完整 | 上述 tool gate + 人工评审 | `tools/tool_registry.json` |
| 证据可复跑 | 按 `TASK_PROGRESS` 的命令重跑 | `out/**/receipt.json` |
