# WORKFLOWSPEC：wf.sch.erc-power

- 目的：找出“电源类网络没有被驱动”的情况（ERC-02）。
- 输入：`--netlist <pstxnet.dat>`，可选 `--project`；输出根 `--out-root`（默认 `out/sch/erc-power/`）。
- 步骤：s1 前置 → s2 检查 → s3 凭证。
- 判据（启发式）：
  - 电源网络：网名含 VDD/VCC/3V3/5V0/1V8/2V5/AVDD/DVDD/VIN/VREF，或节点引脚名为电源类；
  - 驱动源：引脚名 VOUT/OUT/SW/LX/PWR_OUT，或器件型号形如 TPS/LM/ADP/LT/MIC/MAX/ISL/MP/SY；
  - 无驱动源且只有 1 个节点 → `UNDRIVEN`（**FAIL**）；
  - 无驱动源但多节点（多为负载/电容）→ `LOAD_ONLY`（**WARN**，可能由电源端口或平面驱动，未建模）。
- verdict：有 UNDRIVEN → FAIL；仅 LOAD_ONLY → WARN；否则 PASS。
- 已知案例：AD4080 的 `VDDIO` 为**内部生成、外部去耦**的电源节点，在网表中表现为“单节点、无驱动源”，
  按项目决定仍判 `UNDRIVEN`（不设豁免）。
- 边界：未解析 pstchip 电气类型；电源符号/平面不建模，`LOAD_ONLY` 可能为假阳性。
