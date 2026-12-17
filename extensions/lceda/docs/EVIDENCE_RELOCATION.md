# 证据位置说明（EVIDENCE RELOCATION）

> 证据归档跟进（2026-12-17）：为保持扩展目录官方格式精简，原 `extensions/lceda/docs/evidence/`（147 文件）已**全量内部留档并从工作树删除**。
> 本目录内已验收文档（ACCEPTANCE_REPORT / FEASIBILITY_MATRIX / RECTIFICATION_REPORT / DECISION_GATE / INSTALL_GUIDE / MARKETPLACE_LISTING / CHANGELOG / INDEPENDENT_EVALUATION 等）正文保持原样，其历史 `evidence/…` 相对引用按本说明解析。

## 证据现位置

| 内容 | 位置 |
|---|---|
| **全量原始留档（147 文件，含未脱敏原始版）** | 内部证据留档（不随仓库分发，含逐文件 SHA256 哈希清单） |
| **公开精选验收证据（10 acceptance + 10 截图，已脱敏）** | 整合仓库 `docs/final/extension/evidence/`（`INDEX.md` 含 provenance/脱敏说明/逐文件 SHA256） |
| 独立验收权威记录 | `<ACCEPTANCE_DIR>`（内部验收资产，不随仓库分发，只读） |

## 引用解析对照

| 文档中的历史引用 | 解析到 |
|---|---|
| `evidence/acceptance/NN-*.json`（判定 JSON） | 公开精选 `docs/final/extension/evidence/acceptance/`（01/02/03/04/04b/05/06/07/08/12，已脱敏）；其余（09/10/11）与全量在内部留档 acceptance/ |
| `evidence/acceptance/raw/*.api.json`（原始 API 输出） | 内部留档 acceptance/raw/ |
| `evidence/api/*.json`（CLI 签名） | 内部留档 api/ |
| `evidence/screenshots/*.png`（60 张） | 关键 10 张在公开精选 `docs/final/extension/evidence/screenshots/`；全量 60 张在内部留档 screenshots/ |
| `evidence/consistency-result.{json,md}`、`regression-p0*.json`、`probe*.json` 等 | 内部证据留档 |
| `evidence/companion-selftest.json`（原型本机记录） | 未迁入整合仓库（来源工作树只读保留） |

## 脱敏说明

- 公开精选 acceptance JSON 的 `meta.projectPath` 已脱敏：原本机绝对路径前缀 → 相对 fixture 标识 `tmp-eprj3-ext/projects/…`（8 处；仅路径字段，verdict/断言/哈希数据不变）。
- 原始未脱敏版以内部留档为准；删除工作树证据目录前已确认留档哈希一致（147/147）。
- 详见 `MIGRATION_NOTES.md` §7 与 `docs/final/extension/evidence/INDEX.md`。