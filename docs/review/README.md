# REVIEW 审查域入口

Status: Active
Domain: review
Canonical: `docs/review/README.md`
Related: `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/REVIEW_TODO.md`, `docs/review/REVIEW_TASK_PROGRESS.md`, `docs/README.md`
Last updated: 2026-11-14

## 入口

| 文档 | 用途 |
|---|---|
| `REVIEW_ARCHITECTURE.md` | 范围、判据来源、开源/厂商实践对齐、PCB 占位、输出与 verdict 语义 |
| `REVIEW_TODO.md` | 任务状态（M1 已交付、M2 计划、M2.1 ERC 规则、M2.2 规则/层次、M3 阻塞、M4 PCB 占位） |
| `REVIEW_TASK_PROGRESS.md` | 执行证据日志（倒排 + `当前 checkpoint`） |
| `polarity/` | 子域：差分极性（已交付） |
| `board/` | 子域：图↔板一致性（已交付） |
| `versiondiff/` | 子域：版本审图（设计稿，待实现） |
| `pcb/` | 子域：PCB 审查（占位） |

## 复跑

```powershell
python tools/workflows/sch_diffpair/run.py --netlist <pstxnet.dat> --dsn <DSN>
python tools/workflows/sch_board_audit/run.py --brd <brd> --netlist <pstxnet.dat>
python tools/gates/run_all.py
```
