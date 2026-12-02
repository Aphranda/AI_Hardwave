# 里程碑报告：PCB 深挖能力（wf.pcb.drc / wf.pcb.spacing-probe）

Status: Draft
Domain: gov
日期：2026-12-02

## 1. 目标与结论

目标：按 GOV-M2-14..16 给 AI_Hardwave 增加“基于源文件 `.brd` 的 PCB 深挖”能力——批处理 DRC、
内层间距深挖（层/网络/坐标/实际间距/影响面）、几何级验证，并按 STANDARDS 登记与留证。

**结论：M1、M3 完成；M2 的“几何深挖”完成并可复跑；M2 的“收紧约束再跑 DRC”未打通**（Allegro Skill
约束 API 语义未确认），外部 DRC 标记可生成但仅会话级有效。M4 收尾完成。

## 2. 里程碑

| 里程碑 | 内容 | 证据 |
|---|---|---|
| M1 DRC 工作流 | `wf.pcb.drc`：副本 + `batch_drc -nographic` + 日志解析（errors/checks） | `out/pcb/drc/20261202-162741-332/`（0 错，10 阶段） |
| M2 间距深挖 | `wf.pcb.spacing-probe`：Skill 抽多边形 → 最小距离 + 最近点 + 网表 join | `out/pcb/spacing/20261202-163410-933/`（0.1272 mm，44/9 脚） |
| M3 几何路径 | 同 M2（自研线段距离），无需 IPC-2581/Gerber | 同上；`verts.txt` 可复核 |
| M2-17 约束/标记 | `--tighten`：默认 0.127 → 收紧 0.5 → **DRC 11 条**（会话内）；`axlDBCreateExternalDRC` 标记 count=1 | `out/pcb/spacing/20261202-164324-509/{tighten.txt, findings.json}`；`20261202-163936-397/{mark.il, marker_count.txt}` |
| M3 约束持久化 | `axlSaveDesign` 写盘（cwd 副本）→ `batch_drc` **复现 11 条** | `out/pcb/spacing/20261202-172142-385/{MTS-500.brd, batch_drc.log, findings.json}`（`tighten.drc_errors=11`） |
| M4 报告联动 | P9 建议条“间距扫描（多层）”含 BOTTOM `+15V-FIT/AGND` 0.1272；PDF 重出 | `out/reports/pdf/20261202-04/pcb-report.pdf` |
| M4 收尾 | registry/triage/WORKFLOWSPEC/用例/证据/账；报告 P8 接入 | `tools/tool_registry.json`、`tools/tests/test_pcb_drc.py`、`test_pcb_spacing.py`、`out/reports/pdf/20261202-02/` |

## 3. 关键数字

- MTS-500 DRC：副本 **0 错**（10 个检查阶段，3.5 s），原板 sha256 `f57c47c0…`。
- 间距：PWR03 上 `+3.3VD` vs `+15V-FIT` = **0.1272 mm**，最近点 x 65.331→65.458、y 30.6–31.0；
  引脚 44 / 9（C51… / C13…L2）——与 Allegro Measure 0.1272、DFM 0.127 三方一致。
- 测试：`wf.pcb.drc` 4 项、`wf.pcb.spacing-probe` 5 项；全量 59 项 OK。
- 门禁：doc-gate PASS（0 FAIL）；tool-gate 21（既有旧证据，无新增）。

## 4. 限制与未做

1. **约束持久化已打通（修正前结论）**：`axlCNSSetSpacing` 会话内生效（0.127→0.5，DRC 11）；`axlSaveDesign`
   会把设计写到 **cwd 下同名 `.brd`**，以 `cwd=<run>` 运行时副本被更新，`batch_drc` 跨进程复现 **11 条**。
   早期“保存不落盘”是 cwd 与副本路径不一致导致的误判。
2. **外部 DRC 标记仅会话级**：`dbdoctor` 重算 DRC 清掉标记，`batch_drc` 仍 0；持久化需注册外部 DRC 例程。
3. 圆弧按弦近似（bulge 很小时误差可忽略）；未做 IPC-2581/ODB++ 路径（M3 用 Skill 顶点替代）。
4. `run_all.py` 仍 FAIL：archive-gate（缺 input/）与 tool-gate 21（旧证据）为既有缺口。

## 5. 复现

```powershell
python tools/workflows/pcb_drc/run.py --brd <MTS-500.brd> --cdsroot E:\Hardwave\Cadence\SPB_24.1
python tools/workflows/pcb_spacing_probe/run.py --brd <MTS-500.brd> --layer ETCH/PWR03 `
  --net-a "+3.3VD" --net-b "+15V-FIT" --netlist out\sch\netlist-wf\20261202-134827\netlist `
  --cdsroot E:\Hardwave\Cadence\SPB_24.1 --mark-drc --req-mm 0.2032 --drc
```

## 6. 下一步

- 用 Cadence Skill 16.3 API PDF（网络公开）确认 `axlCNSSetSpacing` 的完整参数，或改用“外部 DRC 例程注册”
  让标记在 `batch_drc` 中持久出现；
- 把 spacing-probe 的结论接入报告 P8 的“建议”段（移动分割线/加宽/豁免）；
- 长期：接 IPC-2581/ODB++ 做全板异网间距扫描（不止单对网络）。
