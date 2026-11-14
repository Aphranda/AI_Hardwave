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

### X-20261114-003：电源驱动检查（ERC-02）

- **任务**：ERC-02
- **实现**：`wf.sch.erc-power`（3 步）；`UNDRIVEN`（单节点无驱动源）判 FAIL，`LOAD_ONLY`（多节点负载）判 WARN
- **结果**：
  - 8TR：电源网 106 = DRIVEN 75 / LOAD_ONLY 23 / **UNDRIVEN 8**（即 8 颗 AD4080 的 VDDIO），verdict=FAIL
  - Clock Card：电源网 35 = DRIVEN 19 / LOAD_ONLY 16 / UNDRIVEN 0，verdict=WARN
- **判定口径**：AD4080 `VDDIO` 虽为“内部生成、外部去耦”，网表表现为单节点无驱动源，
  经项目确认仍判 `UNDRIVEN`，不设豁免（写入 WORKFLOWSPEC 已知案例）
- **过程问题**：首版把 `LOAD_ONLY` 也算 FAIL，导致 Clock Card 误判 FAIL → 已拆分判级；
  另发现同秒 run-id 会互相覆盖，两工作流均改为毫秒级 run-id
- **证据**：`out/sch/erc-power/20261114-181429-313/`、`out/sch/erc-power/20261114-181429-481/`

## 当前 checkpoint

- 仅 ERC-04（层次标签）随差分极性工作流交付；其余未实现。

## X-20261114-001：子域占位

- **任务**：规则集归类
- **结果**：PASS（占位）
- **证据**：`docs/review/erc/`
