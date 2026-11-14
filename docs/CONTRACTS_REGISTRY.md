# 契约登记表

Status: Active
Domain: gov
Canonical: `docs/CONTRACTS_REGISTRY.md`
Related: `docs/gov/GOV_ARCHITECTURE.md`, `docs/sch/SCH_ARCHITECTURE.md`, `docs/gov/GOV_TODO.md`
Last updated: 2026-11-14

唯一事实源：跨边界、稳定、可验证的承诺。只增不删；失效改 `superseded`，违反改 `VIOLATED`。
`pending` 表示“已登记、证据待闭合/待独立复核”，**不得**写成 `active`。

## 1. 登记表

| contract_id | domain | contract | ver | clause_loc | code_anchor | check | registered | status |
|---|---|---|---|---|---|---|---|---|
| GOV-DOC-01 | gov | 受治文档必须含 5 字段元数据、出现在总索引，且 `Canonical` 等于自身仓库相对路径 | 1 | `docs/gov/GOV_ARCHITECTURE.md` §验证映射 | `tools/gates/doc_gate/check_docs.py` | `python tools/gates/doc_gate/check_docs.py` 退出码 0 | 2026-11-13 | pending |
| GOV-GATE-01 | gov | 文档门禁只读、零第三方依赖、全量 ≤5 s，且自身有正反用例 | 1 | `docs/gov/GOV_ARCHITECTURE.md` §失败与恢复 | `tools/tests/test_doc_gate.py` | `python -m unittest discover -s tools/tests -v` 全绿 | 2026-11-13 | pending |
| GOV-EVID-01 | gov | 关键改动必须留下 `out/<task>/<run-id>/` 证据，其中 receipt 绑定输入指纹与产物哈希 | 1 | `docs/gov/GOV_ARCHITECTURE.md` §数据/状态模型 | `tools/workflows/sch_netlist/run.py` | 检查 `receipt.json` 的 `inputs`/`artifacts`/`input_fingerprint` 均非空 | 2026-11-13 | pending |
| SCH-NET-01 | sch | 同一 `.DSN` 重复导出，网络数/节点数/元件数必须一致；每次导出记录 `.DSN` 的 sha256 | 1 | `docs/sch/SCH_ARCHITECTURE.md` §不变量 I-4 | `tools/workflows/sch_netlist/run.py` | 两次 run 的 `summary.md` 计数比对 | 2026-11-13 | pending |
| SCH-NET-02 | sch | 网表读取输出 schema `sch.netlist.v1`：`sources`/`nets`/`parts`/`summary`，字段名与语义稳定 | 1 | `docs/sch/SCH_ARCHITECTURE.md` §数据/状态模型 | `tools/common/pst_netlist.py` | `python tools/domains/sch/netlist_read/run.py --netlist <dir>` 退出码 0/4 且 JSON 含四键 | 2026-11-13 | pending |
| SCH-NET-03 | sch | 一个 `tclsh` 进程只允许调用一次 `orExecutePst`；不得复用进程做第二次导出 | 1 | `docs/sch/SCH_ARCHITECTURE.md` §失败与恢复 FR-2 | `tools/domains/sch/dsn_export/export_netlist.tcl` | 代码评审 + 崩溃复现记录（0xC0000409） | 2026-11-13 | pending |
| SCH-NET-04 | sch | 导出必须固定 `partTypeLength=255`，且与参考网表在网络名与连接上逐项一致 | 1 | `docs/sch/SCH_ARCHITECTURE.md` §不变量 I-5 | `tools/domains/sch/dsn_export/export_netlist.tcl` | `python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand <新导出>` 退出码 0 且 `equal=True` | 2026-11-13 | pending |
| SCH-DIFF-01 | sch | 差分极性 verdict 语义：仅当存在未豁免的 datasheet 级引脚冲突或端到端路径反相时 FAIL；端口交叉/三方核对不一致/改名对桥接/落单/基线漂移为 WARN；`unmodeled` 不计入 PASS | 1 | `docs/review/REVIEW_ARCHITECTURE.md` §5 | `tools/workflows/sch_diffpair/run.py` | `python tools/workflows/sch_diffpair/run.py --netlist <pstxnet.dat> --dsn <DSN>` + `run_all.py` | 2026-11-14 | pending |
| INPUT-READ-01 | input | `input/libs/HardwareLibs/`、`input/projects/TDR8TR/Schematic/` 为只读输入：工具不得写入/改名/删除，输入指纹变化必须解释（锁文件 `*.lck`/`*.DSNlck` 除外）；重组只能整棵项目子树移动并留指纹证据 | 1 | `docs/input/INPUT_ASSETS_ARCHITECTURE.md` §不变量 | `tools/domains/input/inventory/run.py` | 盘点前后 `metadata_fingerprint` 一致 + 代码评审无写操作 | 2026-11-13 | pending |

## 2. 条款落点规则

- 每条契约必须有唯一 `clause_loc`（文档+锚点）与真实存在的 `code_anchor`。
- 不允许孤儿条款：顶层承诺必须在上述两处找得到。
- 新增契约前回答 §3 的六个影响问题；答案写提交信息或评审单，不写进本表。
- 契约正文只写“必须成立的性质”，不复制实现细节。

## 3. 变更影响分析（登记前必答）

1. 谁消费这条契约（工具/域/下游交付物）？
2. 哪些测试、文档、配置、证据会失效？
3. 是否需要迁移或兼容层？旧版本还能不能用？
4. 顶层文档是否需要在 7 天窗口内刷新？
5. 回滚方式是什么？回滚后旧证据是否仍有效？
6. 谁复核、用什么证据复核？

## 4. 独立复核单模板

```text
## 审核对象
- contract_id：
- 文档/提交：
- 作者：
- 审核方：
- 方式：只读代码审查 / 证据复算 / 独立用例

## 证据
- 文件:行：
- 命令与输出：
- 凭证/日志：

## 结论
- 结论：APPROVE / APPROVE_WITH_NOTES / PASS_WITH_CHANGES / REJECT
- 必改项：
- 复审状态：
```

## 5. 当前状态说明

9 条契约全部为 `pending`。证据已存在（见 `docs/gov/GOV_TASK_PROGRESS.md` 与 `docs/sch/SCH_TASK_PROGRESS.md`），
但**尚无独立复核记录**，按规范 §3.2 不得升 `active`。这是当前最主要的治理阻塞项（`GOV-M1-05`）。

