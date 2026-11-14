# 治理审计（2026-11-14）

- 范围：`AGENTS.md` §3 硬约束、`docs/README.md` 索引、契约登记、工具登记/判型、进度与证据
- 结论：**发现 1 项 FAIL（输入只读被破坏）+ 1 项 WARN（证据被覆盖）**，其余 PASS

| 级别 | 领域 | 发现 | 原因 | 建议 |
|---|---|---|---|---|
| FAIL | 输入只读 | `input/` 下出现本次运行产生的锁/日志文件：<br>- `projects/TDR_Core_Clock_Card/Schematic/TDR_CORE_CLOCK_CARD.DSNlck`（09:44）<br>- `projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSNlck`（09:30）<br>- `projects/TDR8TR/Schematic/allegro/allegro.jrl`、`signoise.log`、`backup.brd`（2026-11-13） | Capture/Allegro 打开设计时在源目录写锁与日志；工具链未把它们重定向到 `out/` | 1) 短期：确认后清理这些衍生文件；2) 中期：导出前复制 DSN 到 `out/_work/<run>/` 再打开；3) 门禁：增加 `input-immutability` 检查（基线 mtime 之后不得有新增/修改） |
| WARN | 证据只追加 | `out/sch/review-diff/20261114-111941/report.{html,md,pdf}` 在同一 run 目录被重写 3 次 | 报告渲染脚本直接覆盖 run 目录内文件 | 渲染产物改为写 `out/reports/<run-id>/` 或 `run/render-<ts>/`；run 目录保持只追加 |
| INFO | 契约 | 9 条契约全部 `pending` | 缺独立复核签字（`REVIEW-M3-02`） | 安排独立复核后升 `active` |
| PASS | 索引 | `docs/README.md` 无重复索引行 | — | — |
| PASS | 工具登记 | 登记表与判型表 1:1，引用文件均存在 | — | — |
| PASS | 进度文件 | 四份 `*_TASK_PROGRESS.md` 均 ≤200KB、有 checkpoint、按日期倒排 | — | — |
| PASS | 文档元数据 | doc-gate 全绿（元数据/命名/链接/索引） | — | — |

## 需要决策

1. `input/` 下的 `*.DSNlck`、`allegro.jrl`、`signoise.log`、`backup.brd` 是否清理（属历史工具产物，非设计内容）；
2. 是否把导出流程改为「先复制 DSN 到 out 再打开」，以根治锁文件落进 `input/`；
3. 是否给门禁加 `input-immutability` 检查（基线快照 + mtime 比对）。
