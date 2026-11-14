# 使用说明：wf.sch.diffpair-polarity

> 差分极性检查：从网表 + 层次端口数据里找 P/N 极性错误（引脚映射反、跨层端口交叉、
> 串联元件处 P↔N、落单对、端到端路径反相）。
> 规格与判据见 [WORKFLOWSPEC.md](WORKFLOWSPEC.md)；契约语义见 `docs/CONTRACTS_REGISTRY.md` 的 `SCH-DIFF-01`。

## 1. 前置条件

| 项 | 要求 |
|---|---|
| 网表 | 先用 `wf.sch.netlist-export` 导出 `pstxnet.dat`（必需） |
| Capture | 可选；给了 `--dsn` 才做层次端口检查（需 `CDSROOT` 与 tclsh） |
| 数据表 | `pinmap.json`（引脚功能）、`passthrough.json`（直通通道）、`baseline.json`、`waivers.json` |

## 2. 快速开始

```powershell
python tools/workflows/sch_diffpair/run.py `
  --netlist out/sch/netlist-wf/<run>/netlist/pstxnet.dat `
  --dsn input/projects/TDR8TR/Schematic/TDR_8TR_PROBE_UNIT.DSN
```

产物在 `out/sch/diffpair/<run-id>/`：

| 文件 | 用途 |
|---|---|
| `findings.json` | 结构化结果：counts、pairs、pinmap 冲突、端口交叉、三方核对、路径、豁免 |
| `report.md` | 人读报告（含改图清单与路径段） |
| `fixlist.md` | 可执行改图清单（页/块/端口/问题侧/动作） |
| `paths.json`（`path/` 下） | 端到端路径与 `unmodeled` 终止点 |
| `ports.tsv` | 端口表（kind/page/owner/port/net/aliases/sheet） |
| `command.txt`、`environment.json`、`summary.json` | 复跑命令、环境、摘要 |
| `receipt.json` | 凭证：6 步状态、counts、verdict、`waiver_errors`、未覆盖范围 |
| `report.html` | 自包含单页摘要（随 run 目录落盘，可直接打开） |

## 3. 六个步骤

| 步骤 | 做什么 | 失败时 |
|---|---|---|
| `s1_precheck` | 网表/pinmap/dsn 存在性 | FAIL，停止 |
| `s2_pairs` | 网络配对、落单、两脚元件分类（端接/同对/改名对交叉） | — |
| `s3_pinmap` | 引脚功能 vs 网络名极性 | — |
| `s4_ports` | Capture 端口表 + 块↔子页三方核对 | 缺 tclsh/超时 → WARN，端口段留空 |
| `s6_path` | 端到端路径（串联元件 + 直通模型）；双向结果按无序端点对**去重**后写盘 | 无结果 → WARN |
| `s5_receipt` | 汇总/报告/凭证（六步全部完成后执行） | — |

## 4. 判定语义（`SCH-DIFF-01`）

- **FAIL**：存在未豁免的 `datasheet` 级引脚冲突，或存在路径反相；
- **WARN**：端口交叉、三方核对不一致、改名对交叉、落单、基线漂移；
- **PASS**：以上皆无；
- 豁免（`waivers.json`）不计入 verdict，过期自动失效。

## 5. 维护数据表

| 文件 | 何时改 |
|---|---|
| `tools/domains/sch/diffpair/pinmap.json` | 新增器件极性脚；必须有 `confidence` 与 `source` |
| `tools/domains/sch/diffpair/passthrough.json` | 新增 mux/缓冲/连接器的通道对；未登记器件会记 `unmodeled` |
| `tools/domains/sch/diffpair/baseline.json` | 设计或规则**有意**变化后，解释原因再更新 |
| `tools/domains/sch/diffpair/waivers.json` | 已复核接受的风险，写 `reason/owner/expires` |

读 datasheet 的固定流程（下载 → Ghostscript 渲染 → 读图 → 落库）见 `WORKFLOWSPEC.md` 的“规格书获取与读取”。

## 6. 退出码与续跑

| 码 | 含义 |
|---|---|
| 0 | 跑完（看 receipt 的 verdict） |
| 2 | `--run` 的 workflow 版本与当前不符（fail-closed） |
| 非 0 | 参数/环境错误 |

```powershell
python tools/workflows/sch_diffpair/run.py --run out/sch/diffpair/<run-id>
```

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `path_unmodeled` 很大 | 说明路径停在未建模型的器件；补 `passthrough.json` 或降低期望 |
| `unmatched_blocks>0` | 块端口名集合与子页不全等；查 `report.md` 的匹配失败列表 |
| 基线漂移 | 先确认设计/规则是否真的变了；是则更新 baseline 并写明原因 |
| verdict=FAIL 但全是端口交叉 | 端口交叉按契约只算 WARN；FAIL 一定来自 pinmap 或路径 |

## 8. 验证

```powershell
python -m unittest discover -s tools/tests
python tools/gates/run_all.py
```

## 9. 报告输出（A4 HTML + PDF）

报告建议采用**总分总 + 封面**结构（横板 A4）：

1. 封面：标题/范围/结论/版本；
2. 总：结论先行 + KPI + 全部交叉缩略图；
3. 分：每组交叉一页（图 + 端点表 + 依据 + 修法），另加明细表与方法页；
4. 总：结论、修复路线（P0/P1/P2 + 验收判据）、风险、编制/复核栏。

工作流的**最终交付物包含两类报告**，默认放在 `out/reports/`：

| 产物 | 说明 |
|---|---|
| `<名称>_<日期>.html` | 按模板填充的 A4 竖版报告（可直接浏览器查看） |
| `<名称>_<日期>.pdf` | 由 HTML 导出的 A4 竖版 PDF（用于外发/归档/打印） |

生成流程（模板 `D:\OneDrive\99_模板参考\报告模板\施工日报扩展模板.html`）：

1. 复制模板，替换 `{{...}}` 占位符（项目名/日期/计划对照/完成工作/风险），保留 `.page/.page-header/.main/.page-footer` 四段式与页脚页码；
2. 用 Edge headless 导出 PDF：
   `msedge --headless --disable-gpu --print-to-pdf-no-header --user-data-dir=%TEMP%\edge-report --print-to-pdf=<pdf> file:///<html>`
3. 校验：页数应为 2，页面尺寸约 `595 × 842 pt`（A4 纵向）；
4. 用 Ghostscript 渲染预览图（`gswin64c -sDEVICE=png16m -r100`），确认无跨页/压页脚；
5. 报告内引用的 run-id 必须与 `out/sch/diffpair/<run-id>/` 一致。

> 报告是“人读交付物”，结论仍以 `findings.json` / `receipt.json` 为准；报告与证据不一致时以证据为准并回写报告。
