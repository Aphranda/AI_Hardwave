# WorkflowSpec：wf.sch.diffpair-polarity

> 使用说明（快速开始/参数/退出码/排障）见同级 `README.md`。

## id / version

`wf.sch.diffpair-polarity` / v1

## inputs

| 输入 | 类型 | 说明 |
|---|---|---|
| netlist | path | `pstxnet.dat`（原理图扁平网表） |
| dsn | path（可选） | Capture 设计，供层次端口抽取 |
| run_root | path | 证据根，默认 `out/sch/diffpair/` |

## preconditions

- 网表存在且可解析；
- `tools/domains/sch/diffpair/pinmap.json` 存在；
- 若给 `dsn`，文件存在（端口抽取失败不阻塞）。

## steps

| id | type | action | expect | evidence |
|---|---|---|---|---|
| s1_precheck | query | 检查输入与 pinmap | 全部存在 | state.json |
| s2_pairs | query | 配对 P/N、找落单、找串联穿越 | 输出计数 | state.json |
| s3_pinmap | query | 器件引脚功能 vs 网络名极性 | 输出冲突列表 | state.json |
| s4_ports | query | Capture 层次端口→扁平网（best-effort） | 取到行→DONE；0 行→WARN | `ports.tsv`、`s4_ports.log` |
| s5_receipt | evidence | 汇总 findings/report/receipt | verdict 生成 | `findings.json`、`report.md`、`receipt.json` |

## transport

`offline`（本机 CLI；s4 调用本地 `tclsh` 只读打开 DSN）。

## receipt_schema

`wf.sch.diffpair-polarity.receipt.v1`：workflow id/version、run、inputs(sha256)、steps、findings 计数、verdict、`unverified_scope`。

## 判定

- `pinmap_mismatch > 0` → **FAIL**（引脚功能与网络极性冲突，最确定）；
- 否则有 `unpaired` → WARN；否则 PASS。
- s4 取不到端口行只记 WARN，不影响电气结论，但 `unverified_scope` 必须写明。

## 状态与恢复

- 唯一状态源 `<run>/state.json`（cursor + 每步 status）；
- `--run <dir>` 续跑，版本不匹配 fail-closed。

## 已知债务

1. 端口表已打通（2083 行）并做块↔子页三方核对；1 个块因端口名集合不全等未匹配（启发式限制）；
2. 引脚功能表只覆盖 FT2232（datasheet）与 FT601（assumed），AD4080/连接器待补；
3. 串联穿越检查会把“差分端接电阻”（正常）也列出来，需要人工区分或加白名单规则；
4. 自动化用例已补 5 条（仅字符串/分类层，集成用例待补）；
5. 穿越已分类：端接（R，正常）/ 同对桥接（审查）/ 改名对交叉（审查）；无白名单文件，靠类别规则。

## 豁免

`waivers.json` 登记已复核接受的发现（pinmap/port/three_way/bridge 四类 id，支持 expires）；
豁免项在报告中单列，不参与 verdict；过期自动失效。

## 路径检查（s6_path）

步骤 s6 调用 `tools/domains/sch/diffpair/pathcheck.py`：
- 串联边：两端都带极性且基名不同的两脚元件；
- 同基名 P↔N = 差分端接，不当作通路；一端无极性（GND/电源）= 非通路；
- 直通器件由 `passthrough.json` 提供 pin 对；未登记器件记入 `unmodeled`，不假设导通；
- 输出 `path/paths.json`，counts 进 `path_pairs/path_inverted/path_unmodeled`。

## 规格书（datasheet）获取与读取

极性判据必须可追溯到 datasheet；流程固定为：

1. **下载**（本机无 PDF 阅读器依赖）：
   `Invoke-WebRequest -Uri <datasheet-url> -OutFile out/_scratch/<run>/<part>.pdf -UseBasicParsing`
   优先厂商官网；JLC/Lcsc 商品页通常指向同一份 TI/ADI 原厂 PDF。
2. **渲染成图**（本机有 Ghostscript）：
   `gswin64c -q -dNOPAUSE -dBATCH -sDEVICE=png16m -r150 -dFirstPage=<n> -dLastPage=<n> -sOutputFile=<out>/pin_%d.png <pdf>`
   引脚表通常在 "Pin Configuration and Functions" 页；直接文本提取会丢列，不可靠。
3. **读图取表**：用 `read_image` 打开渲染图，人工核对 `PIN NO.` 与 `NAME` 两列，抄成表。
4. **落库**：
   - 极性脚 → `pinmap.json`（`confidence=datasheet`，`source` 写文档号+页码）；
   - 直通通道 → `passthrough.json`（`pairs` 为脚号对，`confidence=datasheet`）；
   - 符号缓存与 datasheet 不一致时，**以 datasheet 为准**，并把差异记入进度日志。
5. **复核**：重跑工作流，新增/变化的 `pinmap_mismatch` 必须能逐条指回 datasheet 页码。

已用此流程确认：HD3SS3212（SLASE74F p.6）RKS 20 脚，`A0p=3/A0n=4、A1p=7/A1n=8、SEL=9、C1n=12/C1p=13/C0n=14/C0p=15、B1n=16/B1p=17/B0n=18/B0p=19`。

## 步骤契约字段（A2）

| 步骤 | precondition | timeout | retry | on_failure | idempotent |
|---|---|---|---|---|---|
| s1_precheck | netlist/pinmap 存在；dsn 若给出则存在 | 5s | 0 | FAIL，终止 | 是 |
| s2_pairs | s1 DONE | 60s | 0 | FAIL，终止 | 是（只读） |
| s3_pinmap | pinmap.json 可解析 | 30s | 0 | FAIL，终止 | 是 |
| s4_ports | s1 DONE 且给出 dsn | 600s | 0 | WARN，端口段留空 | 是（只读，DSN 锁文件除外） |
| s6_path | s1 DONE | 600s | 0 | WARN，路径段留空 | 是 |
| s5_receipt | 前序步骤均有状态 | 30s | 0 | FAIL，终止 | 否（写证据） |

## 交付物（含报告）

- 机器可读：`findings.json`、`summary.json`、`receipt.json`、`path/paths.json`、`ports.tsv`；
- 人读：`report.md`、`fixlist.md`；
- **最终报告：A4 竖版 HTML + PDF**（模板填充后经 Edge headless 导出，`out/reports/`；流程见 `README.md` §9）。

## 路径去重

`pathcheck.py` 在写 `paths.json` **之前**按无序端点对去重（A→B 与 B→A 只保留一条）；
`path_pairs`、`path_inverted` 均为去重后口径。

## 豁免政策（无板级特殊豁免）

每块板的原理图不同，**不得把“某块板的已知良性项”写进代码或白名单**：

- `waivers.json` 默认保持空；仅在“跨板通用、且有独立复核”的风险上登记；
- `netlist_read` 的 `NET-SINGLE-NODE` 等检查不做器件级 allowlist（例如 ADC 的 IOVDD），
  该 WARN 如实上报，由人按当板 datasheet 判断；
- 若某条确实需要长期忽略，必须写清 `reason/owner/expires`，并能在换板后自动失效。
