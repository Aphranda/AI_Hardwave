# WORKFLOWSPEC：wf.pcb.spacing-probe

- 目的：对 `.brd` 副本上的任意两个网络/一层铜皮算**最小间距与最近点**，用于 DFM 间距告警的深挖
  （不改约束、不依赖 GUI、不碰原板）。
- 输入：`--brd <file.brd>`、`--layer <ETCH/层名>`（默认 `ETCH/PWR03`）、`--net-a`、`--net-b`、
  `--netlist <pstxnet.dat 或目录>`（可选，join 引脚）、`--cdsroot`、`--out-root`（默认 `out/pcb/spacing/`）。
- 步骤：s1 前置 → s2 Skill 抽多边形 + Allegro 批处理 → s3 计算 → s4 凭证。
- 实现要点：
  - 复制 `.brd` 到 `<run>/`，`allegro -p . -expert -nographic -s load.scr <copy>`；
  - Skill 按 `axlDBGetShapes("ETCH/<层>")` + `s->net->name` 过滤，`axlPolyFromDB` 取 `->vertices` 写 `verts.txt`；
  - Python 用线段-线段距离求两网络所有 shape 两两最小距离与最近点对。
- 产物：`<run>/{verts.txt, dump.il, load.scr, findings.json, receipt.json}`。
- 判定：算出距离 → PASS；失败（无 shape/无顶点/命令失败）→ FAIL。
- 验证：`tools/tests/test_pcb_spacing.py`（解析、线段距离、最小间距、缺输入）。
- 实测：MTS-500 / PWR03 / `+3.3VD` vs `+15V-FIT` → **0.1272 mm**，最近点 x≈65.33–65.46、y≈30.6–31.0，
  与 Allegro Measure 截图一致；两网络分别 44 / 9 个引脚（网表 join）。
- 边界：只算**几何间距**，不判断规则归属（BGA/开阔、电压等级）——那部分由 `wf.pcb.dfm-review` 的
  IPC/公司规则口径与人工判定承接；圆弧按弦近似（bulge 很小时误差可忽略）。
