# 输入资产架构

Status: Active
Domain: input
Canonical: `docs/input/INPUT_ASSETS_ARCHITECTURE.md`
Related: `docs/input/README.md`, `docs/input/INPUT_PROJECTS_REGISTRY.md`, `docs/CONTRACTS_REGISTRY.md`, `tools/domains/input/inventory/run.py`
Last updated: 2026-12-02

## 1. 范围与边界

输入域覆盖用户提供的原始资产：

| 路径（设计口径） | 内容 | 只读 |
|---|---|---|
| `input/libs/HardwareLibs/` | Allegro `.dra/.psm`、Altium `.IntLib/.PcbLib/.SchLib`、PC 模型、ADS 模型、STEP、Gerber 模板 | 是 |
| `input/projects/TDR8TR/Schematic/` | `.DSN`、`.opj`、`.brd`、参考网表 `pst*.dat`、Gerber、PDF、PSpice/ADS 模型 | 是 |

- 工具只读输入；产物写入 `out/`，不修改输入。
- 评审用的外部输入（如 MTS-500）同样按只读处理，单独盘点、不进 `input/`。

> 本工作区未挂载 `input/`；上表是设计与契约口径，实际数字以挂载后 `out/input/inventory/<run-id>/` 为准。

## 2. 不变量（契约 INPUT-READ-01）

1. **I-1 只读**：任何工具不得写入/改名/删除 `input/` 下的文件；写设计前必须复制带时间戳副本到 `out/`。
2. **I-2 指纹可解释**：输入指纹变化必须解释；`*.lck`、`*.DSNlck` 锁文件不计入指纹。
3. **I-3 迁移留证**：重组只允许整棵项目子树移动，迁移前后 `metadata_fingerprint` 必须一致并留证据。
4. **I-4 不外借**：不把输入复制进 `out/` 当作事实源；`out/` 只放产物与证据。

## 3. 盘点口径

- 工具：`python tools/domains/input/inventory/run.py --root <dir> --out <dir> [--hash]`
- `metadata_fingerprint`：按 `(相对路径, 大小, mtime_ns)` 排序后的 SHA-256，默认不算内容哈希。
- `--hash`：追加每个文件的 SHA-256（内容指纹），用于“输入是否被改”的强判定。
- 输出：`inventory.json`（结构化）+ `summary.md`（人读）；退出码 0=成功、2=root 不存在。

## 4. 失败与恢复

| 失败 | 处置 |
|---|---|
| root 不存在 | 退出码 2，不产出半份清单 |
| 盘点中途异常 | 保留已有 `out/input/inventory/<run-id>/`，用新 run-id 重跑 |
| 指纹漂移 | 先排锁文件/时间戳，再判断是否内容变化；变化必须写进度日志 |

## 5. 验证映射

- 单测：`tools/tests/test_input_inventory.py`（正例、坏 root、`--hash`）。
- 契约：`INPUT-READ-01`（`docs/CONTRACTS_REGISTRY.md`），锚点 `tools/domains/input/inventory/run.py`。
- 证据：`out/input/inventory/<run-id>/{inventory.json, summary.md}`。
