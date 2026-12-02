# INPUT 任务进度

Status: Active
Domain: input
Canonical: `docs/input/INPUT_TASK_PROGRESS.md`
Related: `docs/input/INPUT_TODO.md`, `docs/input/INPUT_ASSETS_ARCHITECTURE.md`, `out/input/`
Last updated: 2026-12-02

## 文档接口

只追加的执行证据日志；不冻结契约、不替代 TODO 状态、不改写旧失败。
条目 `### INPUT-YYYYMMDD-NNN：标题`，按日期倒排（新的在上）。

## 当前 checkpoint

输入域文档与盘点工具已恢复（本工作区此前缺 `docs/input/**` 与 `tools/domains/input/inventory/run.py`）。
设计口径基线（`input/libs`、`input/projects`）需在挂载 `input/` 后补跑；外部评审输入已完成一次只读盘点。

## 记录

### INPUT-20261202-001：外部评审输入盘点（MTS-500 + RULES）

- **任务**：INPUT-M1-02
- **变更/提交**：恢复 `tools/domains/input/inventory/run.py`（registry 已登记、文件此前缺失）；`handoff_evidence` 指向本次 run
- **构建/验证**：`--root MTS-500 --root RULES --hash` → 366 文件 / 22,170,515 B（MTS-500 8 文件 / 5.98 MB；RULES 358 文件 / 16.2 MB）；单测 `test_input_inventory` 3/3
- **结果**：PASS
- **证据**：`out/input/inventory/20261202-01/{inventory.json, summary.md}`
- **失败/回退**：无
- **下一步**：挂载 `input/` 后跑设计口径基线（INPUT-M1-01）

### INPUT-20261113-005：4T4R 谱系判定与按项目分层

- **任务**：INPUT-M2-01 / INPUT-M2-02
- **变更/提交**：输入按 `libs/` + `projects/TDR8TR/` 分层；`INPUT_PROJECTS_REGISTRY.md` 改 Active；契约 `INPUT-READ-01` 增锁文件例外
- **构建/验证**：网表回归 `equal=True`；盘点指纹一致（`out/input/inventory/20261113-06/07`）
- **结果**：PASS
- **证据**：`out/input/inventory/20261113-07/`、`out/sch/netlist-wf/20261113-214432/`
- **失败/回退**：迁移后指纹漂移一度被误判为“输入被改”，根因是 `*.DSNlck`，已排除锁文件
- **下一步**：库索引口径（INPUT-M2-01）

### INPUT-20261113-001：输入统一到 `input/`

- **任务**：INPUT-M1-01
- **变更/提交**：`HardwareLibs/`、`Schematic/` 移入 `input/`；12 个文本引用改路径；新增 `INPUT_PROJECTS_REGISTRY.md`
- **构建/验证**：迁移前后盘点指纹一致；`run_all.py` 全绿
- **结果**：PASS
- **证据**：`out/input/inventory/20261113-03/`
- **失败/回退**：首轮替换漏掉裸写 `Schematic`，补一次修正
- **下一步**：确认 4T4R 归属
