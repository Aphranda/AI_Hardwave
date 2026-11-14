# REVIEW / erc 架构

Status: Draft
Domain: review
Canonical: `docs/review/erc/REVIEW_ERC_ARCHITECTURE.md`
Related: `docs/review/README.md`, `docs/review/REVIEW_ARCHITECTURE.md`, `docs/review/erc/README.md`
Last updated: 2026-11-14

## 判据来源

对齐 KiCad ERC 的违规分类，规则只报“与规范不符”，不判设计意图。

## 规则集

| 规则 | 判据 |
|---|---|
| 单点网 | 网络仅 1 个节点；按 `pstchip.use` 分 POWER/信号/NC |
| 电源未驱动 | 电源类别网络无源端 |
| 一网多名 | 同一网多命名 |
| 层次标签 | 端口/父网/子网三方不一致 |
| 总线冲突 | 总线成员命名冲突 |
| 引脚类型 | 需方向语义（阻塞） |
| 网络类 | 差分/阻抗类不一致 |

## 输出

与其它子域一致：`findings.json` + `report.md` + `receipt.json`，进入域级报告。
