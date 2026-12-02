# 输入项目映射

Status: Active
Domain: input
Canonical: `docs/input/INPUT_PROJECTS_REGISTRY.md`
Related: `docs/input/README.md`, `docs/input/INPUT_ASSETS_ARCHITECTURE.md`, `docs/sch/SCH_ARCHITECTURE.md`
Last updated: 2026-12-02

## 1. 口径

- 一个项目只保留一份 canonical 设计（`.DSN`）与一份 canonical 板图（`.brd`）。
- 历史版本（如 `TDR_4T4R_*`）是同一项目的中间版本，不单列为独立项目。
- 评审用的外部输入（如 MTS-500）不进 `input/`，按“外部只读输入”登记。

## 2. 映射

| 项目 | 输入路径 | canonical 设计 | canonical 板图 | 备注 |
|---|---|---|---|---|
| TDR8TR | `input/projects/TDR8TR/Schematic/` | `TDR_8TR_PROBE_UNIT.DSN`（12,930,560 B，快照） | 以盘点为准（目录内 45 个 `.brd` 含历史版本） | 首个链路对象；参考网表 `allegro/pst*.dat`（PSTWRITER 24.1.0） |
| MTS-500 | 外部：`H:\14.OVLWork\OVLINK_REVIEW\MTS-500\` | `MTS-500.DSN`（567,808 B） | `MTS-500.brd`（3,422,860 B） | 原理图 + PCB/DFM 评审；不写入 |
| 4T4R 系列 | `input/projects/TDR8TR/Schematic/`（历史） | — | — | 8TR 的中间版本，不是独立项目 |

## 3. 只读约束

所有输入按 `docs/input/INPUT_ASSETS_ARCHITECTURE.md` §不变量 处理：
不写入/不改名/不删除；盘点指纹变化必须解释（锁文件除外）；重组整棵子树移动并留证。

## 4. 盘点证据

- 设计口径的输入盘点：挂载 `input/` 后跑
  `python tools/domains/input/inventory/run.py --root input/libs/HardwareLibs --root input/projects/TDR8TR/Schematic --out out/input/inventory/<run-id>`。
- 本工作区（无 `input/`）的替代证据：`out/input/inventory/20261202-01/`（MTS-500 + RULES 外部只读目录）。
