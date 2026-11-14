# WORKFLOWSPEC：wf.sch.review-topology

- 目的：识别核心器件（U/J/T/Y/X/D）引脚周边的无源拓扑角色，供版本审图对比与单版审查使用。
- 输入：`--netlist <pstxnet.dat>`；输出根 `--out-root`（默认 `out/sch/review-topology/`）。
- 步骤：s1 前置（网表存在）→ s2 拓扑抽取（调用 `tools/domains/sch/review_topology/run.py`）→ s3 凭证。
- 产物：`<run>/topology/topology.json`、`topology/summary.md`、`<run>/receipt.json`。
- 角色：BYPASS / BYPASS_RAIL / FILTER_RC / FILTER_LC / SERIES_R / SERIES_L / DIFF_TERM /
  AC_COUPLE / PULLUP / PULLDOWN / DAMPING / OPEN / TRUNCATED。
- 判定：s2 失败 → FAIL；否则 PASS。**角色计数本身不作为对错判定**，只作为拓扑快照。
- 边界：深度 3 跳；GND 引脚不展开；有源器件内部不建模；无 `VALUE`（不判阻容值）。
