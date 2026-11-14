# REVIEW / versiondiff 待办

Status: Draft
Domain: review
Canonical: `docs/review/versiondiff/REVIEW_VERSIONDIFF_TODO.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/versiondiff/README.md`
Last updated: 2026-11-14

| ID | 任务 | 状态 | 说明 |
|---|---|---|---|
| V-M1-01 | 语义定稿（分层/角色/签名/分级） | DONE | `REVIEW_VERSIONDIFF_ARCHITECTURE.md` |
| V-M2-01 | 拓扑抽取与角色识别（3 跳） | DONE | `wf.sch.review-topology` |
| V-M2-02 | 位号重映射 | DONE | 按芯片签名配对，唯一匹配记 RENUMBERED_PART，歧义不猜 |
| V-M2-03 | 签名规范化与对比 | DONE | `wf.sch.review-diff`（簇级） |
| V-M2-04 | 分级与报告分节 | DONE | `severity` + `report.html/pdf` |
| V-M2-05 | 上层判定接入工作流 | DONE | `stats.py` → receipt `upper_shift` / `report.pdf` |
| V-M2-06 | GUI 第四页签（版本审图） | DONE | `tools/gui/tabs/versiondiff/`（自检 4 页签通过） |
