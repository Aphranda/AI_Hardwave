# AI_Hardwave

Status: Active
Domain: gov
Canonical: `README.md`
Related: [项目规则](AGENTS.md)、[文档索引](docs/README.md)、[图示评审工作流](tools/workflows/sch_illustrated/WORKFLOWSPEC.md)
Last updated: 2026-12-21

## 原理图图示评审 · 快速入口

**第一次拿到 DSN，先做预检。已有复核清单，直接生成报告。** 工作流 `wf.sch.illustrated` 把复核证据、原图框选、修改建议和验证方法放在同一张 A4 横向页面，适合打印审阅。

| 目标 | 图形界面 | 命令行 |
| --- | --- | --- |
| 预检一块或多块板 | 图示评审 → 选择 DSN 预检 | `--design` |
| 生成 PDF、HTML 和证据包 | 图示评审 → 选择清单 → 生成图示报告 | `--event` |
| 持续处理新提交的复核清单 | 在终端运行，按 Ctrl+C 停止 | `--watch` |

### 启动与依赖

在 Windows 的仓库根目录打开 PowerShell。需 Python 3.10 以上、微软雅黑和 Poppler 的 `pdftoppm`。DSN 模式还需有许可的 Cadence SPB 24.1，环境变量 `CDSROOT` 指向其安装根目录。仅使用 PDF 时无需 Cadence。

```powershell
python -m pip install Pillow reportlab pypdf
Get-Command pdftoppm
python tools/gui/app.py
```

### 预检 DSN

将示例路径替换为实际设计文件路径。单板可只传一个文件。

```powershell
python tools/workflows/sch_illustrated/run.py --design .\main.DSN .\child.DSN
```

工作流在副本上导出网表和 XML，并检查拓扑、单端网与电源。打开本次运行目录中的 `all_pins.csv` 查询端点，到 `capture/<序号>/` 查看 `schematic.pdf`、`pages.json` 和分项检查结果。DSN 定位图只渲染部分图层，重复单元须核对实际位号。

### 从复核清单出图

按 [事件示例](tools/workflows/sch_illustrated/WORKFLOWSPEC.md#事件格式) 建立 `*.review.json`。把 Logo、图纸和附件放到清单同目录或子目录。每条保留项需填写结论、优先级、依据、建议、验证方法和 1～2 幅原图的截取及标注坐标。需要每次从 DSN 重新导出时，按 [DSN 联动说明](tools/workflows/sch_illustrated/WORKFLOWSPEC.md#dsn-预检与事件联动) 配置 `designs`。

下例为本机 RD2640 工程。项目输入未随仓库发布，新工程请替换目录和文件名。

```powershell
$ReviewDir = 'out/sch/illustrated-input/RD2640'
python tools/workflows/sch_illustrated/run.py --event "$ReviewDir/RD2640-DSN.review.json"
```

需要持续监听时，另行运行以下命令。每个可信目录只启动一个监听器。先放齐资源，再将清单改名为 `*.review.json`。修改图纸后请重新核对标注和结论，更新 `event_id`。

```powershell
python tools/workflows/sch_illustrated/run.py --watch "$ReviewDir"
```

### 查阅结果

每次运行写入 `out/sch/illustrated/<run-id>/`。打开 `report.pdf` 打印，或在 `report.html` 离线查图和查询随附网表。`locations.csv` 记录每幅图的位置，`evidence.zip` 汇总证据。

新增发现排在前面，各组按 P1 到 P4 排序。仅略去清单中同时标为 `origin=excel` 和 `status=确认` 的条目。工作流不直接判读 Excel，也不自动替代工程师复核。

**放行前请查看 `receipt.json` 中的分项结果。** 出图成功只代表流程执行和格式核验完成。详见 [工作流说明](tools/workflows/sch_illustrated/WORKFLOWSPEC.md) 和 [命令行入口](tools/workflows/sch_illustrated/run.py)。
