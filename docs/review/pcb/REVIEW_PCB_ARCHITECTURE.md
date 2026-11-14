# REVIEW / pcb 架构

Status: Draft
Domain: review
Canonical: `docs/review/pcb/REVIEW_PCB_ARCHITECTURE.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/pcb/README.md`
Last updated: 2026-11-14

## 范围（计划）

约束规则（线宽/间距/阻抗/等长）、参考平面与回流、PLL 环路禁孔、RF 走线要求。

## 边界

- 需要 `.brd` + Constraint/DRC 导出；产物落 `out/pcb/`；
- 不输出 PCB 结论直到工具链打通，避免与原理图审查混淆。

## 已知规则（待接入）

1. PLL 锁相环路（电荷泵/环路滤波/VCXO 控制线）**不打孔**；
2. RF 差分对允许“为走线顺畅”的有意 P/N 交叉，但需在原理图加注；
3. 等长/间距/阻抗属 PCB 侧，原理图审查不判。
