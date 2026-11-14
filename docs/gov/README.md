# gov 域入口

Status: Active
Domain: gov
Canonical: `docs/gov/README.md`
Related: `docs/gov/GOV_ARCHITECTURE.md`, `docs/gov/GOV_TODO.md`, `docs/CONTRACTS_REGISTRY.md`
Last updated: 2026-11-13

本目录是治理域（文档体系、契约、工具治理、门禁、交接）的入口。

## 先读顺序

1. [GOV_ARCHITECTURE](GOV_ARCHITECTURE.md) —— 边界、owner、不变量、失败与恢复、验证映射
2. [GOV_TODO](GOV_TODO.md) —— 里程碑与任务状态
3. [GOV_TASK_PROGRESS](GOV_TASK_PROGRESS.md) —— 执行证据（只追加）
4. [GOV_HANDOFF_PLAYBOOK](GOV_HANDOFF_PLAYBOOK.md) —— 接手路线与已知坑

## 相关入口

- 契约登记：[CONTRACTS_REGISTRY](../CONTRACTS_REGISTRY.md)
- 总索引：[docs/README](../README.md)
- 门禁：`tools/gates/run_all.py`（doc-gate + tool-gate + 用例）
- 工具登记：`tools/tool_registry.json`、`tools/tool_workflow_triage.json`

## 本域不负责

- 原理图/PCB 技术语义（见 [sch 域](../sch/README.md)）
- 工程判断（阻抗、叠层、EMC、成本）
