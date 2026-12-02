# WORKFLOWSPEC：wf.sch.erc-power

- 目的：找出“电源类网络没有被驱动”的情况（ERC-02）。
- 输入：`--netlist <pstxnet.dat>`，可选 `--project`；输出根 `--out-root`（默认 `out/sch/erc-power/`）。
- 步骤：s1 前置 → s2 检查 → s3 凭证。
- 判据（启发式）：
  - 电源网络：网名含 VDD/VCC/3V3/3.3V/5V0/1V8/1V2/2V5/AVDD/DVDD/VREF、带前缀的 `+3.3VD`/`+4.5V`/`+15V`、
    `USB_5V0`/`VBUS`、`DCIN` 等；自动命名网（`N####`）只按网名判定，不按引脚名兜底；
    地网（`*GND`）与 `NC` 网不参与电源网判定；
  - 驱动源：引脚名 VOUT/OUT/SW/LX/PH/PWR_OUT/VREG/VO 前缀；只有在拿不到引脚名时，才用器件型号（TPS/LM/ADP/…）兜底；
  - 无驱动源但含连接器（`J*`/`USB*`）节点 → `PORT_DRIVEN`（**WARN**，端口供电未建模，需人工确认）；
  - 无驱动源且只有 1 个节点 → `UNDRIVEN`（**FAIL**）；
  - 无驱动源但多节点（多为负载/电容）→ `LOAD_ONLY`（**WARN**，可能经磁珠/平面驱动，未建模）。
- verdict：有 UNDRIVEN → FAIL；有 PORT_DRIVEN / LOAD_ONLY → WARN；否则 PASS。
- 已知案例：AD4080 的 `VDDIO` 为**内部生成、外部去耦**的电源节点，在网表中表现为“单节点、无驱动源”，
  按项目决定仍判 `UNDRIVEN`（不设豁免）。
- 边界：未解析 pstchip 电气类型；电源符号/平面不建模，`LOAD_ONLY`/`PORT_DRIVEN` 可能为假阳性。
- 变更（2026-12-02）：补齐 `+`/`USB_`/`VBUS`/`DCIN` 命名；新增 `PORT_DRIVEN` 分类，避免把连接器供电判成 `LOAD_ONLY`；
  回归用例 `tools/tests/test_review_fixes.py`。
