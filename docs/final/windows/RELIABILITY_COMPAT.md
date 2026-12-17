# 可靠性核心整合后的 Windows 层兼容说明

> **状态：** 本页是 CC1 历史兼容说明，不是 v0.2.0/v0.2.1/v0.2.2 的独立验证报告；旧 CC1 Windows 包脏构建、未签名、有缺陷。**v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果；回填提交 CI 由 lead 推送后核验，不预称已绿），现行状态见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.2 公开说明](../../RELEASE_NOTES.md)。发布源 `c27e1f0…` 本地全量 exit0（离线1093/1088/skip5、official3/3、合计1096/1091/5；12 fixtures、证据238、provenance1116），独立干净克隆 offline1093/1086/skip7、official3/3、证据/provenance PASS；发布源 run `50111087730` 8/8 jobs成功。当前树许可台账/门禁1116扫描/unresolved=0、12 MIT roots、5 first-party，最终发行物 provenance 全 PASS；隐私7/7、238/27；旧 v0.2.1/v0.2.0 旧树残余/旧 raw/旧 tags/附件/Git历史/rc3 PNG 未撤回、不称旧历史清偿。真实 EDA客户端 v0.3.2 未复验、模型全版本未重测、REAL最终JSON待产出、FIX40未改、独立干净VM未验收；不称全部/独立验收完成。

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
