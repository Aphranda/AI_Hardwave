# WORKFLOWSPEC：wf.sch.board-audit

- 输入：`--brd`（.brd）、`--netlist`（pstxnet.dat）、`--cdsroot`（Cadence 安装根；默认取环境变量 `CDSROOT`，
  否则 `D:\Hardware\Cadence\SPB_24.1`）
- 步骤：s1 导出 IPC（`brd_ipc`）→ s2 图↔板审计（`sch_audit`）
- 产物：`<run>/board.ipc`、`<run>/audit/`、`<run>/receipt.json`
- 判定：两步都 DONE → PASS，否则 FAIL（不隐藏失败）
- 接口：`api.run(brd, netlist, out_root)` 供 GUI 页签调用
- 仓库根：由 `__file__` 推导（不再硬编码绝对路径，2026-12-02 修复）
- 回归：`tools/tests/test_review_fixes.py`（仓库根与入口存在性）
