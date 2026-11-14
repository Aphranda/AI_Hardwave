# REVIEW / versiondiff 架构

Status: Active
Domain: review
Canonical: `docs/review/versiondiff/REVIEW_VERSIONDIFF_ARCHITECTURE.md`
Related: `docs/review/versiondiff/README.md`, `docs/review/versiondiff/REVIEW_TOPOLOGY_METRICS_DESIGN.md`, `docs/review/versiondiff/REVIEW_VERSIONDIFF_TODO.md`
Last updated: 2026-11-14

## 1. 定位与边界

版本审图回答：**这份原理图相对上一版，拓扑变了什么，属于方案级改动还是局部修订。**

- 不判“改得对不对”，只判“变了什么、属于哪一级”；
- 只看无源（R/C/L/FB）构成的局部拓扑（≤3 跳），有源器件在引脚处截断；
- 看不到阻值/容值（`pstchip` 无 `VALUE`）、图形、注释、DNP；
- 不替代 ERC/DRC，不含 PCB 变化；
- **只提供建议与证据，不承担生成侧门禁/验收**：是否放行归生成侧或治理，避免同一检查项两个 owner。

## 2. 基础件：`topology.json`

版本审图的**基础件**，一次生成、多次对比：

| 阶段 | 产物 |
|---|---|
| 生成 | `wf.sch.review-topology` → `out/sch/review-topology/<run>/topology/topology.json` |
| 归档 | `out/sch/topology-baseline/<project>/<date>/topology.json`（与网表指纹同记） |
| 对比 | `wf.sch.review-diff --old-topology A --new-topology B`（不重新解析网表） |

## 3. 四层模型

| 层 | 对象 | 作用 |
|---|---|---|
| L0 连接 | `(refdes, pin) → net` | 唯一稳定事实；网名只是标签 |
| L1 器件 | 核心（`U/J/T/Y/X/D` + 电源）与无源（`R/C/L/FB`） | 分两类处理 |
| L2 拓扑 | 每核心引脚的局部子图 | 归一成**角色**与**连通簇** |
| L3 骨架 | 核心集合 + 核心↔核心链路 + 电源树 | 判“是否核心改动”的唯一依据 |

## 4. 拓扑簇与角色

**簇** = 通过共享非地网络连通在一起的一组无源元件（并查集）。簇字段：
`id / primary / roles / members / pins / nets`。

| 角色 | 形态 | 设计意图 |
|---|---|---|
| `BYPASS` / `BYPASS_RAIL` | 电源/参考脚 — C — GND / 另一轨 | 去耦 |
| `FILTER_RC` / `FILTER_LC` | 引脚 — R/L — C — GND | 滤波 |
| `SERIES_R` / `SERIES_L` | 引脚 — R/L — 另一器件脚 | 匹配/端接 |
| `DIFF_TERM` | P — R — N | 差分端接 |
| `AC_COUPLE` | 引脚 — C — 同名对端 | 交流耦合 |
| `PULLUP` / `PULLDOWN` | 引脚 — R — 电源/GND | 偏置 |
| `OPEN` | 未落地的单端连接 | 悬空/测试点 |

## 5. 签名与不变性

- 节点只保留 **类别 + 器件类型 + 度数**，**丢弃 refdes 与网名**；
- 并联用多重集（数量有意义）；
- 签名 `S(pin)` 可直接判等 → 重新标号/批量改名不产生差异；
- 簇级签名 = `primary + roles`，规模变化单列。

## 6. 流水线

```
s1 校验 → s2 位号重映射（签名 / SCH_LOC / 歧义不猜）
        → s3 拓扑抽取（簇 + 角色 + 签名）
        → s4 对比分级（骨架 → 核心改动；簇 → 设计修订）
        → s5 输出（diff.json / diff.md / report.html / receipt.json）
```

工作流：`wf.sch.review-topology`（3 步）、`wf.sch.review-diff`（4 步，可复用基础件）。

## 7. 变更分级

| 分级 | 判据 |
|---|---|
| **核心改动 `CORE_CHANGE`** | 核心器件集合变化、核心↔核心链路增删、电源树边增删 |
| **设计修订 `DESIGN_REVISION`** | 骨架不变，仅簇增删/规模变化/角色变化 |

新增或删除一颗芯片一律 `CORE_CHANGE`；原有芯片自带去耦增删属 `DESIGN_REVISION`。

## 8. 上层判定（统计与流动）

元件级 diff 只回答“变了什么”，**是否同类**由上层层判定回答，详见
[REVIEW_TOPOLOGY_METRICS_DESIGN.md](REVIEW_TOPOLOGY_METRICS_DESIGN.md)：

- 图不变量（度分布、聚类系数、拉普拉斯谱/谱隙、连通分量、簇规模）；
- 同族稳健 z-score（median/MAD，z=3，`J*` 排除）；
- 分布距离（KS / Wasserstein-1 / JS，KS>0.5 判组级迁移）；
- 流动层（有效电阻、混合时间、conductance）。

结论以 `upper_shift`（单芯片显著）与 `group_shift`（同族迁移）进入 receipt 与报告。

## 9. verdict 与输出

| verdict | 触发 |
|---|---|
| FAIL | 拓扑抽取失败，或受保护角色（端接/耦合）消失 |
| WARN | 核心改动、角色重排、偏置变化、“删最后一颗去耦”（已确认维持 WARN） |
| PASS | 仅 INFO（去耦数量、普通增删、改名） |

`out/sch/review-diff/<run-id>/`（**只追加**）：`diff.json`、`diff.md`、`upper.json`、`receipt.json`，以及两侧基础件快照 `old/`、`new/`；
报告渲染产物落 `out/reports/<run-id>/`（`report.html`、`report.md`、`report.pdf`），避免覆盖 run 目录内的既有证据。

## 10. 决策与限制

**已定**：拓扑对比为核心；签名去 refdes；先重映射后 diff；骨架分级；无源只做摘要；
z=3σ；`J*` 排除；删最后一颗维持 WARN。

**限制**：无 `VALUE`（换值不可见）；并联不判“删哪一颗”；三事同发（重标号+改名+换料）需人工确认；
基础件 schema 升级需保留一周期兼容。
