# WORKFLOWSPEC：wf.pcb.connector-protection

- 目的：检查每个连接器的信号是否配有 **TVS/ESD 保护**（对地钳位），输出未保护信号清单。
- 输入：`--netlist <pstxnet.dat 或目录>`、`--grounds AGND,DGND,PGND,GND`、`--out-root`（默认 `out/pcb/connector-protection/`）。
- 判据：
  1. 连接器：位号 `J*/USB*/P*` 或 primitive 含 FPC/CONN/HEADER/SOCKET；
  2. 连接器上非地、非 `NC` 的引脚 = 待查信号；
  3. 保护器件：同一网络上取引脚、且另有引脚接地，且为**分立器件**（`D*/Z*/RV*` 或 primitive 含 TVS/ESD/SMAJ/PESD/…）；
     C/R/L/FB 等无源件与 U/Q/Y/X 等 IC **不算**保护；
  4. 若本网络无保护，允许经**一个串联件**（保险丝/PPTC/电阻/电感/磁珠）到相邻网络找保护（如 J1 输入经 F1 到 15V 上的 TVS），标记 `via`；
  5. `NC` 网络跳过。
- verdict：存在未保护信号 → **WARN**；否则 PASS。
- 产物：`<run>/{findings.json, report.md, receipt.json}`。
- 实测（MTS-500，2026-12-03）：6 个连接器、75 个信号、21 有保护、**54 未保护**：
  - J1/J5 的 `VCC_IN_15V`、USB1 全部有保护（USB_5V0 经 D9、D+/D- 经 D7/D8）；
  - **J2**：`RESET#`、`TMS/SWDIO` 无 TVS（调试口，可选）；
  - **J4/J5**：`RX_P/RX_N/TD_P/TD_N` 差分对无 TVS；`EXT_EN1`、`INTER111/112` 无；
  - **U12（FPC 60P）**：43 个信号（模拟、I2C、电源）板载无钳位，依赖外部板。
- 验证：`tools/tests/test_pcb_connector_protection.py`（直连、串联间接、无源件不误判）。
- 边界：netlist 级，不含连接器屏蔽/外壳、不含封装内 ESD；对“TVS 在保险丝/热插拔之后的远端”仅按 1 跳串联识别。
