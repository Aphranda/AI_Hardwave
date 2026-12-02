# WORKFLOWSPEC：wf.pcb.ground-split

- 目的：检查“地分割”是否被信号跨越，并给出跨分割网络到最近地桥的距离（回流绕行距离）。
- 输入：`--netlist <pstxnet.dat 或目录>`、`--ipc <IPC-D-356>`（引脚坐标）、`--grounds AGND,DGND,PGND`、
  `--out-root`（默认 `out/pcb/ground-split/`）。
- 判据：
  1. 地网络上的元件归属哪些地；
  2. 同时挂 ≥2 个地的元件 = **地桥**（bridges）；
  3. 一个网络的引脚分属不同地 → **跨分割**（crossing）；经串联 R/L/FB 连接的相邻网络合并判断
     （只合并“非地、非电源”两侧，避免上拉/下拉把网络误并到电源/地）；
  4. 用 IPC 引脚坐标算跨分割网络到最近地桥的直线距离（回流绕行距离）。`N####` 桩网络若其唯一邻居已被报告则去重。
- verdict：存在跨分割 → **WARN**；否则 PASS。
- 产物：`<run>/{findings.json, report.md, receipt.json}`。
- 实测（MTS-500，2026-12-02）：地桥 `FB14/ FB6 / Z1`；跨分割 **31** 条（信号 28 / 电源 2 / NC 1）：
  AGND↔DGND 44→去重后 24 条（I2C1、SC0-4、SD0-4、USART2-6），DGND↔PGND 9 条（SPI1_NSS、TRIG_SUBCARD、TXN/TXP、USART1），
  AGND↔PGND 2 条（+15V、+15V-FIT，经 Z1 TVS）。
- 验证：`tools/tests/test_pcb_ground_split.py`（桥/跨分割/串联合并/去重/坐标归一）。
- 边界：v1 是“引脚域 + 桥距离”，不是走线几何；走线是否真的跨过铜皮缺口需要 cline 几何
  （Allegro 未暴露可直接枚举的 cline API，后续用 artwork/ODB++ 方案）。
