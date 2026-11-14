# REVIEW 域标准文档独立评审（20261114-01）

Status: Draft
Domain: review
Canonical: `out/review-audit/20261114-01/review.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`, `docs/README.md`, `docs/CONTRACTS_REGISTRY.md`
Last updated: 2026-11-14

## 0. 评审对象 / 方法 / 环境

**对象**

| # | 文件 | 角色 |
|---|---|---|
| 1 | `docs/review/REVIEW_ARCHITECTURE.md` | 域语义（canonical） |
| 2 | `docs/review/REVIEW_TODO.md` | 任务状态 |
| 3 | `docs/review/REVIEW_TASK_PROGRESS.md` | 执行证据 |
| 4 | `docs/README.md` | 总索引（第 94–96 行含 REVIEW 行） |
| 5 | `AGENTS.md`、`docs/gov/GOV_ARCHITECTURE.md`、`docs/gov/GOV_TOOL_PLATFORM_ARCHITECTURE.md`、`docs/CONTRACTS_REGISTRY.md` | 规范依据 |

**方法**：评审阶段只读。逐行读文档；读 `out/**/findings.json`、`receipt.json`、CSV、PDF 原始字节；
运行文档门禁、工具门禁、单测与 `run_all.py`；用 `sha256`/行计数/正则核对声明数字。评审阶段未改 `docs/`、`tools/`、`input/`，未运行任何写设计操作；评审后按用户指令实施整改（见 §7），整改阶段仅改文档与 `tools/gates/run_all.py`。

**环境**：Windows，cwd `D:\Work\AI_Hardwave`；Python 3.12.14（`C:\Users\10447\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`）；
Cadence SPB 24.1 在 `D:\Hardware\Cadence\SPB_24.1`（本次未调用，板级证据用既有产物核验）；评审时间 2026-11-14 00:24–00:30（Asia/Shanghai）。

**只读例外（主动披露）**：按任务要求运行 `run_all.py` 时，其中的 `gui-gate` 会写
`out/gui_verify/selfcheck.json`（`tools/gui/app.py:432-434`，覆盖写）。该文件现为本次运行产物（519 B，内容为三页签 JSON），
无法复原运行前内容；此副作用本身记为缺陷 D10。

## 1. 逐项结论

| 编号 | 要求 | 证据 | 结论 |
|---|---|---|---|
| 1 | 5 字段元数据在标题后 7 行内、顺序固定、`Canonical` 等于自身路径、`Related` 中 `docs/**.md` 真实存在 | 三份文档字段均在第 3–7 行：`REVIEW_ARCHITECTURE.md:3-7`、`REVIEW_TODO.md:3-7`、`REVIEW_TASK_PROGRESS.md:3-7`；顺序 Status→Domain→Canonical→Related→Last updated；脚本核对 `order_ok=True`、`canonical match=True`（三份）；Related 中 9 个 `docs/**.md` 引用 `exists=True` | **符合** |
| 2 | 首行一级标题；文件名符合 `<DOMAIN>_<SUBJECT>_<TYPE>.md` | `:1` 分别为 `# REVIEW 原理图审查架构` / `# REVIEW 待办` / `# REVIEW 任务进度`；文件名为 `<DOMAIN>_<TYPE>.md`（`AGENTS.md` §3.4 允许的简式），`doc-gate` NAMING 无告警 | **符合** |
| 3 | 三份文档在 `docs/README.md` 有索引行 | 行确实存在：`docs/README.md:94-96`；但表结构损坏：`:88` 是孤儿标题 `## 工具平台\|`，`:90-92` 是 2 列表头，`:94-96` 是 3 列行且前面有空行（Markdown 不构成表格）；三份文档也不在 §2“域目录入口”（`:20-26`）、§3 canonical 表（`:29-38`）、§4“受治文档清单”（`:42-60`）；`docs/review/README.md` 不存在 | **部分符合** |
| 4 | TODO↔TASK_PROGRESS 双向可追溯；状态词合法；`DONE` 带证据路径 | 31 个 TODO ID；5 个 DONE 的证据路径全部存在（`:18-22`）；反向引用无悬空 ID。但：`REVIEW-M1-02`（`:19`，DONE）在进度日志中**无任何记录**（grep `M1-02`=0）；`REVIEW-ERC-04` 状态写成 `✅（三方核对）`（`:72`），不在 TODO/DOING/DONE/BLOCKED/PENDING/占位 之列且无证据路径；`REVIEW-ERC-06` 为 `BLOCKED（无方向语义）`（`:74`，词根合法但带未约定注释）；`REVIEW_ARCHITECTURE.md:85` 引用 `REVIEW-ERC-08`，TODO 的 ERC 表（`:67-75`）只有 01–07；进度条目用 `## REVIEW-…`（`:22` 起），与仓库惯例 `### SCH-…：`/`### GOV-…：` 不同，导致 `check_docs.py:192` 的条目正则（要求 `^###`）匹配不到，`PROGRESS-ORDER` 实际未生效 | **部分符合** |
| 5a | 差分极性数字与 verdict | `out/sch/diffpair/20261113-231425-370/summary.json:14,15,17,21`：`pinmap_mismatch=6`、`port_crossings=6`、`three_way_mismatch=6`、`path_inverted=8`；`receipt.json:59` `"verdict":"FAIL"`；`state.json:1086` 同；`findings.json` 与 `summary.json` sha256 相同（`0FFFF7…F16C8`）；`baseline.json` 计数逐项一致 | **符合** |
| 5b | 图↔板：重导 IPC 后 `swap=0`，`only_sch=16`、`only_brd=42` | `out/sch/board-audit/20261113-234844/receipt.json:18-19`：`swap=0 … only_sch=16 only_brd=42`；`audit/findings.json` 同（16/42，`swaps=[]`）；`out/sch/audit/20261113-03/findings.json` 同；旧 IPC 的对照也真实：`audit/20261113-01`、`-02` 的 `swaps` 均为 32（`n_swap=32`）。“4 月板”= `allegro/tdr_8tr_probe_unit.brd`，mtime 2026-04-08 14:37，与 receipt 一致 | **符合**（数字），**部分符合**（定性见 D5） |
| 5c | 报告 12 页、MediaBox 横向 A4 | 读 PDF 字节：`pages=12`（`/Type /Page` 12 次；`/Count` 出现 8/4/12）；12 处 MediaBox 唯一值 `0 0 841.91998 594.95996` = 841.92×594.96 pt（297×210 mm，横向 A4）；`/Producer Skia/PDF m157`、`CreationDate D:20261113161636+00'00'`（本地 2026-11-14 00:16:36） | **符合**（页数/尺寸）；封面与“总分总”版式无法判定（无 PDF 文本库，字体子集不可解码） |
| 5d | `gui-gate` 在 `run_all` 内且 rc=0 | `tools/gates/run_all.py:53-60` 确含 `gui-gate`；本次运行输出 `[gui-gate] rc=0 elapsed=0.31s` | **符合** |
| 6 | 规则/边界自洽；无未标注的占位承诺 | “不改图”（ARCH:12,19）、“原理图只判连接不判几何”（ARCH:75）与工具实现一致；但“**不做板级特殊豁免**”（ARCH:20）与报告把 42 条板侧差异判为“结构项”接受相抵触；“**本域不输出任何 PCB 结论**”（ARCH:121）与同节 `图↔板连接性比对 ✅ 已有`（ARCH:111）、报告结论“板与图连接性一致；差异为结构项”相抵触；未发现未标注的交付承诺 | **部分符合** |
| 7 | `SCH-DIFF-01` 在契约登记表存在且状态与文档一致（pending） | `docs/CONTRACTS_REGISTRY.md` 共 8 行契约（`:16-23`），无 `SCH-DIFF-01`（`Select-String` 匹配数 0）；`:64` 明写“8 条契约全部为 pending”；`docs/sch/SCH_TODO.md:62` 仍把“登记 `SCH-DIFF-01`”列为 **TODO**（`SCH-M2-18`）；`out/_scratch/20261113-05/a4_docs.py:10-16` 只是一段未生效的插入脚本 | **不符合** |
| 8 | 门禁 verdict 与失败项 | 加 `PYTHONUTF8=1` 后：doc-gate `FAIL=0 docs=20 tool_docs=10 verdict=PASS`；tool-gate `tools=14 triage=14 PASS`；tests `29 tests OK`；gui-gate `rc=0 0.31s`；`SUMMARY verdict=PASS`，整体 `rc=0`。但按文档给出的原样命令 `python tools/gates/run_all.py`：**整体 rc=1**，`UnicodeEncodeError: 'gbk' codec can't encode character '\u25b6'`（`run_all.py:76`）；进程内 4 项检查虽全 rc=0，汇总行未打印 | **部分符合** |

## 2. 缺陷清单

| ID | severity | 位置 | 问题 | 建议 |
|---|---|---|---|---|
| D1 | **Major** | `REVIEW_ARCHITECTURE.md:150`；`REVIEW_TODO.md:62`；`REVIEW_TASK_PROGRESS.md:20` | 把不存在的契约 `SCH-DIFF-01` 当作“verdict 语义的唯一事实源”，并把它描述为“仍 pending”。登记表是唯一事实源，登记表中无此 ID；“升 active”的任务对象不存在。 | 在 `CONTRACTS_REGISTRY.md` 登记 `SCH-DIFF-01`（`status: pending`，补齐 clause_loc/code_anchor/check，参考 `out/_scratch/20261113-05/a4_docs.py:10-16` 的草案），或改写为“待登记（`SCH-M2-18`）”，二选一，保持三处一致。 |
| D2 | **Major** | `tools/gates/run_all.py:76`；`REVIEW_TASK_PROGRESS.md:27,37,46,54`；`out/gov/gates/20261113-01/report.txt` | 文档 4 次声称“`run_all.py` 门禁通过”，但按 `AGENTS.md` §6 的原样命令运行会因打印 `▶` 在 GBK 控制台崩溃并返回 1；唯一的门禁证据是 2026-11-13 23:03 的 `out/gov/gates/20261113-01`（`docs=16 tools=11`，当前为 20/14），不能证明 20261114 的四次变更。 | 修 `run_all.py` 输出编码（顶部 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` 或安全打印）；每次“门禁通过”落 `out/gov/gates/<run-id>/report.txt` 并在进度条目写路径。 |
| D3 | **Major** | `docs/README.md:88-96`、`:20-26`、`:29-38`、`:42-60`；`:7` | 索引行存在但结构损坏（孤儿标题 `## 工具平台\|`、2 列表头后接 3 列行、空行截断表格）；review 域未进入 §2 域入口、§3 canonical、§4 受治文档清单；`Last updated: 2026-11-13` 落后于文件 mtime 2026-11-14 00:19:41；`docs/review/README.md` 缺失。 | 重写 88–96 为合法表格；§2/§3/§4 各加 review 行；补 `docs/review/README.md`；把 Last updated 改为 2026-11-14。 |
| D4 | **Major** | `REVIEW_TODO.md:19,72,74`；`REVIEW_ARCHITECTURE.md:85`；`REVIEW_TASK_PROGRESS.md:22-92` | 任务闭环缺口：`REVIEW-M1-02` DONE 但无进度记录；`REVIEW-ERC-04` 用 `✅（三方核对）` 作状态且无证据路径；架构引用 `REVIEW-ERC-08` 而 TODO 无此任务；进度条目用 `##` 导致门禁的倒排检查形同虚设。 | 补 `REVIEW-20261113-006`（或插入既有条目）记录 M1-02；ERC-04 改 `DONE` 并给 `out/sch/diffpair/20261113-231425-370/`；补/删 `REVIEW-ERC-08`；进度条目统一 `### REVIEW-YYYYMMDD-NNN：` 并加 `## 记录` 段。 |
| D5 | Minor | `REVIEW_TASK_PROGRESS.md:17`；`out/sch/audit/20261113-03/findings.json:95-306` | “差异 16/42 全部为测试点与地脚”不准确：42 中 26 条 N/C 含 `T1–T8`（BSS138PS，SOT363）的 3/4/5 脚、`G1`（SG3225VAN 晶振）2 脚、refdes `-` 的 `A0`，并非测试点/地脚；只有 16 条 GND 是连接器地脚。 | 改为“26 N/C（未接引脚/未装配焊盘）+ 16 GND（连接器地脚）”，或引用报告原文的“测试点/未装配焊盘”并注明 `T1–T8`/`G1` 实为器件未接引脚。 |
| D6 | Minor | 报告 HTML（`out/reports/AI_Hardwave_差分极性检查报告_横板_20261113.html`；PDF 为 Skia 于 4 s 后生成，推断同源，PDF 内文字无法解码核验） | 报告前提表写“旧 IPC 2026-02-12”，但产生 32 swap 的审计证据（`audit/20261113-01`、`-02`、`analysis/20261113-01`）使用的都是 `allegro/tdr_8tr_probe_unit.ipc`，其 IPC 内日期为 **2026-01-30 16:19:19**，`out/sch/analysis/20261113-01/report.md:5,10` 也明确写“2026-01-30 导出”；2026-02-12 是 `GERBER/` 与 `CAM/` 下另一份 IPC，遍历 `out/**/findings.json` 无任何审计使用它。 | 把日期改为 2026-01-30，或改用 2026-02-12 的 IPC 重跑并换证据。 |
| D7 | Minor | `REVIEW_ARCHITECTURE.md:133`；`out/sch/diffpair/20261113-231425-370/` | §4 声明差异产物含 `report.html`，该 run 目录实际只有 `report.md`/`findings.json`/`summary.json`/`fixlist.md`/`receipt.json`/`state.json`/`ports.tsv`/`path/`/`logs/`，无 `report.html`。 | 删去 `report.html` 或补生成；以 `out/reports/*.html` 说明人读 HTML 的位置。 |
| D8 | Minor | `REVIEW_ARCHITECTURE.md:105-121`；`REVIEW_TASK_PROGRESS.md:66-71`；报告结论 | “PCB 审查（占位）”与“图↔板连接性比对 ✅ 已有”并存；“本域不输出任何 PCB 结论”与报告“板与图连接性一致；差异为结构项”的结论并存，边界表述需要收敛。 | 将 §2.5 拆成“已交付：连接性比对”和“未开始：几何/约束”，并把“不输出任何 PCB 结论”改为“不输出几何/约束结论，只输出 pin/net 连接性结论”。 |
| D9 | Minor | `REVIEW_TODO.md:36-75` | 章节顺序为 M2→M2.2→M4→M3→M2.1（M4 在 M3 前、M2.1 在 M3 后）；`:12` 的 task ID 规则只写 `REVIEW-M<里程碑>-<NN>`，未覆盖实际使用的 `REVIEW-ERC-NN`。 | 按里程碑重排；ID 规则补 ERC 变体。 |
| D10 | Minor | `docs/gov/GOV_ARCHITECTURE.md:30`；`tools/gui/app.py:432-434` | 治理文档称“门禁只读”，但 `run_all` 内含的 `gui-gate` 会覆盖写 `out/gui_verify/selfcheck.json`；本次评审即触发覆盖，与“证据只追加”原则冲突。 | 让 `gui-gate` 写到新的 run-id 目录，或把该文件明确为“可重生成的检查产物”并从证据清单中移出。 |

## 3. 必须修改项（≤5，可执行）

1. **契约**：登记 `SCH-DIFF-01`（`pending`，补 clause_loc=`docs/sch/SCH_ARCHITECTURE.md`、code_anchor=`tools/workflows/sch_diffpair/run.py`、check），并同步 `REVIEW_ARCHITECTURE.md:150`、`REVIEW_TODO.md:62`、`REVIEW_TASK_PROGRESS.md:20`；若暂不登记，三处统一改为“待登记（`SCH-M2-18`）”。
2. **索引**：修 `docs/README.md:88-96` 的损坏表格；§2/§3/§4 增加 review 行；更新 `Last updated` 为 2026-11-14；补 `docs/review/README.md`。
3. **门禁**：修 `tools/gates/run_all.py` 的 GBK 输出崩溃，使 `python tools/gates/run_all.py` 返回 0；每次门禁通过落 `out/gov/gates/<run-id>/report.txt`，并在进度条目引用该路径；`gui-gate` 改为只读或改写到新 run 目录。
4. **闭环**：补 `REVIEW-M1-02` 的进度记录；`REVIEW-ERC-04` 改 `DONE` + 证据路径；补 `REVIEW-ERC-08` 或删除该引用；进度条目统一为 `### REVIEW-YYYYMMDD-NNN：` 并加 `## 记录`。
5. **事实修正**：把“16/42 全部为测试点与地脚”改为“26 N/C（含 T1–T8/G1 未接引脚、A0）+ 16 GND”；把报告旧 IPC 日期 2026-02-12 改为 2026-01-30（或换证据）；§4 删除/补齐 `report.html`。

## 4. 与文档自述不一致之处

1. **“run_all 门禁通过”**（`REVIEW_TASK_PROGRESS.md:27,37,46,54`）：原样命令实测整体 rc=1（GBK 编码崩溃），仅加 `PYTHONUTF8=1` 才 PASS。
2. **“门禁只读”**（`GOV_ARCHITECTURE.md:30`）：`gui-gate` 覆盖写 `out/gui_verify/selfcheck.json`。
3. **“`SCH-DIFF-01` 仍 pending”**（`REVIEW_TASK_PROGRESS.md:20`）：登记表无此契约；“唯一事实源”（`REVIEW_ARCHITECTURE.md:150`）落空。
4. **“REVIEW-M1-02 DONE”**（`REVIEW_TODO.md:19`）：`TASK_PROGRESS` 无对应执行记录。
5. **“差异 16/42 全部为测试点与地脚”**（`REVIEW_TASK_PROGRESS.md:17`）：证据含 MOSFET/晶振/`-` 的未接引脚，非测试点。
6. **“本域不输出任何 PCB 结论”**（`REVIEW_ARCHITECTURE.md:121`）：报告与 §2.5 已给出“板与图连接性一致；差异为结构项”的结论。
7. **“不做板级特殊豁免”**（`REVIEW_ARCHITECTURE.md:20`）：报告以“结构项”接受 42 条板侧差异。
8. **“受治文档必须出现在 §4；否则门禁 INDEX-COVERAGE 报 FAIL”**（`docs/README.md:84`）：review 三文档不在 §4，门禁仍 PASS（`check_docs.py:142-154` 只做全文子串匹配，未实现该规则）。
9. **`docs/README.md` 的 `Last updated: 2026-11-13`**：文件 mtime 为 2026-11-14 00:19:41，且已加入 REVIEW 行。

## 5. 复跑记录（本次实测）

```text
# 1) 原样命令（失败）
& <python> tools/gates/run_all.py
  → EXIT=1
  → UnicodeEncodeError: 'gbk' codec can't encode character '\u25b6' ...
    File "D:\Work\AI_Hardwave\tools\gates\run_all.py", line 76, in main
      print("  " + ln)

# 2) 加 UTF-8 后（通过）
$env:PYTHONUTF8='1'; & <python> tools/gates/run_all.py
  [doc-gate] rc=0 elapsed=0.08s   SUMMARY docs=20 tool_docs=10 FAIL=0 WARN=0 INFO=1 verdict=PASS
  [tool-gate] rc=0 elapsed=0.06s  SUMMARY tools=14 triage=14 FAIL=0 verdict=PASS
  [tests] rc=0 elapsed=1.21s      Ran 29 tests ... OK
  [gui-gate] rc=0 elapsed=0.31s
  SUMMARY verdict=PASS
  EXIT=0

# 3) 单跑文档门禁
& <python> tools/gates/doc_gate/check_docs.py
  [INFO] CONTRACT-COUNT docs/CONTRACTS_REGISTRY.md: 登记 8 条契约
  SUMMARY docs=20 tool_docs=10 FAIL=0 WARN=0 INFO=1 verdict=PASS   EXIT=0

# 4) PDF
pages=12; MediaBox variants=[(b'0 0 841.91998 594.95996', 12)]
Producer=Skia/PDF m157; CreationDate=D:20261113161636+00'00'

# 5) 契约
CONTRACTS_REGISTRY.md 行数=8；SCH-DIFF 匹配=0

# 6) 图↔板（旧 vs 新）
audit/20261113-01: n_swap=32, only_sch=16, only_brd=42
audit/20261113-02: n_swap=32, only_sch=16, only_brd=42
audit/20261113-03: n_swap=0,  only_sch=16, only_brd=42
board-audit/20261113-234844: swap=0, only_sch=16, only_brd=42（独立重导 IPC）
```

## 6. 最终结论

**PASS_WITH_CHANGES**

- 无 Blocker：核心数字与产物全部可复核（6/8/6/6、FAIL、swap 0、16/42、PDF 12 页横向 A4、gui-gate rc=0）。
- 4 项 Major 必须改（D1 契约、D2 门禁与证据、D3 索引、D4 任务闭环），其中 D1 优先级最高：文档把不存在的契约称为“唯一事实源”，会误导后续裁决与升级流程。
- 6 项 Minor 为事实措辞与边界表述问题，可与 Major 同批修正。

> 上表为**评审时状态**。评审后作者侧已整改，结果见 §7；本报告保留“as-found”证据，不因整改回写原结论。

## 7. 整改记录（评审后，2026-11-14）

整改与复核在同一工作树上完成；门禁以默认环境命令复跑（不再依赖 `PYTHONUTF8=1`）。

| 缺陷 | 状态 | 落地 |
|---|---|---|
| D1 | 已修 | `docs/CONTRACTS_REGISTRY.md` 新增 `SCH-DIFF-01`（`pending`，clause=`docs/review/REVIEW_ARCHITECTURE.md` §5，anchor=`tools/workflows/sch_diffpair/run.py`），§5 改“9 条”；评审中一度出现两条重复登记，已合并为表内一行 |
| D2 | 已修 | `tools/gates/run_all.py` 单处 stdout/stderr UTF-8 `reconfigure`；默认命令 `python tools/gates/run_all.py` → rc=0；证据 `out/gov/gates/20261114-004010/report.txt` |
| D3 | 已修 | `docs/README.md` 坏表重写，§2/§3/§4/§8 覆盖 review，`Last updated` 2026-11-14；新建 `docs/review/README.md` |
| D4 | 已修 | `REVIEW_TASK_PROGRESS.md` 补 M1-02 条目（`REVIEW-20261113-006`）、标题统一 `###`；`REVIEW_TODO.md` 的 ERC-04 置 `DONE`+证据、新增 `REVIEW-ERC-08`、ERC-06 状态规范化、ID 规则补 `REVIEW-ERC-NN` |
| D5 | 已修 | checkpoint 改为“`only_brd=42` = 26 N/C（T1–T8 3/4/5、G1.2、A0）+ 16 GND” |
| D6 | 已修 | 由原 HTML 生成 `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113_r2.html`（仅替换 2026-02-12→2026-01-30）并 Edge headless 导出 `..._r2.pdf`；实测 12 页、MediaBox 841.92×594.96；原版保留为历史证据，另留 `..._ERRATA.md`；并修正 `docs/input/INPUT_PROJECTS_REGISTRY.md` 的旧 IPC 行（`allegro/…` 2026-01-30） |
| D7 | 已修 | `REVIEW_ARCHITECTURE.md` §4 产物清单移除 `report.html` |
| D8 | 已修 | `REVIEW_ARCHITECTURE.md:121` 改为“不输出 PCB 结论；结构项仅描述差异构成” |
| D9 | 已修 | `REVIEW_TODO.md` 重排为 M1→M2→M2.1→M2.2→M3→M4；`REVIEW-M2-12` 归入 M2 表；ID 规则已补 ERC |
| D10 | 已修 | `gui-gate` 增加 `--no-write`，`run_all` 不再写 `gui-selfcheck.json`；独立自检改写 `out/gui_verify/<run-id>/selfcheck.json`；门禁运行前后证据 mtime 不变 |

**复核命令与结果**

```text
python tools/gates/run_all.py
  [doc-gate]  rc=0  SUMMARY docs=21 tool_docs=10 FAIL=0 verdict=PASS（登记 9 条契约）
  [tool-gate] rc=0  SUMMARY tools=14 triage=14 FAIL=0 verdict=PASS
  [tests]     rc=0  Ran 29 tests ... OK
  [gui-gate]  rc=0
  SUMMARY verdict=PASS   EXIT=0
```

**D6 复现**：`msedge --headless --disable-gpu --no-first-run --allow-file-access-from-files --print-to-pdf-no-header --print-to-pdf=<out.pdf> file:///..._r2.html`；校验 `/Type /Page`=12、MediaBox=`0 0 841.91998 594.95996`（12 页一致）。

**剩余项**：无（D6/D9/D10 已收口）。契约 `SCH-DIFF-01` 仍为 `pending`，需独立复核后方可升 `active`。
