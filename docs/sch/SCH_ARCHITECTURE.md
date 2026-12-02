# SCH 原理图网表架构

Status: Active
Domain: sch
Canonical: `docs/sch/SCH_ARCHITECTURE.md`
Related: `docs/sch/SCH_TODO.md`, `docs/sch/SCH_TASK_PROGRESS.md`, `docs/CONTRACTS_REGISTRY.md`, `tools/workflows/sch_netlist/run.py`
Last updated: 2026-11-13

## 文档接口

本文件描述“`.DSN` 如何变成可读网表”这一条链路的稳定语义、已知边界与失败恢复。
本文件不记录每次运行结果（进 `SCH_TASK_PROGRESS.md` 与 `out/`），不定义工程判断（阻抗/叠层/器件取舍）。

## 范围与边界

**覆盖**

- 从 OrCAD Capture `.DSN` 无 GUI 导出 Allegro 网表（`pstxnet.dat` / `pstxprt.dat` / `pstchip.dat`）。
- 把三份网表解析为稳定 JSON（schema `sch.netlist.v1`）与摘要。
- 交叉校验：网络数、节点数、元件数、位号一致性。

**不覆盖**

- 写回 `.DSN`、ECO、改位号、改属性（后续里程碑，必须先备份 + 只读取证）。
- `.brd` 侧网表比对、DRC/ERC、BOM 生成、SI/PI。
- 网表配置（`netlist.cfg`）的完整语义：当前用空配置，已知会截断长网络名（见“失败与恢复 FR-3”）。

## Owner 与不变量

| 项 | 内容 |
|---|---|
| Owner | sch 域 owner |
| 不变量 I-1 | 导出必须无 GUI、可在命令行复跑；一次调用只导出一份网表 |
| 不变量 I-2 | 每个产物都必须绑定输入指纹（`.DSN` 的 sha256）与产物哈希 |
| 不变量 I-3 | 读取器只读，不改网表文件，不依赖 Cadence 运行 |
| 不变量 I-4 | 同一 `.DSN` 重复导出，网络/节点/元件计数必须一致（名称可因配置不同而截断） |

## 数据/状态模型

```
.DSN ──(A: tclsh + Capture DB Tcl)──> 内存设计对象
     └─(B: orPstSwp64.dll::orExecutePst)──> pstxnet.dat / pstxprt.dat / pstchip.dat
                                              │
                     (C: tools/common/pst_netlist.py 只读解析)
                                              ▼
                                   netlist.json + summary.md
```

三条命令边界：

| 边界 | 入口 | 关键约束 |
|---|---|---|
| A 打开设计 | `DboTclHelper_sCreateSession` + `DboSession_GetDesignAndSchematics` | 需 `CDSROOT`、`PATH` 含 `tools\bin`；不保存设计 |
| B 生成网表 | `orExecutePst`（`Orpstswp` 包，12 个参数） | 一个进程只调一次，第二次会 0xC0000409 崩溃 |
| C 解析 | `tools/domains/sch/netlist_read/run.py` | 纯文本解析，零 Cadence 依赖 |

`orExecutePst` 参数顺序（实测，共 14 个）：

```
session  appName  designPath  netlistDir  cfgFile
suppressWarnings  combineStr  flatnetNamingOption
resistorPrefix  capacitorPrefix  inductorPrefix  connectorPrefix
backup  partTypeLength
```

`partTypeLength` 必须给 255（对应设计里 `Allegro Setup Part Type Length`）：默认 31 会把长网络名截断。
实测 11、12、15 个参数均报 `No matching function`，12 与 14 可用；采用 14。

已知事实（2026-11-13 实测，`PSTWRITER 24.1.0`）：

- 参考设计 `input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN`，12,930,560 B，sha256 前缀 `eaa0cf9a`。
- 产物（14 参数）：`pstxnet.dat` 2,226,730 B、`pstxprt.dat` 2,348,260 B、`pstchip.dat` 107,920 B。
- **与 2026-03-26 GUI 参考网表逐项一致**：1343 网络、7142 节点、2385 元件、0 名称差异、0 连接差异（含 671 个超 31 字符的长名）。
- 仍存在差异：`pstchip.dat` 无 `VALUE`，primitive 合并为 90 条（GUI 产物 210 条，且含 `VALUE`）→ **BOM/元件值不可用**。
- 24.1 与 25.1 在 12 参数模式下产物大小完全相同；14 参数为本项目默认。
- 环境：`D:\Hardware\Cadence\SPB_24.1`（24.1 S008），另有 25.1。**必须显式固定 CDSROOT**，默认取 24.1。

## 跨域契约

详见 [契约登记表](../CONTRACTS_REGISTRY.md)：`SCH-NET-01`（导出可复跑并绑定指纹）、`SCH-NET-02`（JSON schema 稳定）、`SCH-NET-03`（单进程单导出）。

## 失败与恢复

| ID | 失败 | 症状 | 处理 |
|---|---|---|---|
| FR-1 | `CDSROOT` 指向错误版本 | 产物大小/primitive 数异常，或 DLL 打不开 | 显式传 `--cdsroot`；receipt 记录实际值 |
| FR-2 | 同一进程内二次导出 | 进程 0xC0000409 崩溃、产物缺失 | 每次导出新建 `tclsh` 进程（已由 `run.py` 保证） |
| FR-3 | `pstchip.dat` 缺 `VALUE` | primitive 按“元件名+封装”合并（90 vs 210），元件值只在 primitive 名后缀 | 连通性与网络名可用；**BOM/元件值禁用**，需另找配置或改读设计属性（SCH-M2-04）。导出支持 `--cfg` 指定 `netlist.cfg`（默认空）；`netlist_read` 对“全部元件无 VALUE”输出 `BOM-VALUE-MISSING`（INFO）作为显式披露 |
| FR-4 | `.DSN` 被高版本工具打开后保存 | 版本升级、旧工具不可读 | 导出流程只读，不保存设计；若需保存先复制 `.DSN` 副本 |
| FR-5 | 缺少 `pstxprt.dat` | 读取器退出码 2 | 重新导出；不要手工补文件 |
| FR-6 | 网络名为空/重复 | 读取器 `NET-DUP-NAME` 报 ERROR | 回原理图修正后重导；不得在网表侧改名 |
| FR-7 | `partTypeLength` 用了默认 31 | 长网络名被截断（`ORCAP-36005`），与参考网表名称级不一致 | 固定传 255（已写入 `export_netlist.tcl`）；用 `netlist_compare` 验收 |

恢复原则：失败保留原始日志（`export.log`、`netlist.log`）；新 run-id 重跑；不用“最终通过”覆盖中间失败。

## 验证映射

| 不变量 | 验证命令 | 期望 | 证据 |
|---|---|---|---|
| I-1 | `python tools/workflows/sch_netlist/run.py --design <DSN>` | 退出码 0，三步 DONE | `out/sch/netlist-wf/<run>/receipt.json` |
| I-2 | 查看 `receipt.json` 的 `inputs` 与 `artifacts[].sha256` | 均有值且非空 | 同上 |
| I-3 | `python tools/domains/sch/netlist_read/run.py --netlist <dir>` | 退出码 0/4，不修改输入 | `out/sch/netlist-read/<run>/summary.md` |
| I-4 | 对同一 `.DSN` 导两次，比较 `summary.md` 计数 | 1343 / 7142 / 2385 一致 | 两份 summary 并列 |
| I-5 | `python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand <新导出>` | `equal=True`，退出码 0 | `out/sch/netlist-wf/<run>/diff-vs-reference.json` |

### 路径检查的边界

端到端路径检查（`s6_path` / `pathcheck.py`）的判定范围是**板内**：

- 起点/终点必须是 `pinmap.json` 里带极性语义的板内器件引脚（如 FT2232、AD4080、HD3SS3212、Type-C J57）；
- 路径只沿两类边前进：两端都带极性且基名不同的两脚串联元件、以及 `passthrough.json` 登记的直通通道；
- 遇到底板外连接器（J2/FX8-120S、J51/Bel 0821）时**必须停住**，记入 `path_unmodeled`，不假设对端语义；
- J2/J51 的信号分配是设计自定义（datasheet 只给机械与脚号），因此不建直通模型；
  若将来需要，必须由原理图/线缆定义提供 P/N 语义后再录入，并在 `passthrough.json` 标注来源。

这条边界的含义：`path_inverted` 只统计板内可证的反相；出板段以 `unmodeled` 计数呈现，属“未判定”而非“通过”。
