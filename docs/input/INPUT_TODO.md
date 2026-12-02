# INPUT 待办

Status: Active
Domain: input
Canonical: `docs/input/INPUT_TODO.md`
Related: `docs/input/README.md`, `docs/input/INPUT_ASSETS_ARCHITECTURE.md`, `docs/input/INPUT_TASK_PROGRESS.md`
Last updated: 2026-12-02

## 文档接口与状态规则

本文件只写状态（`TODO` / `DOING` / `BLOCKED` / `DONE`），语义进架构、单次结果进进度日志。
`DONE` 必须有证据路径。task ID 格式 `INPUT-M<里程碑>-<NN>`。

## 里程碑

| 里程碑 | 目标 | 退出门禁 |
|---|---|---|
| INPUT-M0 边界 | 明确 input/ 只读与盘点口径 | 契约 `INPUT-READ-01` 有 clause + anchor |
| INPUT-M1 基线与工具 | 盘点工具可用、基线可复跑 | 两次盘点指纹一致 |
| INPUT-M2 项目化 | 按项目分层 + 4T4R 谱系判定 | 项目映射表 Active，网表回归一致 |

## 任务

| ID | 任务 | 状态 | 完成或退出门禁 |
|---|---|---|---|
| INPUT-M0-01 | 输入域四篇文档 + 只读契约 | DONE | `docs/input/**` + `INPUT-READ-01`（clause §不变量、anchor `tools/domains/input/inventory/run.py`） |
| INPUT-M0-02 | 盘点工具 `TOOL-INPUT-INVENTORY` | DONE | 单测 `tools/tests/test_input_inventory.py` 3/3 |
| INPUT-M1-01 | 设计口径输入基线（挂载 `input/` 后） | TODO | 两次盘点 `metadata_fingerprint` 一致，证据 `out/input/inventory/<run-id>/` |
| INPUT-M1-02 | 外部评审输入盘点（MTS-500 等） | DONE | `out/input/inventory/20261202-01/`（只读、含 `--hash`） |
| INPUT-M2-01 | 项目映射表（TDR8TR / MTS-500 / 4T4R 谱系） | DONE | `docs/input/INPUT_PROJECTS_REGISTRY.md` |
| INPUT-M2-02 | 挂载后重建基线并关闭漂移告警 | TODO | 指纹一致 + 进度日志 |

## 当前阻塞

- 本工作区未挂载 `input/`：设计口径基线（INPUT-M1-01）无法在此执行，只能先做外部目录盘点。
- `INPUT-READ-01` 仍为 `pending`：需要独立复核后升 `active`。

## 完成定义

产物存在且路径写进本表；证据在 `out/input/inventory/<run-id>/` 或进度日志可追；契约/索引同步。
