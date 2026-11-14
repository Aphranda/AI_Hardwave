# REVIEW / erc 任务进度

Status: Draft
Domain: review
Canonical: `docs/review/erc/REVIEW_ERC_TASK_PROGRESS.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/erc/README.md`
Last updated: 2026-11-14

### X-20261114-002：单点网分类（ERC-01）

- **任务**：ERC-01
- **实现**：`wf.sch.erc-single-node`（3 步）→ `findings.json` / `report.md` / `receipt.json`
- **结果**：
  - 8TR：单点网 19 = POWER 8 + SIGNAL 11，verdict=FAIL
  - **8 个 POWER 单点全部是同型号 ADC 的 VDDIO（U12/U17/U22/U27/U32/U37/U42/U47 的 A6）**，即 VDDIO 网络无其它节点
  - Clock Card：单点网 0，verdict=PASS
- **待确认**：ADC VDDIO 是否确为悬空（可能与供电设计/网络命名有关），需硬件确认后才能定性
- **证据**：`out/sch/erc-single/20261114-174537/`、`out/sch/erc-single/20261114-174538/`

## 当前 checkpoint

- 仅 ERC-04（层次标签）随差分极性工作流交付；其余未实现。

## X-20261114-001：子域占位

- **任务**：规则集归类
- **结果**：PASS（占位）
- **证据**：`docs/review/erc/`
