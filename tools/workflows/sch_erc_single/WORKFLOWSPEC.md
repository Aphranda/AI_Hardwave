# WORKFLOWSPEC：wf.sch.erc-single-node

- 目的：把“只有 1 个节点的网络”按性质分类（POWER / TESTPOINT / NC / SIGNAL），供 ERC 审查使用。
- 输入：`--netlist <pstxnet.dat>`，可选 `--project`；输出根 `--out-root`（默认 `out/sch/erc-single/`）。
- 步骤：s1 前置 → s2 分类 → s3 凭证。
- 产物：`findings.json`（每网一条）、`report.md`（表格）、`receipt.json`（counts/verdict）。
- 判据（启发式，需求确认）：
  - `NC`：网名含 NC/NO_CONNECT/DNU，或引脚名 NC；
  - `TESTPOINT`：网名形如 TPxx/TEST_POINT；
  - `POWER`：网名含 VDD/VCC/3V3/1V8/VREF 等 → 单点即“电源悬空”，判 FAIL；
  - 其余 `SIGNAL` → 悬空信号，判 WARN。
- verdict：有 POWER → FAIL；仅有 SIGNAL/TESTPOINT → WARN；无单点网 → PASS。
- 边界：未解析 `pstchip` 的 pin use；分类基于命名约定，项目规范不同会改变判级。
