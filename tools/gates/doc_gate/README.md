# 文档门禁（STANDALONE，只读）

检查 `docs/` 的元数据、命名、索引覆盖与相对链接。

## 用法

```bash
python tools/gates/doc_gate/check_docs.py [--repo <仓库根>] [--json]
```

退出码：`0` 通过（可含 WARN）/ `1` 有 FAIL / `2` 环境错误。

## 检查项

| code | 判据 |
|---|---|
| METADATA-TITLE | 文档有一级标题 |
| METADATA-ORDER | 标题后 7 行内出现 `Status/Domain/Canonical/Related/Last updated`，顺序固定 |
| METADATA-STATUS | Status ∈ {Draft, Active, Frozen, Deprecated} |
| METADATA-CANONICAL | `Canonical` 等于文档自身仓库相对路径 |
| METADATA-DATE | `Last updated` 为合法 `YYYY-MM-DD` |
| NAMING-FORM | 文件名匹配 `<DOMAIN>_<SUBJECT>_<TYPE>.md` 或 `<DOMAIN>_<TYPE>.md` |
| NAMING-TYPE | TYPE 在白名单 |
| NAMING-DIR | 域目录与 DOMAIN 前缀一致（WARN） |
| INDEX-COVERAGE | 文档出现在 `docs/README.md` |
| LINK-BROKEN | 相对链接目标存在 |

## 设计约束

- 只读，不修改任何文件；
- 零第三方依赖，离线可跑；
- 不 import 被检查的工具，不执行被检查内容；
- 全量 <1 s（超过 10 s 直接判 FAIL，因为会被绕过）；
- 自身有正反用例：`tools/tests/test_doc_gate.py`（6 条）。

## 已知限制

- 元数据只认标题后前 7 行，前置长免责声明会挤掉字段；
- 链接只校验本地相对路径，不校验锚点是否存在；
- `AGENTS.md` 在 `docs/` 之外，当前不纳入扫描（如需纳入，扩大 `collect_docs` 并同步索引）。
