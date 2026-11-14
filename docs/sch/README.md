# sch 域入口

Status: Active
Domain: sch
Canonical: `docs/sch/README.md`
Related: `docs/sch/SCH_ARCHITECTURE.md`, `docs/sch/SCH_TODO.md`, `tools/workflows/sch_netlist/WORKFLOWSPEC.md`
Last updated: 2026-11-13

本目录是原理图网表域（`.DSN` → Allegro 网表 → 结构化 JSON → 比对）的入口。

## 先读顺序

1. [SCH_ARCHITECTURE](SCH_ARCHITECTURE.md) —— 链路结构、14 参数、不变量、失败模式 FR-1…FR-7
2. [SCH_TODO](SCH_TODO.md) —— 里程碑与当前阻塞
3. [SCH_TASK_PROGRESS](SCH_TASK_PROGRESS.md) —— 运行证据与失败回退记录

## 常用命令

```bash
python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
python tools/domains/sch/netlist_read/run.py --netlist input/projects/TDR8TR/Schematic/allegro
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/<run>/netlist
```

## 相关入口

- WorkflowSpec：`tools/workflows/sch_netlist/WORKFLOWSPEC.md`
- 工具：`tools/domains/sch/dsn_export/`、`tools/domains/sch/netlist_read/`、`tools/domains/sch/netlist_compare/`
- Skill：`.agents/skills/sch-netlist/SKILL.md`
- 基线证据：`out/sch/netlist-wf/20261113-180704/`

## 本域不负责

- BOM/元件值（`pstchip.dat` 无 `VALUE`，见 SCH-M2-04）
- PCB 侧网表与 DRC（SCH-M2-03 / SCH-M3-01）
