# REVIEW / polarity 架构

Status: Active
Domain: review
Canonical: `docs/review/polarity/REVIEW_POLARITY_ARCHITECTURE.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/polarity/README.md`
Last updated: 2026-11-14

## 范围

差分对配对、引脚极性（datasheet）、跨层端口一致性、端到端路径与反相定位。

## 不变量

1. 判据必须 datasheet/规范可追溯（`pinmap.json` 带 `source` 页码）；
2. 未登记器件不假设导通，记 `unmodeled`；
3. 不做板级特殊豁免；
4. verdict：datasheet 级冲突或路径反相 → FAIL；端口/三方/落单 → WARN。

## 入口

- 工作流 `wf.sch.diffpair-polarity`（`tools/workflows/sch_diffpair/`）；
- 数据：`pinmap.json`（8TR + `pinmaps/<project>.json`）、`passthrough.json`、`baseline.json`、`waivers.json`；
- 契约 `SCH-DIFF-01`（pending）。
