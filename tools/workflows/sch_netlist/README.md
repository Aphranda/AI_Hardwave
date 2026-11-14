# 使用说明：wf.sch.netlist-export

> 把 OrCAD Capture `.DSN` 无 GUI 导出为 Allegro 网表（`pstxnet/pstxprt/pstchip`），并核对结构。
> 规格细节见 [WORKFLOWSPEC.md](WORKFLOWSPEC.md)；治理约定见根目录 `AGENTS.md`。

## 1. 前置条件

| 项 | 要求 |
|---|---|
| Cadence | SPB 24.1，默认 `D:\Hardware\Cadence\SPB_24.1`（可用 `--cdsroot` 覆盖） |
| Python | 3.10+（仓库 bundled 解释器即可） |
| 输入 | `.DSN` 只读，不得写入/改名 |

## 2. 快速开始

```powershell
python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
```

产物在 `out/sch/netlist-wf/<run-id>/`，其中：

| 文件 | 用途 |
|---|---|
| `netlist/pstxnet.dat`、`pstxprt.dat`、`pstchip.dat` | 网表三件套（后续所有分析的输入） |
| `read/netlist.json` | 结构化结果（`sch.netlist.v1`），含网络/节点/元件 |
| `receipt.json` | 凭证：输入指纹、步骤状态、计数、verdict |
| `state.json` | 续跑状态（cursor + 每步状态） |
| `logs/` | 导出过程日志 |

## 3. 参数

| 参数 | 说明 |
|---|---|
| `--design` | `.DSN` 路径（必填，除非 `--run` 续跑） |
| `--run-root` | 产物根目录，默认 `out/sch/netlist-wf` |
| `--run` | 续跑已存在的 run 目录（校验 workflow 版本） |
| `--cdsroot` | Cadence 安装根，默认 `D:\Hardware\Cadence\SPB_24.1` |
| `--stop-after` | 只跑到指定步骤（如 `--stop-after s2_export`），便于分段排查 |

## 4. 退出码

| 码 | 含义 |
|---|---|
| 0 | 完成（`verdict` 以 receipt 为准） |
| 2 | 参数/版本不符（`--run` 与当前 `WF_VERSION` 不一致时 fail-closed） |
| 非 0 | 前置检查失败（缺 `.DSN`、缺 Cadence 等），原因见 stdout/receipt |

## 5. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `No matching function for overloaded 'orExecutePst'` | 参数个数不对 | 固定 14 参，`partTypeLength=255` |
| 网络名被截断、`ORCAP-36005` | 12 参版本会按 31 字符截断 | 用 14 参 |
| 第二次调用崩溃 `0xC0000409` | 同一 tclsh 进程只能导出一次 | 每次导出起新进程 |
| 导出成功但与参考网表不一致 | 设计改动或版本差异 | 用 `tools/domains/sch/netlist_compare/run.py --ref ... --cand ...` 比对 |

## 6. 验证

```powershell
python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/<run>/netlist
python tools/gates/run_all.py
```
