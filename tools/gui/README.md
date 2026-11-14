# AI_Hardwave GUI 平台（页签式）

GUI 是平台：主界面用 Notebook 页签承载功能，每个页签调用一条已登记的工作流（经其 `api.py`）。

```powershell
python tools/gui/app.py
```

| 页签 | 调用的工作流 | 产物 |
|---|---|---|
| 差分极性检查 | `wf.sch.diffpair-polarity` | `out/gui/diffpair/<run-id>/` |
| 图↔板审计 | `brd_ipc` → `sch_audit` | `out/gui/audit/<run-id>/` |

## 新增页签

1. `tabs/<id>/tab.json`（id/title/module/workflow）＋ `page.py`（暴露 `create(parent, ctx)`）；
2. 页面只调用工作流 `api.py` 或已登记工具，不复制流程；
3. 跑 `python tools/gates/run_all.py`。

## 自检（含截图验证流程）

```powershell
# 轻量：只验页签顺序/按钮（run_all 已内置，0.3–0.5 s）
python tools/gui/app.py --self-check --light

# 全量：真实点击三页签，跑通三条工作流
$env:AW_DSN="...\TDR_8TR_PROBE_UNIT.DSN"
$env:AW_NETLIST="...\pstxnet.dat"
$env:AW_BRD="...\tdr_8tr_probe_unit.brd"
python tools/gui/app.py --self-check
```

结果写入 `out/gui_verify/selfcheck.json`（每页签 state/verdict/run_dir/timeout）。

**截图验证**：本环境无交互桌面时只能做结构+API 级验证；有人工桌面时按
“启动 → 依次点三个页签 → 各点一次运行 → 观察日志逐行、进度 0→100、耗时更新”核对，
并把截图存 `out/gui_verify/`。

## 状态与持久化

- `out/gui/settings.json` 保存上次的 DSN/NETLIST/BRD 路径；
- 环境变量 `AW_DSN/AW_NETLIST/AW_BRD` 优先（用于自检）；
- “最近运行”面板列出 `out/gui/*` 下最近 8 次，可打开目录或复跑。

## 页签

| 页签 | 工作流 |
|---|---|
| 网表导出 | `wf.sch.netlist` |
| 差分极性检查 | `wf.sch.diffpair-polarity` |
| 图↔板审计 | `wf.sch.board-audit` |
| 版本审图 | `wf.sch.review-diff` |
