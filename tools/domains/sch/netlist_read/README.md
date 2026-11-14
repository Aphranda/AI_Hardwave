# 网表读取（STANDALONE）

把 Cadence PST 网表读成结构化 JSON 与 Markdown 摘要，并做结构检查。

## 用法

```bash
python tools/domains/sch/netlist_read/run.py \
  --netlist input/projects/TDR8TR/Schematic/allegro \
  --out out/sch/netlist-read/<run-id>/netlist.json \
  --summary out/sch/netlist-read/<run-id>/summary.md
```

`--netlist` 可以是目录（找其中的 `pstxnet.dat`）或 `pstxnet.dat` 本身。

退出码：`0` 成功（可含 WARN）/ `2` 输入缺失 / `3` 解析失败 / `4` 结构检查 ERROR。

## 输出 schema `sch.netlist.v1`

```
sources  : {netlist|parts|chip: {path, size, sha256}}
nets     : [{name, c_signal, nodes: [{refdes, pin, pin_name, path, sch_loc}]}]
parts    : [{refdes, primitive, section, c_path, p_path, prim_file, xy,
             sch_orient, sch_mirror, sch_bbox, value, jedec_type, pin_count}]
primitives: {name: {value, part_name, jedec_type, pins}}
```

摘要另给 `stats`、`largest_nets`、`checks`、`verdict`。

## 结构检查

| 检查 | 级别 | 含义 |
|---|---|---|
| NET-EMPTY | WARN | 网络没有任何节点 |
| NET-SINGLE-NODE | WARN | 单点网（悬空/测试点） |
| NET-DUP-NAME | ERROR | 网络名重复 |
| PART-DUP-REFDES | ERROR | 位号重复 |
| PART-NO-PRIMITIVE | ERROR | 元件没有器件定义 |
| NODE-UNKNOWN-REFDES | WARN | 节点引用未登记的位号 |

## 参考基线（2026-11-13）

`input/projects/TDR8TR/Schematic/allegro`：1343 网络 / 7142 节点 / 2385 元件 / 210 primitive，结论 WARN（19 个单点网）。
