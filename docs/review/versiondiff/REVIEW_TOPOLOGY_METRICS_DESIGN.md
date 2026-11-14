# REVIEW 拓扑特征与上层判定（设计稿）

Status: Draft
Domain: review
Canonical: `docs/review/versiondiff/REVIEW_TOPOLOGY_METRICS_DESIGN.md`
Related: `docs/review/versiondiff/REVIEW_VERSIONDIFF_ARCHITECTURE.md`, `docs/review/versiondiff/README.md`, `tools/domains/sch/review_topology/run.py`
Last updated: 2026-11-14

## 0. 为什么要“上层”方法

朴素对比（逐个元件/簇比对）有三个失效模式：

1. **重标号/换料噪声**：同一拓扑换了位号就被判成变化；
2. **规模噪声**：去耦从 20 颗变 21 颗，在“逐项比对”里是 1 条变更，但结构上没变；
3. **整体漂移不可见**：逐项比对只看“多/少”，看不出“连通结构变松/变紧”。

目标：把拓扑当成**对象**，用特征 + 分布 + 扩散过程判断“是否同类拓扑”，而不是“是否同一串元件”。

## 1. 描述层：图不变量（per chip / per cluster）

对每个核心芯片的外围子图 `G`（节点=引脚/无源/端子，边=网络），计算：

| 特征 | 说明 | 直觉 |
|---|---|---|
| `n_pins / n_parts / n_nets` | 规模 | 外围复杂度 |
| 度分布 `mean/var/skew` | 节点度统计 | 扇入扇出形态 |
| 聚类系数 `C` | 邻居互连密度 | 局部回路多少 |
| 拉普拉斯谱 `λ1..λk`、`λ2`（谱隙） | 连通性强弱 | 谱隙小 = 结构松散/存在割 |
| 谱能量 `Σλi²` | 全局连通强度 | 整体耦合度 |
| 簇规模分布 `mean/var/幂律指数` | 簇大小异质性 | 是“均匀小簇”还是“少数大簇” |
| 角色比例向量 | BYPASS/FILTER/SERIES/AC_COUPLE… 占比 | 电路构成 |
| 有效电阻 / 割 `conductance` | 端子间连通代价 | 供电/信号路径“宽窄” |

这些量对位号、命名不变，对**结构改变**敏感。

## 2. 统计层：同类性判定

### 2.1 单特征异常

对同一类（同 `primitive` 或同角色组合的芯片），在基线库上估计稳健分布：

```
z_i = (x_i − median) / (1.4826 · MAD)
```

|z| > 3 视为异常；基线样本 < 5 时退化为“与历史极值比较”，并标注 `low_sample`。

### 2.2 分布差异

版本间比较分布而非单点：

| 特征类型 | 距离 | 用途 |
|---|---|---|
| 簇规模分布 | KS 统计量 | 规模结构是否整体变化 |
| 谱（λ 序列） | Wasserstein-1 | 连通性是否整体迁移 |
| 角色比例 | Jensen-Shannon 散度 | 电路构成是否改变 |

判定：`distance > 基线 P99` → `TOPOLOGY_SHIFT`（WARN）；否则视为同类。

### 2.3 与元件级结论的关系

上层判定**不替代**元件级证据：`TOPOLOGY_SHIFT` 只说明“结构变了”，具体是哪颗元件仍由现有簇级 diff 提供定位。

## 3. 流动/涌现层：把拓扑当过程看

把簇图视作无向图，构造拉普拉斯 `L = D − A`：

- **扩散时间**：`trace(e^{−tL})` 的衰减速率 → 结构“混合快慢”；
- **混合时间**：随机游走从引脚到端子的期望步数；
- **有效电阻** `R_eff(pin, GND)`：供电/回流路径的“粗细”；
- **割 conductance**：把芯片与地/电源分开的最小割。

版本对比看**这些量的变化率**，而不是元件差异：

| 现象 | 流动层信号 |
|---|---|
| 去耦从 20 颗变 21 颗 | 有效电阻几乎不变（低异常） |
| 拆掉某电源脚唯一去耦 | 该脚 `R_eff` 显著上升、割变小（高异常） |
| 新增一颗芯片 | 出现新连通分量/新端子（核心改动） |
| 串联电阻改成 0Ω/短接 | 混合时间骤降（结构被短路） |

这正是“涌现”的含义：**局部元件的增删，只有在改变整体连通/输运性质时才算结构变化。**

## 4. 输出：`metrics.json`

```json
{
  "schema": "sch.review.topology-metrics.v1",
  "basis": "topology.json sha256",
  "chips": {
    "U12": {
      "primitive": "AD4080",
      "features": {"n_pins": 13, "n_parts": 31, "deg_mean": 2.1, "clustering": 0.08,
                    "lambda2": 0.41, "spectral_energy": 12.7, "cluster_size_var": 3.2,
                    "roles": {"BYPASS": 0.62, "FILTER_RC": 0.21}},
      "transport": {"r_eff_vdd": 0.42, "mix_time": 3.1, "conductance": 0.18},
      "anomaly": {"z_max": 1.2, "ks_p": 0.61, "shift": false}
    }
  },
  "baseline": {"n_samples": 2, "note": "8TR + Clock Card"}
}
```

## 5. 基线库与校准

- 基线：`out/sch/topology-baseline/<project>/<date>/topology.json`（已有 8TR 一份）；
- 校准：用“同版=self 0”“加 N 颗去耦=低异常”“拆端接=高异常”“加芯片=核心改动”四个案例拟合阈值；
- 阈值写入 `metrics-baseline.json`，版本化保存，漂移需解释。

### 5.0 决策确认（2026-11-14，已拍板）

| 议题 | 结论 |
|---|---|
| z 阈值 3σ | 接受，不再放宽 |
| 连接器 `J*` | 排除，不参与同族统计 |
| “删最后一颗去耦” | 维持 **WARN**（不升 FAIL） |

### 5.1 校准结果（2026-11-14）

| 参数 | 取值 | 依据 |
|---|---|---|
| 稳健 z | median / MAD | 抗离群 |
| MAD 下限 | 2%·|median| | 同族几乎相同时防分母趋零（修正前假异常 27→5） |
| z 阈值 | 3.0 | 正态双侧约 0.3%；实测 8TR 同族命中 4.8%（含真实差异，见下） |
| KS 阈值 | 0.5 | 同族分布中位偏移超过一半即判组级迁移 |
| 最小样本 | 4 | 少于此标 `low_sample`，不判 |
| 排除类 | `J*` | 连接器为直通件，拓扑随接线变化 |

实测命中（8TR，105 颗可判）：`DS3/U54/U82/U83/U85` 共 5 颗，其中 U82/U83 已归因为设计差异（簇构成不同），
DS3 样本极少应忽略。这说明 3σ 在异构电路里**仍会命中真实差异**，属“提示人工看”而非“判错”。

## 6. 验证计划（可复跑）

| 案例 | 期望 |
|---|---|
| 同版自比 | 所有 z≈0，`shift=false` |
| 加 1 颗并联去耦 | `cluster_size` 微变，`R_eff` 不变 → 低异常 |
| 删唯一去耦 | 该脚 `R_eff`↑、`conductance`↓ → 高异常 |
| 新增芯片 | 新连通分量 → 核心改动 |
| 串阻短接 | `mix_time`↓ → 结构变化 |

## 6.1 实测结果（2026-11-14，8TR 真实网表变异）

| 案例 | 观测 | 判定 |
|---|---|---|
| 同版自比 | `core_change=0 / design_revision=0 / upper_shift=0` | 无变化 |
| 并联加一颗去耦 | λ2、R_eff、mix 均不变；簇数不变 | 低异常（INFO，噪声被压住） |
| 删“最后一颗”去耦（T1 的 C989） | T1 簇数 2→1、n_parts 4→3 | 检出（WARN，簇消失） |
| 短接串阻（U12 信号网） | λ2 0.1347→0.1446、mix 7.42→6.92；簇级 4 条修订；统计层 upper_shift=1 | 检出（结构级） |
| 新增芯片（U900/C901） | 芯片数 228→229 | 核心改动 |
| 同族异常（U82/U83/U85） | 簇构成不同（SERIES_R / FILTER_RC / 缺 PULLUP） | 设计差异，非抽取偏差 |

结论：**结构层（簇/骨架）不漏；统计层只在同族内显著时报警**（短接仅 +7%，未达 3σ，属诚实保守）。

## 7. 风险与限制

1. 小图（<10 节点）谱估计不稳定 → 用正则化/多特征联合，并标注 `small_graph`；
2. 基线样本少（当前 2 个设计）→ 阈值暂用极值+经验规则，后续积累再切分布；
3. 元件值缺失（无 `VALUE`）→ 只做结构，不做电气参数；
4. 树/簇表示有损（共享元件归属）→ 流动层用“全子图”，不依赖树。

## 8. 实现与复跑

| 脚本 | 作用 |
|---|---|
| `tools/domains/sch/review_topology/run.py` | 拓扑抽取（基础件 topology.json） |
| `tools/domains/sch/review_topology/metrics.py` | 图不变量 + 输运指标（metrics.json） |
| `tools/domains/sch/review_topology/stats.py` | 同族基线 / 异常打分 / 版间配对（--build / --pair） |
| `tools/domains/sch/review_topology/distances.py` | KS / Wasserstein-1 / Jensen-Shannon |
| `tools/domains/sch/review_topology/render.py` | 簇的树/泳道 SVG |

命令：

`powershell
# 1) 基础件
python tools/workflows/sch_review_topology/run.py --netlist <pstxnet.dat>
# 2) 指标
python tools/domains/sch/review_topology/metrics.py --topology <topology.json> --netlist <pstxnet.dat> --out <dir>
# 3) 同族基线（一次）
python tools/domains/sch/review_topology/stats.py --build --metrics A.json --metrics B.json --out baseline.json
# 4) 版间双层判定
python tools/workflows/sch_review_diff/run.py --old-topology A.json --new-topology B.json   --metrics-old A-metrics.json --metrics-new B-metrics.json --stats-baseline baseline.json
`

判据：结构层看 `core_change/design_revision`；统计层看 `upper_shift`（同族 |z|>3）与 `group_shift`（KS>0.5）。
