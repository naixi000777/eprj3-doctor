# EPRJ3 Doctor Studio v0.2.2 整改与候选发行说明（unsigned prerelease 草案，尚未发布）

#嘉立创EDA AI生态热身赛

> **草案状态：v0.2.2 代码/合规整改进行中，尚未发布。** 目标是以 unsigned prerelease 形式发布修复版；当前**尚无** `v0.2.2` tag、Release URL、发布回执、已上传资产或最终 SHA256，也**不声称 v0.2.2 最终全量验证、构建、EXE、wheel 或托管 CI 已通过**。最终发布身份、资产与验证数由 lead 在冻结/实际发布后回填。上一已发布版本 v0.2.1 的实际发行记录已归档为 [v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)；历史 v0.2.0 见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。现行状态见[发布与证据状态](RELEASE_STATUS.md)。

## 1. 版本、打包元数据与旧资产边界

- 当前源码静态版本为 **0.2.2**（`pyproject.toml`、`src/eprj3_doctor/__init__.py`）；这是整改候选版本号，不等于已构建、已 tag 或已发布。
- **wheel 元数据根治**：`pyproject.toml` 的 `readme` 指向稳定包装说明 `packaging/PYPI_README.md`（产品简介、用法、兼容性、安全边界、项目链接、许可证，不含“尚未发布/待验证/当前阶段”等时间性状态）。v0.2.2 构建的 wheel 长描述应来自该稳定文档，避免根 README 的发布状态被冻结进包元数据；最终 METADATA/CLI/隔离安装仍须在冻结构建后实测。
- **旧 v0.2.1 wheel 不改**：其版本字段 0.2.1 正确，但内嵌长描述是构建时冻结的预发布草案文本，属不可变历史附件；本次不修改 v0.2.1 wheel、tag、Release 或哈希，也不把该草案文字当作当前状态。
- 目标发布类型为 unsigned prerelease；签名不作为本轮目标，最终 EXE/包的 Authenticode 状态须构建后实测，当前不填占位或假哈希。扩展若无改动按发布负责人决定复用既有已发布资产；当前没有 v0.2.2 Release 资产事实。

## 2. v0.2.2 整改范围（当前工作树，最终以冻结报告为准）

- **N-01 基线真值与外部锚回归**：有 baseline 的断言只以经完整性/外部绑定验证的 `baseline["snapshot"]` 为 before 真值；运行时 `before_ir` 仅作诊断/一致性提示，不能因配置变化自动成为新真值。无 baseline 的兼容路径若声明外部锚，必须实际匹配 runtime before 快照；采购身份只有通过 full 外部绑定才可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`，不得按未绑定新身份 PASS。合法 `ruleoff` 的 `config_changed` 与真实篡改 ERROR 继续区分。对应新矩阵 `tests/test_v022_baseline_trust.py` 含 14 项测试，覆盖默认/profile/config/项目配置与 CLI/Studio/MCP/API 入口；最终全量结果待收尾。
- **C-R09 引脚确认精度**：仅 definite/internal/NC/set contradiction 或 multiset mismatch 才确认 `mismatch`；完整互换而第三个引脚悬空等证据不足保持 `INCONCLUSIVE`，不再升级为确认错接；原始顺序不影响结果。对应 `tests/test_v022_pin_classification.py` 9 项测试，最终执行结果以冻结复跑为准。
- **P2 低风险语义清理**：`fix_contract` 语义投影 **v4** 纳入逻辑 `board_uuid`/`raw_board_uuid`，防止 `pcb_uuid` 不变时归属变化漏报；非有限坐标走 `INCONCLUSIVE`/`ERROR` 而非数值容差误判；物料类别/量纲自相矛盾记为 `snapshot_semantic_inconsistency`，不能 PASS。BOM 可选规范化状态与 launcher/demo 收尾由相关代理继续，最终报告据实补记。
- **旧 AI 归档输出保持真实**：为保留历史输出对旧冻结样本的真实校验，新增 `docs/ai-runs-frozen-report-facts.json`，只保存派生位号/网络/token 事实，不复制工程字节或模型原文；`scripts/validate_ai_runs.py` 对这 4 个历史 fixture 使用冻结事实，不拿新派生样例重算冒充旧输出。历史矩阵/模型案例仍非新版本重测或官方认证。

## 3. 当前源码树许可与 provenance 整改

- 建立机器台账 `evidence/license_fixture_audit.json` 与 `evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁已接入 `verify.py --all` 与 CI，支持 `--all-tree --release-zips`。当前树本地实测：`files_scanned=1116`、`unresolved=0`、`identical=0`、`modified_same_origin=0`、`approved_roots=12`、`first_party_roots=5`、`violations=0`（`--release-zips` 的实际新发行物复扫待最终构建后执行）。
- **12 个 approved roots 均为明确 MIT**：原 `typec-breath-led`、`mit-example`，以及 10 个由 `mit-example` 重新派生的新样例（good-board、dfm-annular、dfm-clearance、dfm-testpoint、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net、multiboard-scope）。每个目录含独立 `NOTICE.md`（SPDX/来源/修改/哈希），是新字节、新 ID 的再派生，不是旧 easyeda 数据改名。
- **5 个 first-party roots**：`drc-cases` 为自创合成 12 场景，另有 4 个原本项目自有最小样例（client-native-minimal、nc-minimal、real-boundary-fragmented-outline、real-boundary-malformed-fields），按项目 MIT 声明。
- **迁移事实**：v0.2.1 发布树当时仍有 11 个旧 easyeda 派生目录、265 个文件等未清偿风险，属历史事实；v0.2.2 树中旧 10 个 board-shaped fixtures 的 292 个旧文件不再保留在当前树，上述 10 目录由 `scripts/build_synthetic_fixtures.py` 从 MIT `mit-example` 原创性再派生。`docs/closed-loop`/`docs/rc2-closed-loop` 的 4 个工程副本 52 个文件已从当前树移除，保留派生脚本/报告/哈希（`docs/closed-loop/` 的相关 manifest/hashes；`docs/rc2-closed-loop` 由脚本临时重建）。这消除的是当前 v0.2.2 树的旧数据依赖，不等于旧权利方授权或旧历史已清除。
- **历史边界不撤回**：v0.2.0、v0.2.1 已发布 tags/Release 附件、Git 历史对象及历史 `rc3` 标签的 14 张无明确许可旗舰 PNG 仍保留旧内容/旧风险；未撤回旧 Release、未改旧 tag、未重写历史，不称“旧历史已清偿/已从所有归档清除”。本页是工程事实披露，不是法律意见。

## 4. 当前树证据隐私整理（7/7 撤回）

- 在 v0.2.1 已撤回 google raw 的基础上，v0.2.2 再撤回其余 6 份脱敏前 raw（closed-loop 2、eda-evidence 2、verify-evidence 2）。当前 `evidence/reconciliation.json` **7/7** 脱敏条目全部 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`；旧 `old_sha256` 仅作 legacy/账本摘要锚，7 份已脱敏当前副本保持原字节并独立绑定 `new_sha256`。
- 当前 `evidence/checksums.sha256` **238 项**（v0.2.1 为 244 项），`evidence/archive/**` 共 **27 个文件**＝24 个 RC3 重跑前原件＋2 个 legacy 版本锚＋`.gitattributes`；`archive/pre-publication/` 不再有 raw 文件。门禁正负回归含原路径/改名复制/原字节异名复现失败，细则见 [evidence/README.md](../evidence/README.md) 与 [证据对账](../evidence/RECONCILIATION.md)。
- **旧历史不可保证撤回**：旧 Git 历史对象/提交/tag（含 v0.2.1 与更早）与已发布旧附件/源码包/缓存可能仍含原始字节；本次未重写历史、未改旧 tag、未撤回旧 Release，不称已从所有历史或外部分发清除。

## 5. 验证状态与待回填（不预填 v0.2.2 结果）

- 当前工作树本地已执行并在收尾复核的专项事实：`python scripts/verify_evidence.py` 成功（238 文件、矩阵与 reconciliation OK）；`python scripts/verify_provenance.py --all-tree` 输出 `[PROVENANCE] files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`。这些是整改阶段局部验证，不替代最终发布门禁。
- **待 lead 最终冻结/构建后回填**：v0.2.2 冻结构建 commit 与 annotated tag 对象、Release id/URL/`prerelease`/`draft`、5 类资产的真实大小与 SHA256、干净树全量 `verify.py --all` 计数及证据/许可/隐私门禁结果、wheel 隔离安装 METADATA/CLI、Windows `_build_info`/版本资源/Authenticode 实测/包内 1230 清单、内置 EXE 8/8 视图、`verify_provenance.py --all-tree --release-zips`、托管 CI 的实际 run 状态。未执行/未产出前保持“待实测”，不沿用 v0.2.1 的 1001/999/2、244 项或旧资产哈希。
- 保留边界：模型兼容性仍为 CC1 加工诊断案例、未经独立认证，**不等同任何厂商官方认证**，v0.2.2 未重测模型；Project REAL 仍是内部研究展示、不可全量复现、正式最终 JSON 待产出、非 v0.2.2 发布验收；真实 EDA 客户端 v0.3.2 复验未执行，独立干净 Windows 虚拟机最终验收未完成；FIX40 视频简介未改；扩展广场上架未宣称。有限离线 DFM 不替代官方完整 DRC/实物验证，官方 validator 缺脚本或 live 项仍记 SKIP/NOT RUN。

## 6. 历史发布入口（不是 v0.2.2 当前发布事实）

- **v0.2.1** 已作为 unsigned prerelease 发布（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>），其实际资产、1001/999/2 验证、托管 CI（tag 首跑测试跨平台问题及 `a4dee41` tests-only 维护后 green）与当时残余风险均见 [v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)；旧 wheel 内置草案长描述、旧树许可残余（11 目录/265 文件等）及旧隐私原件均未追改。
- **v0.2.0** 历史说明见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)；CC1 历史材料见 [CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](final/product/ACCEPTANCE_TABLE.md)、[CC1 加工诊断案例归档](cc1-matrix/README.md)。
