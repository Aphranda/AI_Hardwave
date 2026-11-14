# 勘误：横板差分极性报告（20261113）旧 IPC 日期

Status: Draft
Domain: review
Canonical: `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113_ERRATA.md`
Related: `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113.pdf`, `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113_r2.pdf`, `out/review-audit/20261114-01/review.md`
Last updated: 2026-11-14

## 勘误内容

原报告（`AI_Hardwave_差分极性检查报告_横板_20261113.html/.pdf`，2026-11-13 生成）的前提表写：

> `tdr_8tr_probe_unit.ipc（旧）` | `2026-02-12` | 最旧，导致 32 处 swap 假象

**更正**：产生 32 处 `swap` 的审计所用旧 IPC 是
`input/projects/TDR8TR/Schematic/allegro/tdr_8tr_probe_unit.ipc`，其 IPC 内部生成时间为
**2026-01-30 16:19:19**（见 `out/sch/analysis/20261113-01/report.md:5,10`）。
`GERBER/`、`CAM/` 下的同名副本为 2026-02-12，未被审计使用，不应作为旧 IPC 的日期口径。

## 修正版

- `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113_r2.html`（仅替换日期字符串）
- `out/reports/AI_Hardwave_差分极性检查报告_横板_20261113_r2.pdf`（Edge headless 导出；12 页，MediaBox 841.92×594.96）

## 证据保留

原 `.html/.pdf` 不改写、不删除，作为 2026-11-13 的历史证据保留；本勘误与 r2 版本为该错误的更正记录。

## 同一口径的其他历史出处

- `out/gov/overview/20261113-01/OVERVIEW.md:26,33` 的“板/IPC 为 2026-02-12”同属旧口径，原文保留不改（证据只追加），以本勘误为准。
- `docs/input/INPUT_PROJECTS_REGISTRY.md` 已改为 `allegro/tdr_8tr_probe_unit.ipc` = 2026-01-30，并注明 `GERBER/`、`CAM/` 副本 2026-02-12 未参与审计。

