# REVIEW / 版本审图（子域）

Status: Active
Domain: review
Canonical: `docs/review/versiondiff/README.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`
Last updated: 2026-11-14

## 文档地图

| 文档 | 内容 |
|---|---|
| `REVIEW_VERSIONDIFF_ARCHITECTURE.md` | 语义与流程：基础件、四层模型、簇/角色、分级、verdict |
| `REVIEW_TOPOLOGY_METRICS_DESIGN.md` | 上层判定：图不变量、同族统计、分布距离、流动指标 |
| `REVIEW_VERSIONDIFF_TODO.md` | 任务与状态 |
| `REVIEW_VERSIONDIFF_TASK_PROGRESS.md` | 执行证据 |

## 范围

对比两次网表的**核心器件周边拓扑**，归纳为「核心改动」与「设计修订」。设计稿：
[REVIEW_VERSIONDIFF_ARCHITECTURE.md](REVIEW_VERSIONDIFF_ARCHITECTURE.md)。

## 关键约定

- 器件只是拓扑载体，refdes/网名只是标签；签名不含 refdes；
- 先位号重映射、后 diff；歧义不猜；
- 骨架变 = 核心改动，骨架不变 = 设计修订。

## 状态

设计稿 Draft（决策 1–16 已定，4/17/18 待定）；工作流 `wf.sch.review-diff` 未实现（`REVIEW-M2-02`）。
