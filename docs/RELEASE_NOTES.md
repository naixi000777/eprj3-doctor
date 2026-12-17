# EPRJ3 Doctor Studio v0.2.1 候选发行说明（unsigned prerelease 草案，尚未发布）

#嘉立创EDA AI生态热身赛

> **草案状态：v0.2.1 尚未发布。** 本文是正在开发中的 **unsigned prerelease（未签名预发行）候选说明草案**，不是已发生的发行记录。当前没有 `v0.2.1` tag、Release URL、发布回执、已上传附件或最终产物摘要；这些事实由 lead 在候选冻结并实际发布后回填。已发生的 v0.2.0 发布保持历史身份，见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)；现行状态唯一入口是[发布与证据状态](RELEASE_STATUS.md)。

## 1. 版本与包身份（候选源文件，非已发布产物）

- 当前源码版本：`pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 均为 **0.2.1**（开发候选）。版本号已升不表示已构建 wheel、已通过隔离安装或已经发行。
- 拟议发布类型：**unsigned prerelease**。签名不列为 v0.2.1 目标；候选不称已签名、有效签名或正式稳定版，也不对尚未构建的 EXE 预填 Authenticode 实测结论。
- 拟议 Windows 包身份：默认 `BuildTag` 由源码版本推导为 `release-0.2.1`，两个主 EXE 的版本资源目标为 FileVersion `0.2.1.0`、ProductVersion `0.2.1`。这些是构建目标，实际版本资源/哈希/构建追溯字段须在冻结构建后核验。
- 打包源 `packaging/windows/docs/CANDIDATE.txt` 已改为 v0.2.1 unsigned prerelease **发布包口径**，不再保留“0.2.0 修复候选、尚未公开发布”的旧占位。生成 wheel 时 METADATA/`__version__`/CLI 版本由 0.2.1 源码派生；**是否实际一致须在最终 wheel/METADATA 与 Windows 包上实测，本草案不把源文件文字当成已发布或已实测证据。** 包内发布包状态文字不等于外部 tag/Release 已经创建。
- 扩展组件独立版本仍按其仓库实际版本管理；Project REAL 仍是内部研究展示，不并入产品发布号。当前不宣称存在 v0.2.1 新扩展附件或新 REAL 包。

## 2. 候选变更范围（开发/待冻结）

- 语义修复与规则加固：多板语义 Diff 使用作用域复合身份并覆盖几何/属性，避免同 id 跨板误合并；V3 日志非法载荷按记录类型做 schema 校验并隔离，DELETE_DOC 按票号/记录顺序归并；堆叠引脚保留完整状态集合，已确认冲突优先，未知/无量纲物料不冒充 PASS。
- 演示与边界修复：关规则演示分离“基线存储信任校验”与“显式配置下的 before/after 比较”，保留真正篡改基线的 ERROR，合法配置变化报告 `config_changed`；BOM 分组纳入有效值/MPN 并按物理 PCB 文档隔离规则聚合；Studio 多板 Diff 分组不合并并补语义行键盘操作。
- 工程与透明性维护：CI、测试、构建与打包输入加固；v0.2.1 开发候选含运行时修复，不能把发布后的维护线说成仅有文档变更。最终变更清单、提交范围以冻结构建时 Git 记录为准。
- 文档、隐私与许可：当前证据归档不再保留含未脱敏本机用户目录路径的 raw 原件，旧摘要仅作 legacy 历史锚并明确原始字节不再随当前仓库提供；具体以[证据对账](../evidence/RECONCILIATION.md)为准。v0.2.1 当前候选已删除旧 `tests/fixtures/eprj3-example` 独立目录并新增明确 MIT 派生 `tests/fixtures/mit-example`、迁移相关引用；但仍有 11 个旧 easyeda 派生 fixture 目录、265 个当前文件与原无许可样例逐字节相同且无 NOTICE（残留明细与固定 revision/hash 见[第三方来源事实](legal/THIRD_PARTY_PROVENANCE.md) §2.2），残余许可风险未清偿、待权利方确认/重派生，不称全部替换/许可清零/已清偿。

## 3. 验证状态（不预填）

- 本草案**不声称 v0.2.1 已通过全量测试**。最终冻结前须真实执行并记录 `python scripts/verify.py --all`、证据完整性校验、矩阵复算、文档回归与各修复专项回归；输出计数/跳过项/证据段按最终运行回填，不沿用 v0.2.0 的 867/865/2 skip 冒充 v0.2.1 结果。
- 打包冻结后须真实核验：wheel 的 `__version__`/METADATA/CLI 为 0.2.1；Windows 洁净 HEAD 重建 `_build_info`、版本资源、包内 CANDIDATE/METADATA、SHA256 清单、签名实测状态与实际发布附件摘要。未执行前持续标记待实测，不填占位假值。
- 官方 validator integration、live EDA 客户端与付费模型调用若环境缺失仍记 SKIP/NOT RUN；真实 EDA 客户端 v0.3.2/后续包复验、独立干净 Windows 虚拟机验收、模型兼容性重测与 Project REAL 正式最终验收均不在已宣称完成范围。

## 4. 保留的模型、Project REAL 与许可边界

1. **模型兼容性未认证**：CC1 后的 4 输入/28 份加工回答仅是作者经第三方渠道调用后整理的诊断案例；渠道返回七个模型 ID，作者记录 27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 有可机械复核的 ID 抄写异常）。原始完整 HTTP 请求/响应与签名未公开，型号为渠道返回名，未经上游独立认证，**不等同任何厂商官方认证**。**v0.2.0 发布前/后及 v0.2.1 候选均未重测模型兼容性**；不宣称官方认证、全部兼容或通用准确率。
2. **Project REAL 仍为内部研究展示**：不可全量复现，正式最终 JSON 待产出。冻结规格/基线、交付副本、原始 runs/workspaces 与官方原始回执未公开；内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收，也不是 v0.2.0 或 v0.2.1 发布验收。T06 披露较完整，T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE 后果；原始报告未公开，只按加工审计引文强度，不据此作全量认证或隐瞒判定。
3. **许可仍未全部闭合（v0.2.1 未关闭风险）**：`typec-breath-led` 作者 MIT/来源已统一；旧 easyeda 独立样例在 v0.2.0 发布时无明确许可，v0.2.1 候选已删除旧 `tests/fixtures/eprj3-example` 独立目录并新增明确 MIT 派生 `tests/fixtures/mit-example`、迁移相关引用；但专项逐 SHA256 审计发现当前仍有 **11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE**（good-board/project、dfm-testpoint 各 13；dfm-annular、dfm-clearance、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net 各 12；drc-cases 12 场景 144；multiboard-scope 约 11+）。**当前仅 typec-breath-led 与 mit-example 来源已确认；残余派生待权利方确认/重派生，不得称全部替换或许可风险清零**；详见[第三方声明](../THIRD_PARTY_NOTICES.md)与[来源事实](legal/THIRD_PARTY_PROVENANCE.md) §2.2，不混写为已取得旧权利方许可。历史 `rc3` 标签仍有 14 张未明确许可的旗舰布局 PNG、Git 历史保留，**未清偿**，未撤回旧 rc3 归档或重写历史；P01/P03 强互惠设计源不随包分发。v0.2.0 的扩展 v0.3.2 包内嵌 Apache 全文只属历史已上传包事实，不代表 v0.2.1 新包已构建、已发布或完成真实 EDA 客户端验证。
4. **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，简介中的旧版本/旧口径未更新为 v0.2.0 或 v0.2.1；不把历史视频当作新版本签名、模型重测或全部验收证据。

## 5. 历史已发布版本入口

- v0.2.0 已于此前作为 unsigned prerelease 实际发布（产品提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，annotated tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`，Release id `486568183`）；其实际资产、大小与摘要仅见于 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)、[状态页历史章节](RELEASE_STATUS.md)与根 README 的历史资产表。v0.2.1 草案不复用、不覆盖、不冒充这些资产。
- 旧 CC1 历史材料：[CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](final/product/ACCEPTANCE_TABLE.md)、[CC1 加工诊断案例归档](cc1-matrix/README.md)、[证据对账](../evidence/RECONCILIATION.md)。
