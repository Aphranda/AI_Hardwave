# WORKFLOWSPEC：wf.sch.review-diff

- 目的：对比两版网表的**核心拓扑簇**，输出「核心改动 / 设计修订」。
- 输入（二选一）：
  - **基础件模式（推荐）**：`--old-topology`、`--new-topology`（各为 `topology.json`）；
  - 直算模式：`--old`、`--new`（各为 `pstxnet.dat`，内部先抽拓扑）。
- 步骤：s1 前置 → s2 两侧拓扑（调用 domain）→ s3 簇级对比 → s4 凭证。
- 产物：`diff.json`（记录数组）、`diff.md`、`receipt.json`、`old/`、`new/` 拓扑快照（run 目录只追加）；
  报告由 `report.py` 渲染到 `out/reports/<run-id>/`（html/md/pdf）。
- 位号重映射：两侧单边芯片按“primitive + 每簇(主角色, 角色集, 成员数)”签名配对；
  唯一匹配记 `RENUMBERED_PART`（INFO），多候选记 `AMBIGUOUS_PART`（WARN），歧义不猜。
- 判定：对比成功即 PASS；差异分为 `CORE_CHANGE`（芯片增删）与 `DESIGN_REVISION`（簇增删/规模变化）。
- 已知限制：簇签名未含元件值；并联只比数量；跨版本位号重映射尚未接入（v1 用簇签名规避）。
