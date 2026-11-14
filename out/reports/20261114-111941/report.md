# 版本审图结论

本次变更以**局部修订**为主，但有芯片的外围拓扑相对同族显著偏离，建议人工复核。

- 核心改动：0
- 设计修订：4
- 统计显著：1
- 同族迁移：0

| 分级 | 芯片 | 变化类型 | 簇 |
|---|---|---|---|
| 设计修订 | U12 | 拓扑簇新增 | BYPASS|AC_COUPLE,BYPASS,FILTER_RC,SERIES_R |
| 设计修订 | U12 | 拓扑簇删除 | BYPASS|AC_COUPLE,BYPASS,SERIES_R |
| 设计修订 | U15 | 拓扑簇新增 | BYPASS|AC_COUPLE,BYPASS,FILTER_RC,SERIES_R |
| 设计修订 | U15 | 拓扑簇删除 | FILTER_RC|FILTER_RC,SERIES_R |
