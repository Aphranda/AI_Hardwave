# INPUT 域入口

Status: Active
Domain: input
Canonical: `docs/input/README.md`
Related: `docs/input/INPUT_ASSETS_ARCHITECTURE.md`, `docs/input/INPUT_TODO.md`, `docs/input/INPUT_TASK_PROGRESS.md`, `docs/input/INPUT_PROJECTS_REGISTRY.md`
Last updated: 2026-12-02

输入域管“用户给的原始资产”：边界、只读约束、盘点与指纹、失败处置。

## 1. 目录

| 文档 | 职责 |
|---|---|
| `docs/input/INPUT_ASSETS_ARCHITECTURE.md` | 输入清单、只读不变量、指纹、失败与验证映射 |
| `docs/input/INPUT_PROJECTS_REGISTRY.md` | 项目 ↔ 输入路径 ↔ canonical 设计/板图 |
| `docs/input/INPUT_TODO.md` | 输入侧里程碑与任务状态 |
| `docs/input/INPUT_TASK_PROGRESS.md` | 盘点与只读核验的执行证据（只追加） |

## 2. 红线

1. `input/` 下的 `HardwareLibs/`、`projects/` 只读：不写入、不改名、不删除，不复制进 `out/` 当事实源。
2. 输入指纹变化必须解释；`*.lck` / `*.DSNlck` 锁文件不计入指纹。
3. 重组只能整棵项目子树移动，并留指纹前后一致的证据。
4. 盘点工具：`tools/domains/input/inventory/run.py`（`--root`、`--out`、`--hash`）。

## 3. 本部工作区的特殊情况

本工作区（`H:\14.OVLWork\OVLINK_REVIEW\AI_Hardwave`）**没有挂载 `input/`**（只有 `tools/`、`docs/`、`out/`）。
因此：

- 输入清单与指纹以“挂载后实际盘点”的 `out/input/inventory/<run-id>/` 为准；
- 评审用的外部输入（如 `H:\14.OVLWork\OVLINK_REVIEW\MTS-500\`）按只读处理，盘点证据见
  `out/input/inventory/20261202-01/`；
- 契约 `INPUT-READ-01` 的“只读 + 指纹”语义不变，盘点工具已恢复并可用。
