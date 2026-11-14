# REVIEW / 图↔板一致性（子域）

Status: Active
Domain: review
Canonical: `docs/review/board/README.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`
Last updated: 2026-11-14

## 范围

原理图网表 vs 板级 IPC-D-356 的连接关系比对（pin/net 级），不含几何与约束。

## 入口

- 工作流：`wf.sch.board-audit`（`tools/workflows/sch_board_audit/`）：`brd_ipc` → `sch_audit`；
- 差异 CSV：`out/sch/audit/<run-id>/*.csv`。

## 状态

已交付（`REVIEW-M1-02`）；4 月板 IPC 后 `swap=0`，差异仅测试点/地脚。
