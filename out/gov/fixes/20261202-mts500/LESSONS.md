# MTS-500 评审经验汇总（2026-12-02）

Status: Draft
Domain: gov

本文件记录 2026-12-02 对 MTS-500 做原理图评审 + PCB/DFM 评审时得到的经验、暴露的工具缺陷与修复方式，
供后续评审复用；不冻结契约、不替代 TODO 状态。

## 1. 一条可复用的评审链路

```
DSN ──(wf.sch.netlist-export)──> pstxnet/pstxprt/pstchip ──(netlist_read)──> JSON
   ├─(wf.sch.erc-single-node)──> 单点网分类
   ├─(wf.sch.erc-power)───────> 电源网驱动（需配合补充核对）
   ├─(wf.sch.diffpair-polarity)> 差分对/极性（依赖 pinmap 覆盖）
   ├─(brd_ipc + sch_audit)────> 图↔板逐脚一致性（IPC-D-356）
   ├─(batch_drc)──────────────> 板级 DRC（副本执行）
   └─(补充脚本)───────────────> 电源树/地/NC/配置脚/保护器件
DFM 报告 ──(去 0 项 + 与 RULES 对齐)──> PCB 评审
```

关键点：

- **先导网表，再谈结论**：所有结论都能追到网表节点/引脚，避免“看图像判断”。
- **DRC 0 ≠ 合格**：Allegro DRC 是设计规则，厂商 DFM 是制造规则；两者口径不同，必须分别出结论。
- **规则要有出处**：每条“应该怎么做”的建议都附厂商手册链接（ST/TI/WIZnet/FTDI），便于复核。
- **证据只追加**：每步落 `out/<域>/<能力>/<run-id>/`，报告引用 run-id。

## 2. 评审产物（可复用结构）

| 产物 | 位置 | 说明 |
|---|---|---|
| 原理图评审报告 | `out/review/MTS-500/20261202-134827/` | HTML/PDF 12 页；13 条发现（8 WARN + 5 INFO） |
| PCB（DFM）评审报告 | `out/review/MTS-500-pcb/20261202-153000/` | HTML/PDF 9 页；DFM 违规 × RULES 对比 |
| 工具缺陷另册 | `out/review/platform-defects/20261202-134827/` | T-01…T-06，含证据与回归建议 |
| 结构化数据 | 上述目录下 `findings.json` / `dfm_items.json` / `receipt.json` | 机器可读，供二次汇总 |

报告模板：`C:\Users\Administrator\Desktop\MP111_DriverStage_Ltspice_Release_v21\bridge_report\MP111_Bridge_Design_Report.html`
（1120×630 横版分页、页眉 logo、页脚页码；本仓库只复用其 CSS 与 logo，不复制其内容）。

## 3. 本次暴露并已修复的工具缺陷

| ID | 位置 | 问题 | 修复 |
|---|---|---|---|
| T-01 | `tools/workflows/sch_board_audit/run.py` | `REPO` 硬编码 `D:\Work\AI_Hardwave`，换机即 FAIL | 改由 `__file__` 推导；新增 `--cdsroot` 透传 |
| T-02 | `tools/common/pst_netlist.py` | 引脚名判定 `endswith("':")` 与实际 `'PE2':;` 不符 → `pin_name` 全空 | 先 `rstrip(';')` 再匹配 |
| T-03 | `tools/workflows/sch_erc_power/run.py` | 电源网正则不覆盖 `+3.3VD`/`+4.5V`/`+15V`/`USB_5V0`/`DCIN` | 扩展正则；新增 `PORT_DRIVEN`（连接器供电）分类 |
| T-05 | `tools/domains/sch/sch_audit/run.py` | `NC` 与板级 `N/C` 归一并剔除，输出不披露归一计数 | `findings.nc_normalized` + 报告段 |
| T-06 | `tools/domains/sch/diffpair/{baseline,pinmap}.json` | 基线与引脚表未按设计切换，恒报漂移 | 未修复（需按工程设计选择） |

回归用例：`tools/tests/test_review_fixes.py`（引脚名解析、电源网命名、N/C 归一化、仓库根推导）。
T-04（空 cfg 无 VALUE/PINUSE）属导出配置问题，维持文档声明的限制。

## 4. 报告工程经验

1. **模板复用**：只借 CSS/logo/分页骨架，内容按页面数据生成，避免手写 HTML。
2. **分页要手工编排**：自动按估算高度切分会写出“只剩两行”的续页；改为“每页一个主题 + 高度预算 430/443px”，
   超限脚本告警，表格按行数均分（如 13 条发现 6/7 两页）。
3. **图要裁到信息区**：Allegro Measure 截图裁掉灰边后放大，文字才可读；图内嵌 base64，报告单文件可分发。
4. **链接要可点**：Markdown `[文字](url)` 在生成器里转 `<a>`；发现清单每行附厂商依据。
5. **PDF 导出**：本机无 Chrome/LibreOffice，用 Edge 无头打印（`--headless=new --no-pdf-header-footer`）；
   CSS `@page { size:1120px 630px }` 决定 PDF 页尺寸（840×473 pt）。
6. **口径披露**：被剔除的条目（0/通过、0.00 mil）在报告里写明“剔除原因 + 剩余数量”，避免读者以为漏项。

## 5. 仍未解决 / 待办

- **DRC 工具陷阱**：atch_drc.exe 是 GUI（Input/Output Design 对话框），不是 CLI；批处理 DRC 用 dbdoctor.exe
  （MTS-500 证据：out/sch/drc-mts500/20261202-134920/dbdoctor.log，0 错）。无头改约束需 Allegro 批处理 + Skill，未验证。
- **input 域缺失**：本工作区 `tools/domains/input/`、`docs/input/**`、`out/input/**` 均不在，
  导致 `test_input_inventory` 2 例失败、doc-gate 16 项、tool-gate 25 项、archive-gate 823 项基线失败；
  与本次改动无关，补齐后才能要求 `run_all.py` 全绿。
- **BOM/取值**：空 `netlist.cfg` 导出无 `VALUE`/`PINUSE`，涉及取值的判断只能记 WARN。
- **DFM 规则库**：本次把 `RULES/IPC2221B_DFM_设计规则.md` 与厂商 DFM 项做了人工映射；
  建议把映射固化成数据表（DFM 项 → L1–L11），减少每次重做。
- **报告生成器未登记**：`build_slides.py`/`build_pcb.py` 目前是 run 目录里的私有脚本，
  若要长期复用，应按四型判型（WORKFLOW/STANDALONE）登记进 `tool_registry` 与判型表，并补用例。

## 6. 复现入口

```powershell
# 原理图链路
python tools/workflows/sch_netlist/run.py --design <MTS-500.DSN> --cdsroot <CDSROOT>
python tools/workflows/sch_erc_single/run.py --netlist <pstxnet.dat> --project MTS-500
python tools/workflows/sch_diffpair/run.py --netlist <pstxnet.dat> --out-root out\sch\diffpair-mts500
python tools/domains/sch/brd_ipc/run.py --brd <MTS-500.brd> --out <ipc> --cdsroot <CDSROOT>
python tools/domains/sch/sch_audit/run.py --netlist <pstxnet.dat> --ipc <ipc> --out <audit>
# 报告
python out\review\MTS-500-pcb\20261202-153000\build_pcb.py
```
