---
name: sch-netlist
description: Use when exporting an OrCAD Capture .DSN to an Allegro netlist or reading/validating pstxnet/pstxprt/pstchip netlist data; covers headless export, JSON parsing, structural checks, and evidence/receipt requirements.
---

# 原理图网表：导出与读取

## 0. 权威与边界

- 权威：`AGENTS.md` → `docs/sch/SCH_ARCHITECTURE.md` → `docs/CONTRACTS_REGISTRY.md`。
- 本 skill 只是操作步骤，不复制规则；冲突时以权威文档为准并修本文件。
- 不覆盖：写回 `.DSN`、ECO、PCB 侧比对、DRC/ERC、阻抗/叠层判断。

## 1. 何时使用 / 不使用

- 使用：需要从 `.DSN` 拿网表；需要把网表读成结构化数据；需要做网络/节点/位号一致性检查。
- 不使用：要改原理图（走 Capture GUI 或明确的写工具）；要判断电气正确性（需人复核）。

## 2. 先读

1. `docs/sch/SCH_ARCHITECTURE.md`（边界、失败模式 FR-1…FR-6）
2. `docs/sch/SCH_TODO.md`（当前主线与阻塞）
3. `tools/tool_workflow_triage.json`（确认形态与入口）

## 3. 步骤

1. 确认 `CDSROOT`：默认 `D:\Hardware\Cadence\SPB_24.1`；不同版本产物可能不同，显式传 `--cdsroot`。
2. 跑工作流（推荐）：
   `python tools/workflows/sch_netlist/run.py --design <DSN>`
3. 读结果：`out/sch/netlist-wf/<run>/read/summary.md` 与 `receipt.json`。
4. 中断后：`python tools/workflows/sch_netlist/run.py --run <run目录>`；输入指纹不匹配会被拒绝（退出码 3）。
5. 只读网表（无 Cadence）：
   `python tools/domains/sch/netlist_read/run.py --netlist <目录> --out <json> --summary <md>`

## 4. 命令与判据

```bash
python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
python tools/domains/sch/netlist_read/run.py --netlist input/projects/TDR8TR/Schematic/allegro
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/<run>/netlist
python -m unittest discover -s tools/tests -v
```

- 工作流期望：三步 DONE，`verdict∈{PASS,WARN}`，退出码 0。
- 参考设计基线：1343 网络 / 7142 节点 / 2385 元件；与 `input/projects/TDR8TR/Schematic/allegro` 比对必须 `equal=True`。
- `NET-DUP-NAME` / `PART-DUP-REFDES` / `PART-NO-PRIMITIVE` 为 ERROR：不得放行。
- 单进程只导出一次；第二次调用会 `0xC0000409`。

## 5. 检查清单

- [ ] `.DSN` 已备份（若本次会写设计；只读导出不需要）
- [ ] `receipt.json` 有 `input_fingerprint` 与 `artifacts[].sha256`
- [ ] 计数与上一基线一致或有解释
- [ ] 长网络名截断是否影响本次结论（空 cfg 会导致截断）
- [ ] 证据目录是新 run-id，未覆盖旧失败

## 6. 失败与升级

- `No matching function for overloaded 'orExecutePst'`：参数个数不对；本机只接受 12 或 14 个，**必须用 14 个并给 `partTypeLength=255`**，否则长网络名被截断。
- 产物缺失：看 `export.log`；不要手工补 `pstxprt.dat`。
- 需要“名称逐项一致”：用 `tools/domains/sch/netlist_compare/run.py` 比对，`equal=True` 才算过。
- 需要 BOM/元件值：当前 `pstchip.dat` 不含 `VALUE`，做不到；不要伪造。

## 7. 参考

`docs/sch/SCH_ARCHITECTURE.md`、`tools/workflows/sch_netlist/WORKFLOWSPEC.md`、
`tools/domains/sch/dsn_export/README.md`、`tools/domains/sch/netlist_read/README.md`
