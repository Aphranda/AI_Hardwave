# GOV 交接包

Status: Active
Domain: gov
Canonical: `docs/gov/GOV_HANDOFF_PLAYBOOK.md`
Related: `AGENTS.md`, `docs/README.md`, `docs/gov/GOV_TODO.md`, `docs/sch/SCH_ARCHITECTURE.md`
Last updated: 2026-11-13

## 1. 接手先做什么（30 分钟路线）

1. 读 `AGENTS.md`（权威顺序、硬规则）。
2. 读本文件（当前状态、下一步）。
3. 跑一次门禁，确认环境没坏：
   `python tools/gates/run_all.py` → 期望 `verdict=PASS`。
4. 跑一次网表链路，确认 Cadence 侧可用：
   `python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN`
   → 期望三步 DONE、`verdict=WARN`、`receipt.json` 有指纹。
5. 从 `docs/sch/SCH_TODO.md` 的“当前阻塞”接手。

## 2. 目标与已完成

目标：用规范（`STANDARDS_PROJECT_MANAGEMENT_SYSTEM_ARCHITECTURE(1).docx`）管理本仓库，并打通
“`.DSN` → 网表 → 结构化数据”的首条能力链路。

已完成（有证据）：

| 能力 | 命令 | 证据 |
|---|---|---|
| 无 GUI 导出网表 | `tools/domains/sch/dsn_export/run.py` | `out/sch/netlist-export/20261113-01/` |
| 网表读成 JSON | `tools/domains/sch/netlist_read/run.py` | `out/sch/netlist-read/20261113-01/` |
| 端到端工作流（可续跑） | `tools/workflows/sch_netlist/run.py` | `out/sch/netlist-wf/20261113-180704/` |
| 导出 vs 参考网表比对 | `tools/domains/sch/netlist_compare/run.py` | `out/sch/netlist-wf/20261113-180704/diff-vs-reference.json` |
| 中断续跑演练 | `--stop-after s2_export` → `--run` | `out/sch/netlist-wf/20261113-180541-drill/` |
| 文档门禁 + 汇总门禁 | `tools/gates/run_all.py` | `out/gov/gates/20261113-01/report.txt` |

## 3. 当前状态（一句话）

能力链路已对齐 GUI 产物（1343 网络 / 7142 节点 / 2385 元件 / 0 名称差异 / 0 连接差异）；
治理骨架可机检；**7 条契约仍是 pending，缺独立复核**。

## 4. 已知坑（别踩）

1. **一个 `tclsh` 进程只能导出一次**，第二次 `orExecutePst` 会 `0xC0000409`。
2. **`partTypeLength` 必须是 255**，否则长网络名被截断（`ORCAP-36005`），比对会“看起来有差异”。
3. **`pstchip.dat` 没有 `VALUE`**：BOM/元件值不能从当前产物取。
4. **必须固定 `CDSROOT`**（默认 24.1）；环境变量可能指向 25.1。
5. **仓库没有 Git**，所以没有 hook；门禁靠 `tools/gates/run_all.py` 手动执行，绕过要留痕。
6. **`out/` 只追加**：新运行用新 run-id，不要覆盖旧失败。

## 5. 下一步（按优先级）

1. `GOV-M1-05`：由项目负责人只读复核 7 条契约，填 `docs/CONTRACTS_REGISTRY.md` §4 模板 → 升 `active`。
2. `SCH-M2-04`：BOM/元件值入口（`pstchip` 的 `VALUE` 或改用设计属性导出）。
3. `SCH-M2-03`：`.brd` 侧网表提取（SKILL 只读），然后 `SCH-M3-01` 原理图↔PCB 差异报告。
4. `GOV-M1-04`：如果决定 `git init`，把 `run_all.py` 接成 pre-commit hook。

## 6. 交接验收（复现判据）

- `python tools/gates/run_all.py` 退出码 0；`docs`/`tools`/`tests` 数量以该命令输出为准（快照 2026-11-13：docs=15、tools=9、tests=21）；
- 网表工作流三步 DONE，`receipt.json` 的 `input_fingerprint` 与 `artifacts[].sha256` 非空；
- `netlist_compare` 对 `input/projects/TDR8TR/Schematic/allegro` 返回 `equal=True`；
- 以上任一项不成立，先修环境，不要继续写设计。
