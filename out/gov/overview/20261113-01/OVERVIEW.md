# AI_Hardwave 总览（全链路复核）

- 日期：2026-11-13
- 复核方式：重跑各链路 + 门禁；下列数字均为本次运行实测，非引用旧结论。

## 1. 链路与结果

| 链路 | 命令 | 实测结果 | 判定 |
|---|---|---|---|
| 网表导出 | `tools/workflows/sch_netlist/run.py --design …DSN` | 3 文件、约 7 s | ✅ |
| 网表读取 | `tools/domains/sch/netlist_read/run.py` | 1343 网络 / 7142 节点 / 2385 元件 | ✅ |
| 网表比对 | `netlist_compare --ref allegro --cand out/.../netlist` | `equal=True`，only_ref=0，only_cand=0，connection_diffs=0 | ✅ |
| 图↔板审计 | 4 月板重导 IPC 后 `sch_audit` | sch 7142 / brd 7168；**swap=0**；split=0；nc=0；only_sch=16；only_brd=42 | ⚠️ 结构性差异（见 §3） |
| 差分极性 | `wf.sch.diffpair-polarity`（`20261113-231425-370`） | 101 对 / 落单 0；引脚冲突 6；端口交叉 6；三方 6（全 parent）；路径 36、反相 8、未建模 40 | ❌ FAIL（有确定缺陷） |
| 门禁 | `tools/gates/run_all.py` | docs=16、tool_docs=8、29 tests、PASS | ✅ |

## 2. 差分极性明细（本次运行）

- 引脚级反接 6 条：`U59.7 DM→D_P`、`U59.8 DP→D_N`、`U70.14 C0N→SSRX2_P`、`U70.15 C0P→SSRX2_N`、`U70.18 B0N→SSRX1_P`、`U70.19 B0P→SSRX1_N`（均 datasheet 级）；
- 端到端反相 8 组（去重后）：全部经 U70 的 B0/C0 分支到 J57 的 SSRX1/2；
- 跨层端口交叉 6 处：SATA1_RX（2）、CLK_SAMP（2）、SFP_RX（2），三方核对 issue 全为 `parent`；
- 未判定：`path_unmodeled=40`（出板连接器按边界停住）、`unmatched_blocks=1`、改名对交叉 10（需审查）。

## 3. 图↔板差异（未定性，且存在版本前提）

> 版本前提：板/IPC 为 2026-02-12，参考网表 2026-03-26，DSN 2026-08-24——**板落后约 1 个版本**。下列差异首先应视为版本差异。


用 **2026-04-08 板重导 IPC**（`out/sch/audit/20261113-02/board_20260408.ipc`）重跑后，原先 32 处 `swap` 全部消失，只剩 16/42 的结构差异：

- `only_sch=16`：图上有、板上无；
- `only_brd=42`：板上有、图上无；
- `swap=0`：此前 32 处网络名交换是 **2 月 IPC 与 8 月原理图的版本差**，不是设计错误。
- **逐条定性（CSV 已导出）**：`only_brd=42` = 26 个 `N/C`（测试点/未装配焊盘，前缀 `T`）+ 16 个 `GND`（`J` 连接器地脚）；`only_sch=16` 全为 `J` 连接器的 `GND` 脚。属**结构/装配差异**，与极性无关。
- 明细：`out/sch/audit/20261113-03/{pin_only_sch,pin_only_brd,single_node_nets}.csv`

本报告只记录事实，未做归因。

## 4. 治理状态

| 项 | 实测 |
|---|---|
| 文档 | 16 篇，元数据/命名/索引/链接全过 |
| `tools/**.md` | 8 篇，标题/冲突标记/链接通过（新增扫描） |
| 工具登记 | 11 个：OFFLINE 9、DEVICE_READ 2；判型表一一对应 |
| 契约 | 8 条，全部 `pending`（缺独立复核签字） |
| 用例 | 29 条（含集成用例 1 条、路径建边 1 条、去重 1 条） |

## 5. 已知问题清单（按优先级）

1. **U70 B0/C0 RX 反接**（4 条 datasheet）——影响 USB3 接收；
2. **U59 DPDM 反接**（2 条 datasheet）——影响 USB2 枚举；
3. 父页 6 处端口交叉——按 `fixlist.md` 修父页，勿改子页；
4. 图↔板 16/42 差异未归因；
5. 设计缓存里 3212 符号为 20 脚且编号与 datasheet 错位（`B0p=18` vs `19`），已判定以 datasheet 为准；
6. 契约全 pending，verdict 语义尚无独立复核。

## 6. 复跑命令

```powershell
python tools/gates/run_all.py
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/20261113-214432/netlist
python tools/workflows/sch_diffpair/run.py --netlist out/sch/netlist-wf/20261113-214432/netlist/pstxnet.dat --dsn input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
python tools/domains/sch/sch_audit/run.py --netlist out/sch/netlist-wf/20261113-214432/netlist/pstxnet.dat --ipc input/projects/TDR8TR/Schematic/allegro/tdr_8tr_probe_unit.ipc --out out/sch/audit/<run-id>
```
