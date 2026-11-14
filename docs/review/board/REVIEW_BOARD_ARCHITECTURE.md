# REVIEW / board 架构

Status: Active
Domain: review
Canonical: `docs/review/board/REVIEW_BOARD_ARCHITECTURE.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/board/README.md`
Last updated: 2026-11-14

## 范围

原理图网表 vs 板级 IPC-D-356 的 pin/net 连接一致性；不含几何与约束。

## 流程

`brd_ipc`（`.brd` → IPC）→ `sch_audit`（网表 vs IPC）→ 差异 CSV。

## 判定

- `swap / split / nc` 为 0 视为连接性一致；
- `only_sch` / `only_brd` 属结构项（测试点、地脚），需逐类说明，不作为缺陷。

## 工具执行约定

- `ipc356_out.exe` 的日志写在**当前工作目录**；`brd_ipc` 强制 `cwd=<输出目录>`，日志随之落入 `out/sch/brd-ipc/<run>/ipc356_out.log`，不再污染仓库根；
- receipt 记录 `cwd`、`log` 路径与日志尾部，便于审计；
- 每次运行只读 `.brd`，不写 `input/`（2026-11-14 验证：运行后 `input/` 新增 0 个文件）。

## 限制

- 需要与原理图**同版本**的 `.brd`；版本不同会产出假差异（8TR 曾出现 32 处 swap 假象）；
- 不输出 PCB 结论。
