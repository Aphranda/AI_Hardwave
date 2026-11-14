# SCH 任务进度

Status: Active
Domain: sch
Canonical: `docs/sch/SCH_TASK_PROGRESS.md`
Related: `docs/sch/SCH_TODO.md`, `docs/sch/SCH_ARCHITECTURE.md`, `out/sch/`
Last updated: 2026-11-13

## 文档接口

只追加的执行证据日志；不冻结契约、不替代 TODO 状态、不改写旧失败。
最新条目在上；失败必须保留原始错误与回退结果。

### S-20261114-001：DSNlck 副产物自动归档

- **任务**：输入边界（AGENTS 约束 1 / 14）
- **变更**：`wf.sch.netlist-export` 收尾调用 `archive_dsn_locks`，把 `.DSNlck` 移入
  `out/archive/dsnlck/<run-id>/`，写入 `receipt.byproducts`；archive-gate 对锁文件按“副产物已归档”放行
- **验证**：run `20261114-171150` → `input/` 无 `.DSNlck`；归档 1 个文件；`archive_gate=824 fail=0`
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261114-171150/receipt.json`

## 当前 checkpoint

`wf.sch.netlist-export` v1 打通：`.DSN` → 三份网表 → JSON/摘要 → receipt。
导出参数已对齐，与 2026-03 GUI 参考网表在网络名与连接上**逐项一致**（`equal=True`）。
未闭合：`pstchip.dat` 缺 `VALUE`（BOM/元件值不可用）、PCB 侧比对。

## 记录

### SCH-20261113-022：s6_path 接入工作流（目标第 9 轮）

- **任务**：SCH-M2-19
- **变更/提交**：`run.py` 新增 s6_path（调用 pathcheck），工作流 6 步；counts 增 path_pairs/path_inverted/path_unmodeled；报告增“端到端路径检查”段；baseline 同步；新增建边规则用例
- **构建/验证**：6 步全 DONE，`path_pairs=0 path_inverted=0 path_unmodeled=36`，drift=0；27 tests OK
- **结果**：PASS
- **证据**：`out/sch/diffpair/20261113-225049-574/`
- **失败/回退**：无
- **下一步**：passthrough（U70）与端点补齐；A1（command.txt/logs）

### SCH-20261113-021：路径检查补端点与终止器件（目标第 8 轮）

- **任务**：SCH-M2-19
- **变更/提交**：pinmap 增 J57（Type-C 标准引脚语义）；pathcheck 输出 `terminals`（走到的未建模多脚器件）
- **构建/验证**：`pathcheck.py` → `paths=0 unmodeled=36`；每个带极性起点都停在未建模器件（如 U12.A4→IC1）
- **结果**：PASS（基础设施推进；端到端仍需 U70 通道模型）
- **证据**：`out/sch/diffpair/20261113-224920/paths.json`
- **失败/回退**：HD3SS3212/U70 的 datasheet PDF 在本环境 `web_fetch` 不支持 application/pdf，通道对未能录入；未凭符号猜模型
- **下一步**：本地提供 HD3SS3212 PDF 或人工给通道对，再补 passthrough

### SCH-20261113-020：独立交叉审查结论 + 必改项修复（目标第 7 轮）

- **任务**：SCH-M2-13/14/15/19
- **变更/提交**：审查方（只读子代理）结论 **PASS_WITH_CHANGES**；按必改项修：`_IN/_EN` 极性误判（unpaired 3→0）、verdict 纳入 crossed_pair_bridges/three_way、receipt 记 5 步、新增 summary.json/environment.json、run-id 加毫秒、s4 捕获 FileNotFoundError/Timeout→WARN、baseline 绑定网表指纹 `115838ce`
- **构建/验证**：复跑 `20261113-224843-660`：pairs=101 unpaired=0 crossings=27 crossed=10 pinmap=2 port=6 three_way=6，drift=0；`run_all` → 26 tests OK、docs=16、tools=11
- **结果**：PASS（必改 5 条已修 4 条；R5 块匹配与测试覆盖待办）
- **证据**：`out/sch/diffpair/review/20261113-03/review.md`、`out/sch/diffpair/20261113-224843-660/`
- **失败/回退**：修复 `SUF` 时先只认 `_P/_N`，导致 `LMKS_CLK4P` 这类无下划线命名漏检（pairs 101→93）；补“极性字母前为数字”的兼容规则后恢复
- **下一步**：R5 块↔子页精确匹配、集成用例；A1 补 command.txt/logs；A2/A3 按标准 docx §6.3/§6.4 修正出处

### SCH-20261113-019：路径检查基线（目标第 6 轮）

- **任务**：SCH-M2-19
- **变更/提交**：新增 `tools/domains/sch/diffpair/pathcheck.py`、`passthrough.json`；修正建边规则（两端都必须带极性，同基名视为端接）
- **构建/验证**：`pathcheck.py --netlist <pstxnet.dat> --out …` → `paths=0 inverted=0`（诚实基线：现有 pinmap 端点之间没有可连通的串联路径）
- **结果**：PASS（基础设施可用；结论受限于直通模型缺失）
- **证据**：`out/sch/diffpair/20261113-230100/paths.json`
- **失败/回退**：首版把单端 ESD（信号↔GND）当串联边，产生 8 条从 GND 绕行的假 INVERTED；修正后归零
- **下一步**：补 U70/J57/J2/J51 的 passthrough 与端点语义，再接入 s6

### SCH-20261113-018：架构符合性审查（有条件通过）

- **任务**：SCH-M2-16…M2-18（待修）
- **变更/提交**：仅审查报告
- **构建/验证**：对照 AGENTS/GOV/SCH 架构与索引逐条核对；执行链与治理主干符合，证据结构与文档覆盖有 4 项缺口
- **结果**：PASS（审查完成）
- **证据**：`out/sch/diffpair/review/20261113-02/architecture-conformance.md`
- **失败/回退**：A1 证据缺 `command.txt/environment.json/summary.json`；A2 步骤字段不全；A3 无顶层 state；A4 契约/架构/索引未覆盖
- **下一步**：按报告 §3 修 A1→A4

### SCH-20261113-017：差分工作流独立审查（发现 2 高危 / 3 中危）

- **任务**：SCH-M2-13…M2-15（待修）
- **变更/提交**：仅新增审查报告，未改实现
- **构建/验证**：代码走读 + 3 个探针：无 dsn → s4 SKIP 正常；`CDSROOT` 无效 → **FileNotFoundError 崩溃（退出码 1，无 receipt）**；常规运行 → 基线漂移 0
- **结果**：PASS（审查完成；缺陷登记待修）
- **证据**：`out/sch/diffpair/review/20261113-01/review.md`
- **失败/回退**：审查本身暴露 R1 崩溃、R2 基线未绑指纹、R3 豁免后计数不自洽、R4 validation 指向单次证据、R5 子页匹配启发式
- **下一步**：按报告 §5 顺序修 R1→R2→R4→R3→R5

### SCH-20261113-016：豁免机制（目标收口）

- **任务**：SCH-M2-12
- **变更/提交**：新增 `waivers.json`（id/reason/owner/expires，过期自动失效）；`run.py` s5 按 id 分离“有效发现 / 已豁免”，verdict 只看有效发现；报告新增“已豁免”段
- **构建/验证**：工作流 5 步完成，`waived=0`，计数与基线一致（漂移 0）；`27 tests OK`（新增 waiver_id 用例）
- **结果**：PASS
- **证据**：`out/sch/diffpair/20261113-223356/{findings.json,report.md,receipt.json}`
- **失败/回退**：无
- **下一步**：J2/J51 引脚表、本地网名坐标映射（不阻塞收口）

### SCH-20261113-015：引入 AD4080 datasheet 结论 + 生成改图清单（目标第 5 轮）

- **任务**：SCH-M2-06（部分）/ SCH-M2-11
- **变更/提交**：`pinmap.json` 增 AD4080 条目（来源 AD4080 datasheet Rev.A p.9 Table 6：A4/A5=CNV+/CNV−、A7=CLK−/DCS、B7=CLK+）；`run.py` 生成 `fixlist.md`（含父网引脚与 SCH_LOC 坐标，本地网名做层级前缀回退）
- **构建/验证**：工作流 5 步完成，`pinmap_mismatch=2`（仍为 FT2232 DPDM）、`three_way_mismatch=6`、基线漂移 0；`25 tests OK`
- **结果**：PASS
- **证据**：`out/sch/diffpair/20261113-223310/{findings.json,report.md,fixlist.md,receipt.json}`
- **失败/回退**：① AD4080 引脚表录入后**没有新增冲突**，说明原理图 A7=N/B7=P 与 datasheet 一致——此前“图 vs 板”的 8 处 DCK 交叉应归因于**板侧**而非原理图；② fixlist 对 `SATA1_RX_*` 等本地网名取不到坐标（扁平化后名字不保留），已加前缀回退但仍有个别未命中，报告如实写“无坐标”
- **下一步**：J2/J51 引脚表、未命中坐标的网名映射

### SCH-20261113-014：三方核对钉死“哪一侧接反”（目标第 4 轮）

- **任务**：SCH-M2-10
- **变更/提交**：`dump_ports.tcl` 增 `sheet` 列；`run.py` s4 增块↔子页匹配（端口名集合包含关系）与三方核对；s5 增“块↔子页三方核对”段
- **构建/验证**：工作流 5 步完成，`port_rows=2083`、`port_crossings=6`、`three_way_mismatch=6`（全部 issue=parent）、`unmatched_blocks=1`、基线漂移 0
- **结果**：PASS
- **证据**：`out/sch/diffpair/20261113-223107/{ports.tsv,findings.json,report.md,receipt.json}`
- **失败/回退**：子页匹配用“块端口名集合 ⊆ 子页端口名集合”的启发式，1 个块（端口名不全等）未匹配；已记入报告 `unmatched_blocks`
- **下一步**：未匹配块改为按实现名匹配；引脚表扩充

### SCH-20261113-013：穿越分类 + 回归基线 + 用例（目标第 3 轮）

- **任务**：SCH-M2-07 / M2-08 / M2-09
- **变更/提交**：`run.py` 增 `classify_bridge`、跨改名对检测、`baseline_drift`；新增 `baseline.json`、`tools/tests/test_diffpair.py`；`dump_ports.tcl` 增网络别名列
- **构建/验证**：工作流 5 步完成，计数 `pairs=101 unpaired=3 terminations=17 crossed_pair_bridges=10 same_pair_bridges=0 port_crossings=6 pinmap=2`，基线漂移 0；`25 tests OK`
- **结果**：PASS
- **证据**：`out/sch/diffpair/20261113-223003/{findings.json,report.md,receipt.json}`
- **失败/回退**：① 基线比较把 `port_rows` 漏出 counts，首次出现假漂移；补键后归零。② 首版把“不同基名的耦合电容”都算穿越（27 条），语义错误；改为分类 + 成对检测后，只剩 10 条真正的改名对交叉
- **下一步**：引脚表扩充（AD4080/连接器）、块↔子页三方核对

### SCH-20261113-012：层次端口表打通，查出 6 处跨层 P/N 交叉

- **任务**：SCH-M2-05
- **变更/提交**：`tools/domains/sch/diffpair/dump_ports.tcl`（端口→网络表，含网络别名）、`run.py` s4 改为真实抽取、s5 增“跨层端口交叉”段
- **构建/验证**：`python tools/workflows/sch_diffpair/run.py --netlist <pstxnet.dat> --dsn <DSN>` → 5 步完成，端口表 2083 行，`port_crossings=6`，`verdict=FAIL`
- **结果**：PASS（新增能力）
- **证据**：`out/sch/diffpair/20261113-222813/{ports.tsv,findings.json,report.md,receipt.json}`
- **失败/回退**：① `DboPortInst_GetNet` 返回空名 → 需 `DboNet_ComputeNetName($cstr)` 才拿到网名；② `NextAlias` 的参数是 CString 出参而不是 status，首版抛 TypeError；③ 别名会造成假交叉（端口名只是网络别名）→ 交叉判定加“端口名 ∈ 网络别名”过滤，6 条仍成立
- **下一步**：AD4080/连接器引脚表、端接电阻白名单、用例

### SCH-20261113-011：差分极性检查工作流 v1（目标首轮）

- **任务**：SCH-M2-05
- **变更/提交**：`tools/workflows/sch_diffpair/run.py`、`WORKFLOWSPEC.md`、`tools/domains/sch/diffpair/pinmap.json`；登记 `TOOL-WF-SCH-DIFFPAIR`
- **构建/验证**：`python tools/workflows/sch_diffpair/run.py --netlist <pstxnet.dat>` → 5 步完成，`verdict=FAIL`，输出：差分对 101、落单 3、串联穿越 27、引脚映射冲突 2
- **结果**：PASS（工作流可用；FAIL 是预期结论）
- **证据**：`out/sch/diffpair/20261113-222514/{findings.json,report.md,receipt.json}`
- **失败/回退**：首版网名后缀只认结尾的 `_P/_N`，层级名 `USB2_D_P_2_MODULE_...` 取不到极性 → pinmap 检查空跑；改为按 token 找极性后命中 2 条（`U59.7 DM↔D_P`、`U59.8 DP↔D_N`）
- **下一步**：① 层次端口→扁平网映射（阻塞在 `GetPartInst` 返回 NULL）② 补 AD4080/连接器引脚表 ③ 串联穿越白名单（排除端接电阻）④ 补自动化用例

### SCH-20261113-010：8TR 原理图问题审计（对照板级 IPC）

- **任务**：SCH-M3-03
- **变更/提交**：新增 `tools/domains/sch/sch_audit/run.py`（P1–P7 分类）、登记 `TOOL-SCH-AUDIT`；产出分析报告
- **构建/验证**：`python tools/domains/sch/sch_audit/run.py --netlist <pstxnet.dat> --ipc <ipc> --drc <drc> --out out/sch/analysis/20261113-01` →
  `sch_pins=7142 brd_pins=7168 swap=32 sch_split=32 brd_split=32 nc=0 only_sch=16 only_brd=42`
- **结果**：PASS（产出 9 类可复核发现）
- **证据**：`out/sch/analysis/20261113-01/{report.md,findings.json}`
- **失败/回退**：① IPC 固定列宽在 2/3 位引脚号上不一致，首版按列解析把 J1 的 100–120 脚全判成“板上缺失”；改为 token 解析后归零（16 条剩 J11–J18 的 GND1/GND2 命名差异）；② 首版把 `.DSNlck` 计入输入指纹，导致盘点漂移，已排除（见 INPUT-20261113-005）
- **下一步**：按报告 §10 顺序修图；补本工具的正反用例（当前只有证据、无用例，已记债）

### SCH-20261113-009：输入迁移后回归（`input/projects/TDR8TR/Schematic`）

- **任务**：迁移回归
- **变更/提交**：无代码变更；用新路径 `input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN` 重跑工作流
- **构建/验证**：三步 DONE，`verdict=WARN`，`run=out/sch/netlist-wf/20261113-214028`
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261113-214028/receipt.json`（`inputs.design` 已是新路径）
- **失败/回退**：无
- **下一步**：若按项目拆目录，需再跑一次回归

### SCH-20261113-008：导出参数对齐（partTypeLength=255）→ 与参考网表逐项一致

- **任务**：SCH-M2-01
- **变更/提交**：`export_netlist.tcl` 改为 14 参数（`backup=1, partTypeLength=255`）；新增 `tools/domains/sch/netlist_compare/run.py` + `tools/tests/test_netlist_compare.py`
- **构建/验证**：`python .../netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand out/sch/netlist-wf/20261113-180704/netlist` → `ref_nets=1343 cand_nets=1343 only_ref=0 only_cand=0 connection_diffs=0 equal=True`
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261113-180704/diff-vs-reference.json`、`compare.log`
- **失败/回退**：① 15 参数变体（加 lite）报 `No matching function`，说明只接受 12/14；② `combineStr="Value"` 未改变 `pstchip` 结构，`VALUE` 仍缺失 → 另立 SCH-M2-04
- **下一步**：BOM/元件值入口（SCH-M2-04）；PCB 侧提取（SCH-M2-03）

### SCH-20261113-007：中断演练（s2 后暂停 → 续跑）

- **任务**：SCH-M1-07 / GOV-M2-03
- **变更/提交**：`run.py` 增加演练用 `--stop-after <step>`（不写 receipt、保留 state）
- **构建/验证**：`--stop-after s2_export` 后 `cursor=2`；`--run <同目录>` → `[3/3] s3_read`，`cursor=3`，receipt `verdict=WARN`
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261113-180541-drill/state.json`、`resume.log`
- **失败/回退**：首次演练误用了默认 `run-root`（导出区），目录已改名移到 `netlist-wf`；`run.py` 默认值已修正
- **下一步**：无

### SCH-20261113-006：24.1 固定版本的端到端运行 + 配置语义发现

- **任务**：SCH-M1-04 / SCH-M2-01 取证
- **变更/提交**：无代码变更（默认 `cdsroot` 已固定 24.1）；新 run `20261113-180248`
- **构建/验证**：`python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN` → 三步 DONE，`verdict=WARN`，receipt 记录 `cdsroot=SPB_24.1`
- **结果**：PASS（含新发现）
- **证据**：`out/sch/netlist-wf/20261113-180248/receipt.json`、`read/summary.md`
- **失败/回退**：无失败；发现 24.1 与 25.1 产物大小逐字节一致（2,214,819 / 2,348,097 / 107,793），且空配置下 `pstchip.dat` 的 body **无 `VALUE`**、primitive 合并为 90 条 → 元件值不可从该产物获取，已写入架构 FR-3
- **下一步**：`netlist.cfg` 语义（长名上限、primitive 展开、VALUE 字段）需从 Capture 的网表设置反推或抓取一次 GUI 生成的 cfg

### SCH-20261113-005：续跑与 fail-closed 校验

- **任务**：SCH-M1-06 / GOV-M2-03
- **变更/提交**：`tools/workflows/sch_netlist/run.py` 增加 `derive_verdict`（已完成运行续跑时保留原结论）
- **构建/验证**：`python .../run.py --run out/sch/netlist-wf/20261113-175848` → `verdict=WARN`、退出码 0（不重跑步骤）；`--run <同一 run> --design <另一个 DSN>` → 退出码 3，拒绝续跑
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261113-175848/resume-check.log`、`resume-mismatch.log`
- **失败/回退**：首次续跑把已完成的 run 重新写成 `verdict=FAIL`（初始值未覆盖），覆盖了原 receipt；改为从 `state.steps[s3_read].detail.verdict` 推导并回写，receipt 恢复为 WARN
- **下一步**：在 s2 之后人为中断再续跑，验证 cursor 连续性（当前只验证了“完成态续跑”和“输入不匹配拒绝”）

### SCH-20261113-004：与参考网表交叉校验 + 工作流收口

- **任务**：SCH-M1-04 / SCH-M1-05
- **变更/提交**：`tools/workflows/sch_netlist/run.py`、`WORKFLOWSPEC.md`；`out/sch/netlist-wf/20261113-175848/`
- **构建/验证**：`python tools/workflows/sch_netlist/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN` → 三步 DONE，`verdict=WARN`
- **结果**：PASS
- **证据**：`out/sch/netlist-wf/20261113-175848/receipt.json`、`state.json`
- **失败/回退**：首次运行把 `CDSROOT` 环境变量（指向 25.1）当作默认值，receipt 记录了 25.1；已改为默认固定 24.1 并由 `--cdsroot` 显式覆盖
- **下一步**：恢复演练（在 s2 后人为中断，验证 `--run` 续跑）

### SCH-20261113-003：网表读取器与结构检查

- **任务**：SCH-M1-03
- **变更/提交**：`tools/common/pst_netlist.py`、`tools/domains/sch/netlist_read/run.py`、`tools/tests/test_pst_netlist.py`
- **构建/验证**：读 `input/projects/TDR8TR/Schematic/allegro` → `nets=1343 nodes=7142 parts=2385 primitives=210 verdict=WARN`
- **结果**：PASS
- **证据**：`out/sch/netlist-read/20261113-01/summary.md`、`netlist.json`（5.3 MB）
- **失败/回退**：`pstxprt.dat` 的位号行以 `':;` 结尾，首版按 `':"` 判断导致 2385 个位号被吃成路径、`NODE-UNKNOWN-REFDES` 全量误报；改用 `^\s*(\S+)\s+'(.*)'\s*:\s*;?$` 后归零
- **下一步**：19 个单点网逐条评审（SCH-M3-02）

### SCH-20261113-002：无 GUI 导出网表（.DSN → pstxnet/pstxprt/pstchip）

- **任务**：SCH-M1-01 / SCH-M1-02
- **变更/提交**：`tools/domains/sch/dsn_export/export_netlist.tcl`、`run.py`
- **构建/验证**：`python tools/domains/sch/dsn_export/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN --out out/sch/netlist-export/20261113-01` → `export ok: 3 files in 5.5s`
- **结果**：PASS
- **证据**：`out/sch/netlist-export/20261113-01/export.json`、`pstxnet.dat`（2,214,819 B）
- **失败/回退**：① 首版 DLL 路径写成 `tools\capture`，实际在 `tools\bin`（load 失败）；② `orExecutePst` 传 11 个参数报 `No matching function`，12 个可执行；③ 同进程第二次导出崩溃 `0xC0000409`，改为一次进程一次导出
- **下一步**：反推 `netlist.cfg` 语义，消除 `ORCAP-36005` 长名截断（SCH-M2-01）

### SCH-20261113-001：可行性取证（现有网表是否可读）

- **任务**：SCH-M1 前置
- **变更/提交**：只读取证，无代码变更
- **构建/验证**：确认 `input/projects/TDR8TR/Schematic/allegro/pst*.dat` 存在且为 `EXPANDEDNETLIST`/`EXPANDEDPARTLIST`/`LIBRARY_PARTS`
- **结果**：PASS
- **证据**：`input/projects/TDR8TR/Schematic/allegro/netlist.log`（PSTWRITER 24.1.0，2026-03-26）
- **失败/回退**：无
- **下一步**：建立解析器

## 验证与证据索引

| 时间 | 对象 | 命令 | 证据 |
|---|---|---|---|
| 2026-11-13 | 参考网表读取 | `python tools/domains/sch/netlist_read/run.py --netlist input/projects/TDR8TR/Schematic/allegro` | `out/sch/netlist-read/20261113-01/` |
| 2026-11-13 | 无 GUI 导出 | `python tools/domains/sch/dsn_export/run.py --design input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN --out <dir>` | `out/sch/netlist-export/20261113-01/` |
| 2026-11-13 | 端到端工作流 | `python tools/workflows/sch_netlist/run.py --design <DSN>` | `out/sch/netlist-wf/20261113-180704/` |
| 2026-11-13 | 导出 vs 参考网表 | `python tools/domains/sch/netlist_compare/run.py --ref input/projects/TDR8TR/Schematic/allegro --cand <dir>` | `out/sch/netlist-wf/20261113-180704/diff-vs-reference.json` |
| 2026-11-13 | 中断续跑演练 | `--stop-after s2_export` 后 `--run` | `out/sch/netlist-wf/20261113-180541-drill/` |
| 2026-11-13 | 解析库用例 | `python -m unittest discover -s tools/tests -v` | `out/gov/tests/20261113-01/report.txt` |

## 失败与回退

| 时间 | 失败 | 原始错误 | 处置 | 状态 |
|---|---|---|---|---|
| 2026-11-13 | DLL 加载失败 | `couldn't load library ...tools\capture\orDb_Dll_Tcl64.dll` | 改到 `tools\bin`，并补 `PATH`（bin/lib/pcb/capture） | CLOSED |
| 2026-11-13 | 参数个数不匹配 | `No matching function for overloaded 'orExecutePst'` | 11 参数不匹配，12 参数可用；参数序见架构文档 | CLOSED |
| 2026-11-13 | 进程崩溃 | `0xC0000409`（同进程二次 `orExecutePst`） | 每次导出新建 tclsh，写入契约 SCH-NET-03 | MITIGATED |
| 2026-11-13 | 网络名被截断 | `ORCAP-36005` 长名重命名（数百条） | 记录为未覆盖范围；待补 cfg 语义 | OPEN |
| 2026-11-13 | 位号解析错 | `NODE-UNKNOWN-REFDES` 误报 2385 个 | 修正正则 + 新增用例 | CLOSED |

## 下一 gate

SCH-M2-01：`netlist.cfg` 语义闭合（长网络名不截断、primitive 不合并），并与参考网表做名称级逐项比对。
