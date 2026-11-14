# SCH 待办

Status: Active
Domain: sch
Canonical: `docs/sch/SCH_TODO.md`
Related: `docs/sch/SCH_ARCHITECTURE.md`, `docs/sch/SCH_TASK_PROGRESS.md`, `docs/gov/GOV_TODO.md`
Last updated: 2026-11-13

## 文档接口与状态规则

只写本域任务状态；语义进 `SCH_ARCHITECTURE.md`，单次结果进 `SCH_TASK_PROGRESS.md`。
task ID 格式 `SCH-M<里程碑>-<NN>`；`DONE` 必须给证据路径。

## 已有基线

- 无 GUI 导出链路已验证：`.DSN` → `pstxnet/pstxprt/pstchip`，约 5.5 s/次。
- 读取链路已验证：1343 网络 / 7142 节点 / 2385 元件（与 2026-03 参考网表一致）。
- 工作流 `wf.sch.netlist-export` v1 可恢复、有 receipt。
- 参考网表在 `input/projects/TDR8TR/Schematic/allegro/pst*.dat`（2026-03-26，PSTWRITER 24.1.0）。

## 当前主线

M2：把网表从“能读”推进到“能比对”——先补齐配置语义（去掉名称截断），再做 PCB 侧网表对比。

## 里程碑总览

| 里程碑 | 目标 | 退出门禁 |
|---|---|---|
| SCH-M1 打通导出与读取 | DSN → 网表 → JSON | 计数一致、receipt 有指纹 |
| SCH-M2 配置对齐与比对基础 | 导出参数对齐 + PCB 侧提取 | 与本域参考网表名称级一致 |
| SCH-M3 一致性检查 | 原理图 ↔ PCB 差异报告 | 差异可定位到网络/器件/引脚 |
| SCH-M4 规模与自动化 | 多设计批处理、回归基线 | 批量可复跑、失败可隔离 |

## 分阶段任务

| ID | 任务 | 状态 | 完成或退出门禁 |
|---|---|---|---|
| SCH-M1-01 | 无 GUI 打开 `.DSN`（Capture DB Tcl） | DONE | `tools/domains/sch/dsn_export/export_netlist.tcl` 运行成功 |
| SCH-M1-02 | 生成三份网表并校验产物 | DONE | `export.json` 含 3 个产物哈希 |
| SCH-M1-03 | 解析为 JSON + 摘要 + 结构检查 | DONE | `out/sch/netlist-read/20261113-01/summary.md` |
| SCH-M1-04 | 工作流封装（状态机/续跑/receipt） | DONE | `out/sch/netlist-wf/20261113-175848/receipt.json` |
| SCH-M1-05 | 与 2026-03 参考网表交叉校验计数 | DONE | 两份 summary：1343/7142/2385 一致 |
| SCH-M1-06 | 续跑与 fail-closed 校验 | DONE | `resume-check.log`（WARN，退出 0）、`resume-mismatch.log`（退出 3） |
| SCH-M1-07 | 中断演练：s2 后暂停再续跑 | DONE | `out/sch/netlist-wf/20261113-180541-drill/`（cursor 2→3，receipt WARN） |
| SCH-M2-01 | 导出参数对齐（`partTypeLength=255`） | DONE | 与参考网表 `equal=True`，0 名称/0 连接差异（671 个长名） |
| SCH-M2-02 | 25.1 与 24.1 导出差异矩阵 | TODO | 两版本产物逐项差异报告 + 选型结论（12 参数模式已观察到字节数相同） |
| SCH-M2-03 | `.brd` 侧网表提取（SKILL 只读） | TODO | 板级 net→pin 清单 JSON |
| SCH-M2-04 | `pstchip.dat` 的 `VALUE`/BOM 信息缺失 | TODO | 导出产物含元件值，或改用设计属性导出 BOM |
| SCH-M2-05 | 差分极性检查工作流 v1（含层次端口） | DONE | `out/sch/diffpair/20261113-222813/`；端口表 2083 行、跨层交叉 6 处、引脚冲突 2 条 |
| SCH-M2-06 | 引脚功能表扩充（AD4080 DCK/CNV/DCO、J2/J51） | DOING | AD4080 已按 datasheet 录入（A4/A5=CNV±、A7=CLK−、B7=CLK+）；J2/J51 待补 |
| SCH-M2-07 | 穿越分类（端接/同对/改名对交叉） | DONE | 27 条分为端接 17、改名对交叉 10、同对 0 |
| SCH-M2-08 | 差分检查的自动化用例 | DONE | `tools/tests/test_diffpair.py`（4 条），全套 25 tests OK |
| SCH-M2-09 | 回归基线（计数漂移告警） | DONE | `tools/domains/sch/diffpair/baseline.json`；漂移为 0 |
| SCH-M2-10 | 块↔子页三方核对（钉死接反侧） | DONE | 6 处全部判定为 parent 侧；1 个块匹配失败 |
| SCH-M2-11 | 可执行改图清单（fixlist.md，带网表坐标） | DONE | `out/sch/diffpair/<run>/fixlist.md` |
| SCH-M2-12 | 豁免机制（已复核接受项不计入 verdict） | DONE | `tools/domains/sch/diffpair/waivers.json` + 报告“已豁免”段 |
| SCH-M2-13 | 修复 R1/R2：s4 崩溃降级 + 基线绑定网表指纹 | TODO | 缺 tclsh 时退出码 0、receipt 有 unverified_scope |
| SCH-M2-14 | 修复 R3/R4：豁免后计数自洽 + validation 指向用例 | TODO | 分类计数之和等于 crossings |
| SCH-M2-15 | 修复 R5：块↔子页按实现名匹配 | TODO | unmatched_blocks=0 或有明确多候选记录 |
| SCH-M2-16 | A1：证据结构补齐（command.txt/environment.json/summary.json/logs） | TODO | 与 GOV 第 51 行一致 |
| SCH-M2-17 | A2/A3：WorkflowSpec 步骤字段 + state.json 顶层状态 | TODO | 步骤含 timeout/retry/on_failure/idempotent |
| SCH-M2-18 | A4：契约 + 架构 + 索引覆盖差分能力 | TODO | `SCH-DIFF-01` 登记、SCH_ARCHITECTURE 增节、README 加行 |
| SCH-M2-19 | 差分路径检查（s6）：建边规则 + 直通模型 + 接入工作流 | DOING | `pathcheck.py` 基线 paths=0；待补 passthrough |
| SCH-M3-01 | 原理图 ↔ PCB 差异报告 | TODO | 差异 CSV + 定位到页/器件 |
| SCH-M3-02 | 单点网/悬空引脚评审清单 | TODO | 19 个单点网逐条结论 |
| SCH-M3-03 | 原理图 ↔ 板级连接性审计（as-built 对照） | DONE | `out/sch/analysis/20261113-01/report.md`，16 类发现 |
| SCH-M4-01 | 批量模式（多 `.DSN`，失败隔离） | TODO | 批量 summary + 每设计 receipt |

## 当前阻塞

1. **`pstchip.dat` 缺 `VALUE`**：不影响连通性/网络名，但 BOM 与元件值不可从该产物获取；`SCH-M2-04` 需要另找入口（设计属性导出或配置 key）。
2. **PCB 侧提取未验证**：`SCH-M2-03` 需要先确认 SKILL 批处理入口（`allegro -batch`）在本机许可下可用。

## 完成定义

- 产物 + receipt + summary 三件齐备；
- 计数与参考网表一致，或差异有逐条解释；
- 不在网表侧“修数据”掩盖原理图问题；
- 相关契约状态同步更新。
