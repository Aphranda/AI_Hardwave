# 里程碑报告：M1 治理骨架 + 网表链路

- 轮次：goal round 1（2026-11-13）
- 模板：规范 §9.2 六段
- 结论：M1 达成；7 条契约待独立复核；BOM 值与 PCB 比对未覆盖

## 0. 上轮“下一步”复议

| 上轮推荐 | 前提核验（本轮新证据） | 结论 | 本轮处置 | 对第 1 段影响 |
|---|---|---|---|---|
| 补 `netlist.cfg` 语义 | 14 参数导出后 `netlist_compare` 返回 `equal=True`；15 参数被拒；`combineStr="Value"` 无变化 | 部分不成立：截断不是 cfg 造成，而是 `partTypeLength` 默认 31 | 证伪改道：参数对齐替代 cfg 反推 | SCH-M2-01 关闭，改立 SCH-M2-04（BOM/`VALUE`） |
| 做 `.brd` 侧提取 | 本轮未动 SKILL/许可 | 未验证 | 延后 | SCH-M2-03 仍 TODO |
| 门禁接 Git hook | `Test-Path .git` = 无 | 不成立（无仓库） | 降级：`GOV-M1-04` → BLOCKED，提供 `run_all.py` | 第 3 段“门禁”结论改为“手动门禁可机检” |

## 1. 完成状态表

| 子项 | 结果 | 改动类别 | 构建/指纹/文件 | 提交号 |
|---|---|---|---|---|
| 导出参数对齐（`backup=1, ptlen=255`） | ✅ | fix | `export_netlist.tcl`；DSN sha256 `eaa0cf9a…` | 无 Git |
| 网表比对工具 + 用例 | ✅ | tooling | `netlist_compare/run.py`、`test_netlist_compare.py`（3 例） | 无 Git |
| 与参考网表逐项一致 | ✅ | verification | `diff-vs-reference.json`：`equal=True` | 无 Git |
| 中断续跑演练 | ✅ | tooling | `--stop-after`；drill run `cursor 2→3` | 无 Git |
| 汇总门禁 `run_all.py` | ✅ | tooling | `docs=9`、`tests=14` | 无 Git |
| 交接包 | ✅ | docs | `GOV_HANDOFF_PLAYBOOK.md` | 无 Git |
| 契约独立复核 | ⏳ | docs | 7 条仍 `pending` | — |
| BOM/元件值（`pstchip` 无 `VALUE`） | ❌ | — | 影响面：BOM/选型 | — |
| PCB 侧比对 | ❌ | — | 未开始 | — |

## 2. 证据

- 文档门禁：`out/gov/doc-gate/20261113-01/report.txt`（`docs=9 FAIL=0 WARN=0`）
- 用例：`out/gov/tests/20261113-01/report.txt`（14 条 OK）
- 汇总门禁：`out/gov/gates/20261113-01/report.txt`（`verdict=PASS`）
- 工作流：`out/sch/netlist-wf/20261113-180704/{state.json,receipt.json}`
- 比对：`out/sch/netlist-wf/20261113-180704/diff-vs-reference.json`
- 演练：`out/sch/netlist-wf/20261113-180541-drill/{state.json,resume.log}`
- 导出原始：`out/sch/netlist-export/20261113-01/export.json`、`out/sch/probe-cfg/`
- 未覆盖范围（`unverified_scope`）：BOM/元件值、PCB 侧、DRC/ERC、25.1 全量矩阵

## 3. 质量门

| 门 | 结论 | 证据 |
|---|---|---|
| 契约 | ⚠️ 7 条已登记但 `pending`（无独立复核） | `docs/CONTRACTS_REGISTRY.md` §5 |
| 边界 | ✅ 只读导出、不保存 `.DSN`；`out/` 只追加 | `export.json` 无写操作；run 目录独立 |
| 失败 | ✅ fail-closed：版本/指纹不匹配拒续跑；失败留日志 | `resume-mismatch.log`、`export.log` |
| 版本 | ✅ `CDSROOT` 固定 24.1 并写入 receipt | `receipt.json.inputs.cdsroot` |
| 证据 | ✅ 指纹 + 哈希 + 可复跑命令 | 本文件 §2 |
| 安全 | ✅ 未触碰不可逆操作；未改 `.DSN`/`.brd` | 全程只读设计 |

## 4. 偏差与残余

**偏差**

| 原计划 | 实际 | 理由 | 影响 |
|---|---|---|---|
| 反推 `netlist.cfg` | 改为对齐 14 个参数 | cfg 为空时连接/名称已一致，说明 cfg 非截断主因 | 少走弯路，BOM 问题另立 |
| 门禁接 hook | `BLOCKED` + `run_all.py` | 仓库无 Git | 提交前仍需人工执行，靠周审计 |
| 演练目录 `netlist-wf` | 首跑落到 `netlist-export` | `--run-root` 默认值写错 | 已修复并改名迁移 |

**残余**

| # | 残余 | 状态 | 归属门 | 触发条件 | 影响面 | 复验判据 | 闭环里程碑 |
|---|---|---|---|---|---|---|---|
| R1 | `pstchip.dat` 无 `VALUE` | OPEN | 证据 | 需要 BOM | BOM/选型 | 导出产物含 `VALUE` 或属性导出可用 | SCH-M2-04 |
| R2 | 契约全 `pending` | OPEN | 契约 | 任何下游依赖契约 | 信任链 | 7 条中 ≥3 条 `active` 且有复核单 | GOV-M1-05 |
| R3 | 无 Git hook | MITIGATED | 证据 | 提交前 | 门禁执行力 | `git init` 后 hook 拦截一次 | GOV-M1-04 |
| R4 | PCB 侧未提取 | OPEN | 版本 | 开始比对 | 一致性检查 | `.brd` net→pin JSON 产出 | SCH-M2-03 |

## 5. 提交与凭证

| 类型 | 内容 | 凭证 |
|---|---|---|
| 代码/工具 | `export_netlist.tcl`、`netlist_compare/run.py`、`run_all.py`、`run.py`（`--stop-after`） | 用例 14 条 + 比对 `equal=True` |
| 文档 | 三件套、契约表、交接包、索引 | 文档门禁 `PASS` |
| 证据 | 上述 `out/**` | 见 §2 |

无 Git 仓库，故无 commit 号；凭证以 receipt + 门禁报告为准。

## 6. 下一步

1. `GOV-M1-05`：负责人只读复核契约（模板 §4），先把 `SCH-NET-01/02/03` 升 `active`。
2. `SCH-M2-04`：BOM/元件值入口。
3. `SCH-M2-03`：`.brd` 侧提取 → `SCH-M3-01` 差异报告。
4. 若 `git init`：接 hook，完成 `GOV-M1-04`。
