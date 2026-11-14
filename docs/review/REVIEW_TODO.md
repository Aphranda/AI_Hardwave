# REVIEW 待办（框架级）

Status: Active
Domain: review
Canonical: `docs/review/REVIEW_TODO.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TASK_PROGRESS.md`, `docs/review/README.md`
Last updated: 2026-11-14

## 本文件只记“框架标准”待办

工程任务进各子域 `REVIEW_<SUB>_TODO.md`；本文件只记影响**全域语义/接口**的事项。

| ID | 框架事项 | 状态 | 说明 |
|---|---|---|---|
| F-01 | 子域三件套模板化（范围/输入/输出/verdict 映射四段） | DOING | 现有 5 子域已具备，缺统一模板段落 |
| F-02 | verdict 映射总表（各子域 → FAIL/WARN/PASS） | TODO | 防止同名异义 |
| F-03 | 输出契约统一（findings/diff/receipt 字段与 schema 版本） | TODO | 现为各子域自行约定 |
| F-04 | `SCH-DIFF-01` 复核并升 `active` | PENDING | 缺独立复核签字 |
| F-05 | ERC 归属与去重（避免 polar. 与 erc/ 重复报同一问题） | TODO | 需定义“问题指纹” |
| F-06 | 外发报告规范（脱敏、范围声明、签字页） | DOING | Clock Card 外发版为首例 |
| F-07 | 跨子域联合报告（polarity + versiondiff）编排约定 | TODO | 暂不实现 |
| F-08 | PCB 子域接入条件（数据/工具/证据） | 占位 | 见 `pcb/` |

## 子域任务入口

| 子域 | TODO |
|---|---|
| polarity | [`polarity/REVIEW_POLARITY_TODO.md`](polarity/REVIEW_POLARITY_TODO.md) |
| board | [`board/REVIEW_BOARD_TODO.md`](board/REVIEW_BOARD_TODO.md) |
| versiondiff | [`versiondiff/REVIEW_VERSIONDIFF_TODO.md`](versiondiff/REVIEW_VERSIONDIFF_TODO.md) |
| erc | [`erc/REVIEW_ERC_TODO.md`](erc/REVIEW_ERC_TODO.md) |
| pcb | [`pcb/REVIEW_PCB_TODO.md`](pcb/REVIEW_PCB_TODO.md) |
