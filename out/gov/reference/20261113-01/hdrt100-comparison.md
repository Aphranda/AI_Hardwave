# HDRT100 治理体系对照与借鉴记录

- 日期：2026-11-13
- 参考：`D:\Work\HDRT100`（AGENTS.md、docs/README.md、docs/check/DOCS_REGISTRY.md、tools/docs_check/docs_check.py、tools/tool_registry.schema.json、tools/tool_workflow_triage.json、.githooks/pre-commit、docs/console/CONSOLE_WORKFLOW_ARCHITECTURE.md）
- 性质：分析快照，不是契约（`Status: Draft` 语义），只记录“看到了什么、抄了什么、为什么”

## 1. HDRT100 的成熟度事实

| 维度 | HDRT100 | AI_Hardwave（借鉴前） |
|---|---|---|
| 文档量 | 286 个 md，按产品域分 27 个目录 + legacy/archive | 9 个 md，2 个域 |
| 入口 | `AGENTS.md` 111 行：先读表、12 条硬约束、常见坑、验证命令、提交约定、里程碑汇报 | 入口较薄，缺“常见坑/验证命令/提交约定” |
| 索引 | `docs/README.md` 523 行：域入口表、canonical 表、进度路由、迁移计划 | 只有受治文档清单 |
| 契约表 | `docs/check/DOCS_REGISTRY.md`：几十条，clause_loc 带 `:ANCHOR`，状态含 superseded | 7 条，无锚点存在性校验 |
| 工具治理 | `tool_registry.json`（212KB）+ JSON Schema + 判型表 + 三道检查（schema/registry/layout/catalog） | 有登记与判型，但无 schema 校验、无交叉检查 |
| 门禁 | `docs_check.py` + `doc_regression_check.py` + `tool_governance.py` + `pre-commit` 按改动分类路由 | 单一 doc gate，无提交路由 |
| 证据 | `out/` + 凭证分流（`credential_scope.py`），P3/HIL/host 分档 | `out/` + receipt，未分类分流 |

## 2. 已借鉴（本轮落地）

| 借鉴点 | HDRT100 做法 | 本仓库落地 |
|---|---|---|
| 入口结构 | 先读表 + 编号硬约束 + 常见坑 + 验证命令 | 重写 `AGENTS.md`，12 条硬约束与 6 条坑 |
| 域入口 | 每域 `README.md` | 新增 `docs/gov/README.md`、`docs/sch/README.md` |
| 索引结构 | 域入口表 + canonical 表 + 进度路由 | `docs/README.md` 增 §2/§3/§5 |
| 契约锚点校验 | 检查器校验 clause 文件与 code_anchor | `check_docs.py` 新增 `check_contracts`（含 id 唯一、状态枚举、锚点存在） |
| 文档引用校验 | 扫描 `docs/**.md` 引用是否存在 | 新增 `check_doc_refs`（含 AGENTS.md） |
| 冲突标记/标题行 | FAIL on `<<<<<<<`、首行必须 `# ` | 新增 `check_conflict_markers`、`check_title_line` |
| 进度日志硬约束 | C14 ≤200KB、C15 倒排 | 新增 `check_progress_logs`（大小/checkpoint/日期倒排） |
| 工具登记 schema | `tool_registry.schema.json` + 枚举 | 新增同构 schema，登记表改为 `schema_version` + `dependency_review` + `operation` 枚举 |
| 判型规则文本 | 判型表带 rule + reason，WORKFLOW 必填证据根/续跑 | 重写判型表，新增 `TOOL-GATE-TOOLS` 校验覆盖/唯一/入口存在 |
| 提交门禁路由 | `pre-commit` 按 docs/host/firmware 分流 | `.githooks/pre-commit` 模板（docs/tools/other 分流；待 git init 激活） |

## 3. 刻意未照搬

| HDRT100 做法 | 不照搬的理由 |
|---|---|
| 286 个文档、27 个域 | 本项目只有 2 个域、1 条链路；先保证每篇有人读 |
| `doc_regression_check.py` 36KB（含 freshness、常量扫描、skill-sync） | 当前规模不需要；按需增量，不预置复杂规则 |
| 凭证三档分流（P3/HIL/host） | 尚无硬件验收流程；等 PCB/HIL 阶段再引入 |
| `--strict-names` 的 legacy 白名单机制 | 目前无历史文件名包袱；直接严格 |
| 40 条积压上限等 Git 相关约束 | 仓库未 `git init`，暂不可执行 |

## 4. 差距（下一步可借鉴）

1. **freshness 检查**：顶层文档在契约冻结后 7 天内必须刷新（HDRT100 环1）。
2. **硬数字校验**：文档不得手写会漂移的常量，或必须标注“快照”（HDRT100 `--constants`）。
3. **skill-sync**：Skill 与权威文档冲突检测。
4. **迁移基线**：`tool_layout.json` 记录文件归属基线，防止根目录脚本堆积。

> 以上四项列入 `docs/gov/GOV_TODO.md` 的 GOV-M1-13…M1-16，不在本轮强行实现。
