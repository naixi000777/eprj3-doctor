# 可靠性核心整合后的 Windows 层兼容说明

> **状态：** 本页是 CC1 历史兼容说明，不是 v0.2.0 或 v0.2.1 的独立验证报告；旧记录所称「批准核心/独立验收」不是对后续版本的独立重验，旧 CC1 Windows 包为脏构建、未签名、已发现缺陷。**当前源码是尚未发布的 v0.2.1 开发候选（unsigned prerelease 草案，签名不列为目标）**，无 v0.2.1 tag/Release/已上传附件或最终全量通过声明，现行状态见[发布与证据状态](../../RELEASE_STATUS.md)与[候选草案](../../RELEASE_NOTES.md)。历史 **v0.2.0** 已作为 unsigned Pre-release 发布：发布 ZIP 20,265,911 B，SHA256 `c6a18232…beef6`，历史洁净重建版本资源0.2.0.0/0.2.0、包内1230哈希/清单通过，但当时两 EXE 仍 NotSigned、未做独立干净 Windows VM 最终验收，离线/证据预检867/865/2 skip PASS 仅属 v0.2.0 历史（见 [v0.2.0 历史说明](../../release/V0.2.0_RELEASE_NOTES.md)）。真实 EDA 客户端 v0.3.2 未复验、v0.2.0/v0.2.1 模型未重测、REAL 最终 JSON 待产出、FIX40 视频简介未改；旧 easyeda 示例已由 v0.2.1 当前候选删除并新增明确 MIT 派生 `mit-example`，其他历史派生夹具许可边界未全部确认、历史旗舰 PNG 未清偿；不称全部/独立验收完成。

历史记录称第三轮内部核心补丁 SHA256 `6a6eb972…` 合入旧整合树、还原 src tree `abccf6ce…`；统一候选 `competition-candidate-1` 曾作为旧 Pre-release `competition-rc1` 发布。这些都是冻结历史信息，不表示当前 main 已验收。

## 基线 v2 与完整锚

- 基线新增 v2 schema（`eprj3-doctor.baseline/v2`）与 `full_semantic_sha256`
  （覆盖有效采购身份 `effective_identity` / `pcb_uuid`）；legacy `semantic_sha256` 保持兼容。
- 规格绑定 `baseline.full_sha256` 作为**独立外部锚**，抗合法基线替换。
- 新建 / 自动生成规格携带完整锚；手动锁定不丢完整锚；**载入已有受信任规格不重写其外部锚**；
  **旧规格不静默升级**为信任错误基线；临时草稿不污染正式规格；取消编辑保持原 null；外层校验无副作用。

## 新 reason 准确中文展示

| reason | 中文展示 |
|---|---|
| `baseline_full_anchor_required` | 迁移未决：规格未独立绑定完整摘要，新增采购身份无法抗替换 |
| `baseline_migration_required` | 迁移未决：旧基线证据不足，需按新版重建后再锁定采购身份 |
| `full_binding_sha256_mismatch` | 阻断：外部完整锚与基线完整摘要不匹配 |
| `device_binding_residue` | 器件库绑定仍残留旧采购身份 |
| `board_association_unknown` | 板级关联不明对象未参与比较 |

- 工作台对迁移未决项显示醒目横幅与详情中文说明；原始 reason 仍保留供机器核对。
- 设计测试报告含「基线绑定与信任状态」段：v2 schema 与 `full_sha256` 可见，准确反映绑定状态；
  HTML 内嵌 JSON 与伴随 JSON 同源一致。

## 合入后重测清单（已通过）

八视图实时判定、四 fixture GUI↔CLI 交叉对照、导出 HTML/JSON 一致、规格变更全入口失效、
未保存应用导出绑定、无规格取消保持 null、外层校验无副作用、完整锚匹配可判 / 替换阻断、
退出释放端口、同秒双实例报告不覆盖、原始工程只读哈希、中文与空格路径。
真实回归结果与冻结证据见公开发行交付的 `evidence/` 与 `review/` 目录；仓库内保留可复跑脚本与公开文档。
