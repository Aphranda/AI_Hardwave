# 工具导航

本目录存放可执行资产。导航以 `tool_registry.json` 为准，本文件只解释怎么用。

## 布局

```
tools/
  common/                     跨域公共能力（LIBRARY）
    pst_netlist.py            PST 网表解析库
  domains/<domain>/<tool>/    单域工具
    sch/dsn_export/           .DSN → Allegro 网表（STEP）
    sch/netlist_read/         网表 → JSON + 摘要（STANDALONE）
    sch/netlist_compare/      两份网表比对（STANDALONE）
  workflows/<workflow>/       跨工具编排
    sch_netlist/              wf.sch.netlist-export（WORKFLOW）
  gates/                      只读门禁
    doc_gate/                 文档门禁（STANDALONE）
    tool_gate/                工具登记/判型门禁（STANDALONE）
    run_all.py                汇总门禁：doc-gate + tool-gate + 用例
  tests/                      门禁与工具的正反用例
  tool_registry.json          工具身份登记（schema: tool_registry.schema.json）
  tool_workflow_triage.json   四型判型
```

## 四型判型（详见 `tool_workflow_triage.json`）

| 形态 | 含义 | 本仓库示例 |
|---|---|---|
| WORKFLOW | 分阶段、可恢复、有 receipt | `tools/workflows/sch_netlist/run.py` |
| STEP | 被某个 workflow 调用 | `tools/domains/sch/dsn_export/run.py` |
| STANDALONE | 单次命令、单一目的 | `tools/domains/sch/netlist_read/run.py`、`tools/domains/sch/netlist_compare/run.py`、`tools/gates/run_all.py`、`tools/gates/doc_gate/check_docs.py` |
| LIBRARY | 被 import，不声明入口 | `tools/common/pst_netlist.py` |

## 常用命令

```bash
# 网表工作流（新运行）
python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN

# 续跑（中断后）
python tools/workflows/sch_netlist/run.py --run out/sch/netlist-wf/<run-id>

# 只导出
python tools/domains/sch/dsn_export/run.py --design <DSN> --out <dir>

# 只读取
python tools/domains/sch/netlist_read/run.py --netlist <dir> --out <json> --summary <md>

# 网表比对（导出 vs 参考）
python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand <dir>

# 门禁（汇总）/ 单项 / 用例
python tools/gates/run_all.py
python tools/gates/doc_gate/check_docs.py
python tools/gates/tool_gate/check_tools.py
python -m unittest discover -s tools/tests -v

# 提交钩子（模板，git init 后启用）
#   git init && git config core.hooksPath .githooks
#   sh .githooks/pre-commit
```

## 约定

- 依赖方向：workflow → domain tool → common；common 不反向依赖业务。
- `import` 不启动设备、不调用 Cadence；设备/工具访问只放在显式入口。
- 正式工具不得依赖 `out/` 里的代码或数据。
- 新增工具先判型、再登记，最后才允许被其他工具依赖。
- 不用个人绝对路径传参；Cadence 路径由 `--cdsroot` 显式给出并记录在 receipt。
