# WorkflowSpec：wf.sch.netlist-export

> 使用说明（快速开始/参数/退出码/排障）见同级 `README.md`。

## id / version

`wf.sch.netlist-export` / v1

## inputs

| 输入 | 类型 | 说明 |
|---|---|---|
| design | path | `.DSN` 绝对路径 |
| cdsroot | path | Cadence 安装根，默认 `D:\Hardware\Cadence\SPB_24.1` |
| run_root | path | 证据根，默认 `out/sch/netlist-wf/` |

## preconditions

- `design` 存在且可读；
- `cdsroot\tools\bin\tclsh.exe` 存在；
- `tools/domains/sch/dsn_export/run.py` 与 `tools/domains/sch/netlist_read/run.py` 存在；
- 运行目录可写。

任一不满足 → `s1_precheck` FAIL，流程终止（fail-closed）。

## steps

| id | type | action | expect | evidence | on_failure |
|---|---|---|---|---|---|
| s1_precheck | query | 检查设计/环境/工具 | 全部存在 | 无（写 state） | abort |
| s2_export | command | `dsn_export/run.py` 写三份网表 | rc=0 且 3 个产物存在 | `netlist/`、`s2_export.log` | abort |
| s3_read | command | `netlist_read/run.py` 解析 | rc∈{0,4} | `read/netlist.json`、`read/summary.md` | abort |

超时由 `dsn_export --timeout`（默认 1800 s）控制；重试为 0（导出非幂等，失败后人工判断）。

## transport

`offline`（本机 CLI，无网络；打开本地 `.DSN`，不保存设计）。

## receipt_schema

`wf.sch.netlist-export.receipt.v1`，字段：`workflow{id,version}`、`run`、`inputs`、`input_fingerprint`、
`steps[]`、`artifacts{}`、`verdict`、`unverified_scope[]`、`generated`。

## 状态机与恢复

```
CREATED → RUNNING → SUCCEEDED / FAILED
```

- 唯一状态源：`<run>/state.json`（`cursor` + 每步 `status`）。
- 续跑：`python run.py --run <run>`；恢复前校验 workflow version 与 `input_fingerprint`，不匹配则 fail-closed。
- 不从第 0 步静默重跑；`s2_export` 失败后重跑会新建 run。

## 已知债务

- `netlist.cfg` 为空导致长网络名截断（见 `docs/sch/SCH_ARCHITECTURE.md` FR-3）。
- `s3_read` 的 verdict 解析依赖摘要文本标记，属实现细节，v2 改为直接读 JSON。
