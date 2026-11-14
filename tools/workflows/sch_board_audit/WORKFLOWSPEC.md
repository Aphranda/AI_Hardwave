# WORKFLOWSPEC：wf.sch.board-audit

- 输入：`--brd`（.brd）、`--netlist`（pstxnet.dat）
- 步骤：s1 导出 IPC（`brd_ipc`）→ s2 图↔板审计（`sch_audit`）
- 产物：`<run>/board.ipc`、`<run>/audit/`、`<run>/receipt.json`
- 判定：两步都 DONE → PASS，否则 FAIL（不隐藏失败）
- 接口：`api.run(brd, netlist, out_root)` 供 GUI 页签调用
