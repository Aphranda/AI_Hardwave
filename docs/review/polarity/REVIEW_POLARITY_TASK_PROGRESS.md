# REVIEW / polarity 任务进度

Status: Active
Domain: review
Canonical: `docs/review/polarity/REVIEW_POLARITY_TASK_PROGRESS.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/polarity/README.md`
Last updated: 2026-11-14
## 当前 checkpoint

- 8TR：`pinmap_mismatch=6 / path_inverted=8 / port_crossings=6`，verdict=FAIL；
- Clock Card：`pinmap_mismatch=0 / crossed_pair_bridges=2（有意）`，verdict=WARN；
- pinmap：6 器件 datasheet 级 + SMP assembly 级。

## P-20261114-001：Clock Card pinmap 建立

- **任务**：P-M2-02
- **验证**：ADF4002（p.6）、LMK1D1204（p.6）、LMK01010（p.4）、MAX9172（p.6）、ADT1-1WT（p.2）逐一脚确认；复跑 `pinmap_mismatch=0`
- **结果**：PASS
- **证据**：`tools/domains/sch/diffpair/pinmaps/TDR_Core_Clock_Card.json`
