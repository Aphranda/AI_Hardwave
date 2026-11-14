# REVIEW / 差分极性（子域）

Status: Active
Domain: review
Canonical: `docs/review/polarity/README.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`
Last updated: 2026-11-14

## 范围

差分对配对、引脚极性（datasheet）、跨层端口、端到端路径与反相定位。

## 入口

- 工作流：`wf.sch.diffpair-polarity`（`tools/workflows/sch_diffpair/`），使用说明见该目录 `README.md`；
- 数据：`pinmap.json` / `passthrough.json` / `baseline.json` / `waivers.json`；
- 契约：`SCH-DIFF-01`（pending）。

## 状态

已交付（`REVIEW-M1-01`）；8TR 与 Clock Card 均实跑出结论。
