# REVIEW / versiondiff 任务进度

Status: Draft
Domain: review
Canonical: `docs/review/versiondiff/REVIEW_VERSIONDIFF_TASK_PROGRESS.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/versiondiff/README.md`
Last updated: 2026-11-14
## 当前 checkpoint

- 语义设计稿完成（四层抽象、五步流水线、16 条决策）；
- 未写代码，工作流未实现。

### V-20261114-009：报告渲染改落 out/reports（证据不再被覆盖）

- **任务**：治理整改（审计项 FAIL：证据被覆盖）
- **变更**：`review-diff/report.py` 默认输出到 `out/reports/<run-id>/`；`--out` 可覆盖；GUI 页签同步读取新路径；
  `.gitignore` 增加 `!out/reports/**/*.pdf`
- **验证**：对既有 run `20261114-111941` 重渲染 → 产物出现在 `out/reports/20261114-111941/`，run 目录未新增文件
- **结果**：PASS
- **证据**：`out/reports/20261114-111941/report.{html,md}`

### V-20261114-008：GUI 第四页签（V-M2-06）

- **任务**：V-M2-06
- **实现**：`tools/gui/tabs/versiondiff/{tab.json,page.py}`：选两版 topology.json，可选 metrics ×2 + 基线；
  跑 `wf.sch.review-diff`（4 步进度），结束自动调 `report.py` 生成 `report.html`
- **验证**：`python tools/gui/app.py --self-check --light` → 4 个页签、`ok=true`
- **证据**：`out/gui_verify/`（自检产物）

### V-20261114-007：位号重映射（V-M2-02）

- **任务**：V-M2-02
- **实现**：`wf.sch.review-diff` 增加 `chip_signature` + `remap`：两侧单边芯片按
  `primitive + 每簇(主角色, 角色集, 成员数)` 配对；唯一匹配记 `RENUMBERED_PART`（INFO），
  多候选记 `AMBIGUOUS_PART`（WARN），不自动猜
- **验证**：夹具 `U1→U10` 改名（拓扑不变）→ `RENUMBERED_PART U1→U10`，
  `core_change=0 / design_revision=0`（不再误报“删一颗+加一颗”）
- **证据**：`out/sch/review-diff/20261114-112605/diff.json`

### V-20261114-006：双层判定报告 + 决策确认

- **任务**：V-M2-05（接入报告）
- **决策**：z=3σ 接受；`J*` 排除；删最后一颗维持 WARN（已写入设计稿 §5.0）
- **新增**：`tools/workflows/sch_review_diff/report.py` 生成 `report.html` / `report.md`（A4 横板两页：结构层 + 统计层/分布迁移）
- **验证**：短接串阻案例 → 结构层 4 条修订、统计层 1 条显著；`report.pdf` 2 页
- **证据**：`out/sch/review-diff/20261114-111941/report.pdf`

### V-20261114-005：分布距离 + 阈值校准

- **任务**：V-M2-04（校准）
- **新增**：`distances.py`（KS / Wasserstein-1 / JS），接入 `stats.py --pair` 输出 `group_shift`
- **校准**：`metrics-baseline.json` 固定 z=3、KS=0.5、MAD 下限 2%、min_group=4、排除 `J*`
- **实测**：8TR 可判 105 颗，命中 5 颗（4.8%），其中 U82/U83 已归因为真实设计差异
- **证据**：`out/sch/topology-stats/metrics-baseline.json`

### V-20261114-004：同族异常归因 + 版间配对 + 上层判定接入

- **任务**：V-M2-04（校准）/ V-M2-05（接入）
- **归因**：TPS7A9401 同族 6 颗中，U82（4 簇/42 件，含 SERIES_R）、U83（4 簇/38 件，含 FILTER_RC）与 U84/U86/U87（4 簇/~19 件，含 PULLUP）、U85（3 簇/19 件，无 PULLUP）**结构确实不同** → 属设计差异，非抽取偏差
- **新增**：`stats.py --pair`（版间配对，同族 MAD 归一）；`wf.sch.review-diff` 增 `--metrics-old/--metrics-new/--stats-baseline`，receipt 输出 `upper_shift/upper_changed`
- **验证（短接串阻案例）**：`design_revision=4 / upper_changed=2 / upper_shift=1` —— 簇级 diff 抓结构，统计层只标显著者
- **证据**：`out/sch/review-diff/20261114-111810/receipt.json`、`out/sch/topology-stats/paired-shortR.json`

### V-20261114-003：同族统计层（MAD 下限 + 连接器排除）

- **任务**：V-M2-03 / V-M2-04
- **方法**：按 primitive 分组建稳健基线（8TR 228 + Clock 76 芯片 → 77 组），组内 MAD z-score
- **修正**：① 全局分布被规模/类别主导 → 改同族；② MAD 加下限（2% 中位数）避免“假异常”；③ 连接器（J*）作为直通件排除
- **结果**：scored=105 / shift=5 / low_sample=30；异常：DS3、U54、U82、U83、U85
- **待判**：U82/U83（TPS7A9401）energy_per_part 偏高、U85 
_components 偏低——需簇级对照判断“设计差异 vs 抽取偏差”
- **证据**：`out/sch/topology-stats/{baseline-groups.json,scored-8TR.json}`

### V-20261114-002：真实网表变异实验（能力边界）

- **任务**：V-M2-03（前置验证）
- **方法**：对 8TR 网表做 4 类定向变异，重跑 topology + metrics，比较 U12 指标
- **结果**：
  - 加去耦 / 拆一颗（并联冗余仍在）：λ2 0.1347、R_eff 1.333、mix 7.422 **均不变** → 噪声被压住（符合预期）
  - 短接 U12 信号网串阻：λ2 0.1347→0.1446，mix 7.422→6.915 → **结构性变化被检出**
  - 新增芯片：芯片数 228→229（核心改动）
- **边界**：单个冗余去耦增删、元件值变化（无 VALUE）不可见；“删到最后一颗”需专门案例
- **证据**：`out/sch/topology-mutants2/summary.json`

## V-20261114-001：版本审图架构归纳

- **任务**：V-M1-01
- **内容**：合并早前零散讨论，形成 L0–L3 模型与 s1–s5 流水线；明确“拓扑对比”为核心
- **结果**：PASS（设计稿）
- **证据**：`REVIEW_VERSIONDIFF_ARCHITECTURE.md`
