# WORKFLOWSPEC：wf.pcb.spacing-probe

- 目的：对 `.brd` 副本上的任意两个网络/一层铜皮算**最小间距与最近点**，用于 DFM 间距告警的深挖
  （不改约束、不依赖 GUI、不碰原板）。
- 输入：`--brd <file.brd>`、`--layer <ETCH/层名>`（默认 `ETCH/PWR03`）、`--net-a`、`--net-b`、
  `--netlist <pstxnet.dat 或目录>`（可选，join 引脚）、`--cdsroot`、`--out-root`（默认 `out/pcb/spacing/`）。
- 全层扫描（`--sweep`）：导出该层所有带网络的 shape，两两算最小间距，输出 ≤ `--threshold`（默认 0.5 mm）的 pair 列表（升序）。
  MTS-500 PWR03 实测：≤0.6 mm 共 **13 对**，最低 `+4.5V-FIT1/+4.5VA2` = 0.1271 mm、`+4.5V-FIT3/+4.5VA5` = 0.1272、
  `+15V-FIT/+3.3VD` = 0.1272；另有 `+15V/+15V-FIT` = 0.2078（与 RULES 报告 8.18 mil 一致）。
- 处置清单（`--triage`，需配合 `--sweep`）：把每对转成“电压/缺口/引脚/建议动作”，写 `<run>/TRIAGE.md`；
  缺口 = `max(0, 0.2032 − 间距)`，低于 0.5 时给“记录豁免或外扩”建议；`--netlist` 用于引脚数。
- 多层扫描（`--layers "ETCH/GND02,ETCH/BOTTOM"`）：单次 Skill 导出多层，层内两两比较（bbox 预筛加速），
  写 `findings.layers[]` 与合并 `TRIAGE.md`。MTS-500 实测：GND02 3 网 2 对（DGND/PGND 0.2184、AGND/DGND 0.414）；
  BOTTOM 12 网 9 对（+15V-FIT/AGND **0.1272**、DCIN/N16752242 0.1272、DGND/N40601 0.1272 等）。
- 单层/多层/单对三种模式互斥：`--layers` > `--sweep` > `--net-a/--net-b`。
- 步骤：s1 前置 → s2 Skill 抽多边形 + Allegro 批处理 → s3 计算 → s4 凭证。
- 实现要点：
  - 复制 `.brd` 到 `<run>/`，`allegro -p . -expert -nographic -s load.scr <copy>`；
  - Skill 按 `axlDBGetShapes("ETCH/<层>")` + `s->net->name` 过滤，`axlPolyFromDB` 取 `->vertices` 写 `verts.txt`；
  - Python 用线段-线段距离求两网络所有 shape 两两最小距离与最近点对。
- 产物：`<run>/{verts.txt, dump.il, load.scr, findings.json, receipt.json}`。
- 判定：算出距离 → PASS；失败（无 shape/无顶点/命令失败）→ FAIL。
- 可选 DRC 标记（M2-17）：`--mark-drc` 用 `axlDBCreateExternalDRC(list("Shape to Shape" "<req>mm" "<层>") <最近点> "<层>" nil nil "<实测> mm")` 在副本上生成外部 DRC 标记，`--req-mm` 指定阈值（默认 0.2032）；`--drc` 再跑 batch_drc 验证。
  **已知限制**：外部 DRC 标记只在当前 Skill 会话有效（`marker_count.txt` = 1），`dbdoctor` 重算 DRC 会清掉，`batch_drc.log` 仍为 0；要持久化需注册成外部 DRC 例程（未做）。
- 约束收紧（M2-17，已验证）：`--tighten` 在**同一 Skill 会话**内
  `axlCNSGetSpacing("" "<层子类>" 'shape_shape)` → `axlCNSSetSpacing(nil "<层子类>" 'shape_shape <req>)` →
  `axlDRCUpdate(t)` → `axlDRCGetCount()`，结果写 `tighten.txt`；随后对**已写盘的副本**跑 `batch_drc -nographic`，
  把跨进程 DRC 条数写 `findings.tighten.drc_errors`。
  MTS-500 实测：默认 **0.127** → 收紧 0.5 → 会话内 11 条、`batch_drc` 复现 **11 条**（副本 sha256 记录在案）。
- 验证：`tools/tests/test_pcb_spacing.py`（解析、线段距离、最小间距、缺输入）。
- 实测：MTS-500 / PWR03 / `+3.3VD` vs `+15V-FIT` → **0.1272 mm**，最近点 x≈65.33–65.46、y≈30.6–31.0，
  与 Allegro Measure 截图一致；两网络分别 44 / 9 个引脚（网表 join）。
- 边界：只算**几何间距**，不判断规则归属（BGA/开阔、电压等级）——那部分由 `wf.pcb.dfm-review` 的
  IPC/公司规则口径与人工判定承接；圆弧按弦近似（bulge 很小时误差可忽略）。
