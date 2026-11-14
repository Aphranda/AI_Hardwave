# DSN 网表导出（STEP）

把 OrCAD Capture `.DSN` 无 GUI 导出为 Allegro 网表：`pstxnet.dat`、`pstxprt.dat`、`pstchip.dat`。

## 用法

```bash
python tools/domains/sch/dsn_export/run.py \
  --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN \
  --out out/sch/netlist-export/<run-id> \
  [--cdsroot D:\Hardware\Cadence\SPB_24.1]
```

退出码：`0` 成功 / `2` 前置检查失败 / `3` 导出失败 / `4` 产物缺失。

## 原理

1. `tools\bin\tclsh.exe` 加载 `orDb_Dll_Tcl64.dll`（`DboTclWriteBasic`），创建会话并**只读**打开 `.DSN`；
2. 再加载 `orPstSwp64.dll`（`Orpstswp`），调用 `orExecutePst` 写出三份网表；
3. `run.py` 校验产物并写 `export.json`（含 `.DSN` 与产物的 sha256）。

调用参数固定为 14 个：

```
session "Capture" <dsn> <dir> <cfg> 0 "PCB Footprint" 0 "R" "C" "L" "J" 1 255
```

- 第 13 个 `1` 是 backup；
- 第 14 个 `255` 是 **partTypeLength**，对应设计里 `Allegro Setup Part Type Length`。默认 31 会把长网络名截断（`ORCAP-36005`）。

## 一致性基线（2026-11-13）

用上述参数导出 `TDR_8TR_PROBE_UNIT.DSN`，与 2026-03-26 GUI 参考网表比对：

```
ref_nets=1343 cand_nets=1343 only_ref=0 only_cand=0 connection_diffs=0 equal=True
```

即**网络名与连接逐项一致**（含 671 个超过 31 字符的长网络名）。
证据：`out/sch/netlist-wf/20261113-180704/diff-vs-reference.json`。

## 边界（重要）

- **一个 tclsh 进程只导出一次**：同一进程内第二次 `orExecutePst` 会以 `0xC0000409` 崩溃。`run.py` 每次新建进程规避。
- **`pstchip.dat` 不含 `VALUE`**：本次配置下 primitive 按“元件名+封装”合并（90 条，GUI 产物 210 条），元件值只在 primitive 名后缀里。**连通性与网络名可用，元件值/BOM 不可用**。
- `netlist.cfg` 目前为空文件：连接与名称已对齐，说明空 cfg 对这两项无影响；cfg 是否影响 BOM 待查。
- 需要 `CDSROOT` 指向目标版本；不同版本产物可能不同，因此默认固定 24.1 并写入 `export.json`。
- 只读打开设计，**不保存** `.DSN`。

## 产物

`pstxnet.dat`、`pstxprt.dat`、`pstchip.dat`、`netlist.log`、`export.log`、`export.json`。
