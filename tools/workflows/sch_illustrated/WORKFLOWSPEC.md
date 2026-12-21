# 原理图图示评审工作流 wf.sch.illustrated

收到 schematic.review.completed/v1 事件后，从已复核记录生成 OVLINK A4 横向图示报告。技术复核与图纸定位由上游提供。PDF 模式无需 Cadence。DSN 模式通过 Capture 数据库工具读取独立副本，不修改原 DSN 或 Excel。

## DSN 预检与事件联动

Windows 下需配置 CDSROOT 指向有可用许可的 Cadence SPB 24.1。选择“图示评审 → 选择 DSN 预检”可一次检查多板，也可直接运行下例。

```powershell
python tools/workflows/sch_illustrated/run.py --design main.DSN child.DSN
```

每板在 capture/序号/work 中创建副本，分别由独立的 Tcl 进程导出含 VALUE 的 PST 和 XML。工作流调用拓扑、单端网和电源检查，保留各自的原始回执。design.json 记录板级输入指纹、网络数和检查状态。all_pins.csv 汇总端点。检查告警不自动判为图纸错误，工作流的 PASS 仅代表产物生成成功。

要在复核完成时自动重做上述步骤，将下列顶层字段加入事件，删除 pins 字段。用各设计对应的 64 位 SHA-256 十六进制摘要替换占位文本，或省略 sha256 只记录本次指纹。figures 中的 file 可以指向已启用 render 的 DSN，也可以使用原始 PDF。

```json
{
  "designs": [
    {"file":"main.DSN","board":"主","render":false,"sha256":"替换为主板摘要"},
    {"file":"child.DSN","board":"子","render":true,"sha256":"替换为子板摘要"}
  ]
}
```

DSN 定位图按 capture.xml 中 Page 顺序从 1 编号，原始坐标可直接用作 crop、mark，省略 width。用 pages.json 核对图页与未匹配引脚。schematic.pdf 仅投影标量连线、常用符号和文字，不完整还原标题栏、层次块、总线及特殊符号。重复单元默认取首个实例，须对照网表确认。源 PDF 和 DSN 的页码不可互换。出图前应核实框内器件与实际实例一致。

## 运行

在仓库根目录使用 Windows、Python 3.10 以上、微软雅黑、Pillow、reportlab、pypdf，PATH 需有 Poppler 的 pdftoppm。平台入口为“图示评审”页签。若启动平台的 Python 缺少依赖，可用 AW_PYTHON 指向已安装这些依赖的解释器。

```powershell
python tools/workflows/sch_illustrated/run.py --event out/sch/illustrated-input/RD2640/RD2640.review.json
python tools/workflows/sch_illustrated/run.py --watch out/sch/illustrated-input/RD2640
```

第一行显式复跑，每次产生新目录。第二行按需前台监听一个本地可信目录，每 3 秒轮询顶层 *.review.json，Ctrl+C 退出。一个目录仅启动一个监听进程。先写完所有资源，最后将临时事件文件改名为 *.review.json。按事件路径和内容摘要跳过已有成功记录。修订图纸须同步更新 event_id 和图框。失败保留回执，本次监听期间不重复消费同一失败文件，可显式复跑。RD2640 实例在本机 out 目录，其他项目可按下例建立独立输入目录。

### 如何判断结果

- 在 `receipt.json → designs → checks` 查看各板分项结果。拓扑失败、回执缺失或回执与退出码不一致会中止流程。单端网与电源检查的 WARN 保留在回执中，可继续出图。设计是否放行仍需工程师判定。
- 监听时会比对上次成功运行的输入和产物摘要。清单未变而图纸或其他输入变化时，监听器提示复核并暂停该事件。请校核证据、图框和 DSN 摘要，再更新 event_id。输入一致但报告损坏时会重新生成。显式 --event 会直接发起新运行。
- 复核清单必须由上游提供。当前版本不会自动从 Excel 读取复核结论，不会根据网表告警自动生成改图建议或定位框。未经复核的新设计，先用 --design 导出定位材料。

## 事件格式

```json
{
  "event": "schematic.review.completed/v1",
  "event_id": "example-r1",
  "project": "示例板",
  "logo": "logo.png",
  "notice": "先核对配合图与针脚映射。",
  "scope": "图纸为首版导出，尚未实测。",
  "findings": [
    {
      "id": "A01",
      "origin": "new",
      "severity": 1,
      "status": "条件",
      "title": "连接器电源极性待核",
      "evidence": "两板同号脚标注不同，见图框。",
      "action": "核对配合面后调整电源脚映射。",
      "verify": "断电测量电源与地的通断。",
      "figures": [
        {"file": "board.pdf", "page": 1, "source": "主板 P1",
         "caption": "连接器 J1", "width": 800,
         "crop": [100, 100, 400, 300], "mark": [155, 160, 210, 196]}
      ]
    }
  ]
}
```

- 每条保留项配 1 至 2 张图。PDF 页码从 1 起。坐标以显示页左上角为原点，按左、上、右、下给出。width 为测量用整页宽度，省略时使用 PDF 点。mark 与 crop 同坐标系。子板可用从 DSN 原坐标预渲染的 PDF，需在 scope 标明来源。
- origin 为 new、excel 或 project。仅 excel 且 status 为“确认”的条目自动略去。重复明细应在上游合并。new 组在前，其余合为第二组。每组按 severity 数字升序，同级保持清单顺序。P1 损伤或功能阻断，P2 功能精度，P3 资料配置，P4 反证保留。每 20 条增加一页目录。
- 可选 links 是每条记录的器件名到 HTTPS 手册地址映射。顶层可选 pins 是带表头的 UTF-8 CSV，依次为板、位号、脚号、脚名、网络、器件、行号、物料属性。attachments 是补充证据相对文件名列表。所有资源位于事件文件所在目录或子目录。
- 每次写入 out/sch/illustrated/ 下独立 run-id。report.pdf 用于打印，report.html 用于离线查阅，locations.csv 用于追溯，evidence.zip 包含事件、截图、输入摘要和可选证据。完整重跑仍需保留输入资源。receipt.json 中 PASS 仅表示出图与结构校验通过。缺图、框选越界或文字超长应修订事件再运行。
