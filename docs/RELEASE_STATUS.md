# 当前发布与证据状态（v0.2.2 整改候选，尚未发布）

> **当前状态：v0.2.2 是代码与合规整改中的 unsigned prerelease 候选，尚未打 `v0.2.2` tag、尚未创建新 Release、尚无 v0.2.2 构建资产或最终 SHA256/CI 结果。** 当前源码静态版本为 **0.2.2**（`pyproject.toml`、`src/eprj3_doctor/__init__.py`）；`pyproject.toml` 的 `readme` 已指向稳定内容 `packaging/PYPI_README.md`。本文是整改阶段状态记录，不提前宣称 v0.2.2 已发布、已签名、已通过最终全量/构建或最终托管 CI；待 lead 冻结构建上传后回填真实发布身份、资产、测试、CI 与签名实测。**v0.2.1 已发布事实与遗留风险保留为历史，不被本次整改追改。**

## 1. v0.2.2 当前整改范围与状态

| 对象 | 当前可核事实（第一阶段/整改中） |
|---|---|
| 源码版本 | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 均为 **0.2.2**；候选工作树含并行整改。版本号不等于已构建/已 tag/已发布。 |
| 打包元数据 | `pyproject.toml` 使用静态版本 0.2.2、`readme = "packaging/PYPI_README.md"`；稳定包装说明不含“尚未发布/待上传/当前阶段”等时间性文字，目标是 v0.2.2 wheel 长描述不再嵌入根 README 的发布状态。**旧 v0.2.1 wheel 不改**：版本字段正确，但内嵌长描述是构建时冻结的预发布草案文本，属不可变历史附件。v0.2.2 实际 wheel/METADATA/CLI 待构建实测。 |
| N-01 基线真值/外部锚 | 有 baseline 的断言只以经完整性/外部绑定验证的 `baseline["snapshot"]` 为 before 真值，运行时 `before_ir` 仅诊断；无 baseline 且声明外部锚时，runtime before 须实际匹配锚；采购身份仅 full 外部绑定成功才可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`。新矩阵 `tests/test_v022_baseline_trust.py` 14 项覆盖默认/profile/config/项目配置与 CLI/Studio/MCP/API；合法 `ruleoff` 的 `config_changed` 与真篡改 ERROR 保持。最终结果以冻结复跑为准。 |
| C-R09 引脚确认精度 | 仅 definite/internal/NC/set contradiction 或 multiset mismatch 才确认 `mismatch`；完整互换+第三悬空等证据不足为 `INCONCLUSIVE`，不再升级确认错接。`tests/test_v022_pin_classification.py` 9 项；最终结果以冻结复跑为准。 |
| P2 低风险语义 | `fix_contract` 投影 **v4** 纳入逻辑 `board_uuid`/`raw_board_uuid`；非有限坐标走 `INCONCLUSIVE`/`ERROR`；物料类别/量纲矛盾记 `snapshot_semantic_inconsistency`、不得 PASS。BOM 可选规范化与 launcher/demo 等收尾项由相关代理完成并据实补报告。 |
| 许可与 provenance（当前树） | 机器台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁已接入 `verify.py --all` 与 CI，支持 `--all-tree --release-zips`。整改阶段本地实跑 `--all-tree`：`files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`。12 个 approved roots 为 MIT（原 typec-breath-led、mit-example + 10 个由 mit-example 重新派生的新样例，各目录独立 NOTICE/SPDX/逐文件哈希）；5 个 first-party roots 为 drc-cases 自创合成 12 场景 + 4 个原本项目自有最小样例。旧 10 个 board-shaped fixtures 的 292 个旧文件不再保留在当前树，由 `scripts/build_synthetic_fixtures.py` 原创性再派生为新字节/新 ID（非旧 easyeda 数据改名）；4 个 docs 闭环工程副本 52 文件已从当前树移除，`docs/closed-loop` 保留派生脚本/报告/hash，`docs/rc2-closed-loop` 由脚本临时重建。`--release-zips` 针对最终新发行物的复扫待构建后执行。 |
| 历史 AI 归档事实校验 | 新增 `docs/ai-runs-frozen-report-facts.json` 只记派生位号/网络/token 事实，不复制工程字节或模型原文；`scripts/validate_ai_runs.py` 对这 4 个历史 fixture 用冻结事实，不用新派生样例重算冒充旧输出。历史矩阵/案例非 v0.2.2 模型重测或官方认证。 |
| 证据隐私（当前树） | v0.2.1 已撤回 google raw（当时 244 项）后，v0.2.2 再撤回另 6 份脱敏前 raw：**7/7** 脱敏条目全部 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`，旧摘要仅作 legacy/账本锚。当前 `evidence/checksums.sha256` **238 项**，`evidence/archive/**` **27 文件**＝24 个 RC3 重跑前原件＋2 legacy＋`.gitattributes`，`archive/pre-publication/` 无 raw。7 份脱敏当前副本独立绑定原 `new_sha256`。`verify_evidence.py` 正负门禁包含原路径出现、改名复制/原字节异名复现失败。整流细则见 [evidence/README.md](../evidence/README.md)与[对账记录](../evidence/RECONCILIATION.md)。**旧 Git 历史/旧 tags/旧发布附件中的 raw 不能撤回，不称历史已清除。** |
| 当前本地门禁阶段结果 | 整改阶段本地已确认：`python scripts/verify_evidence.py` → `evidence integrity OK (238 files; compat matrix coverage/rows verified; reconciliation OK)`；`python scripts/verify_provenance.py --all-tree` → `RESULT: PASS violations=0`（台账/专项记录 `files_scanned=1116`、unresolved=0；本次为归档旧发布说明新增 `docs/release/V0.2.1_RELEASE_NOTES.md` 后当前工作树本地复跑为 `files_scanned=1116`、仍 unresolved=0/PASS，差异为文档文件本身）。**最终 v0.2.2 `verify.py --all` 全量计数、12 fixtures、新专项全套、wheel/Windows 构建、EXE 8/8、`--release-zips`、托管 CI 与发布资产仍待 lead 冻结/发布后回填；不把 v0.2.1 的 1001/999/2、244 项、旧资产哈希套给 v0.2.2。** |
| 目标发布性质 | 目标为 unsigned prerelease；签名不作为已宣称目标成果，最终 EXE/签名状态须冻结构建实测。当前无 v0.2.2 tag/Release id/URL/附件/最终 SHA256。 |

### 1.1 待发布回填字段（不预填）

- v0.2.2 冻结构建 commit、annotated tag 对象与解引用、推送状态、GitHub Release id/URL、`prerelease`/`draft`。
- 5 类实际资产的名称、大小、SHA256（wheel/Windows ZIP/扩展按实际复用或新构建/source ZIP/SHA256SUMS）及是否复用既有扩展。
- 干净树最终 `python scripts/verify.py --all` 输出（discovered/passed/failed/errors/skip、fixtures、证据/许可/隐私门禁）、新旧专项回归全套结果。
- wheel 隔离安装的 `__version__`/METADATA/CLI/稳定长描述实测；Windows 洁净重建 `_build_info`/input_fingerprint/版本资源/Authenticode/包内 1230 清单/内置 EXE 视图与关键语义。
- `verify_provenance.py --all-tree --release-zips` 对最终新发行物/源码包的复扫结果、最终托管 CI run 与 job 状态。以上在真实执行前保持“待回填”。

## 2. 保留的模型、Project REAL、签名与外部边界

- **模型兼容性**：公开 CC1 案例仍是作者经第三方渠道调用后整理的加工诊断记录（4 输入、渠道返回 7 个模型 ID、28 份回答；27 份符合作者判据、六模型 ID 4/4、MiniMax 3/4，M2 有机械可核 ID 抄写差异）；原始完整回执/签名未公开，型号为渠道返回名，**不等同任何厂商官方认证**。v0.2.0/v0.2.1 及 v0.2.2 均未重测模型；历史 RC2 机器清单旧冻结源码锚为 `c287c768936e2ba87a3ec150c8842e5104a4fb48`，归档只作旧证据，详见 [CC1 案例归档](cc1-matrix/README.md)与[证据对账](../evidence/RECONCILIATION.md)。`docs/ai-runs-frozen-report-facts.json` 仅用于旧归档输出事实校验，不是新模型实测。
- **Project REAL**：仍为内部研究展示，不可全量复现；冻结规格/基线、交付副本、原始 runs/workspaces、官方原始回执未公开，历史首轮 65/15/5、十次机器 FAIL 及作者内部新核心 75/8/2、十次 8 FAIL+2 INC 均非独立最终验收或 v0.2.2 发布验收；**正式最终 JSON 待产出**。T03/T06 只按加工审计引文强度（T06 较完整；T03 第 47 行仅较弱披露旧 DeviceName 残留、未点名 Protel2 PARTTYPE 后果、声明仍 success），不视为同等披露或据此断言隐瞒。最小 fixture 可独立复跑，与 REAL 十次实验分开。
- **签名/外部验证**：目标 unsigned prerelease；不把未实测的 v0.2.2 包写为 `NotSigned` 或已签名。历史 v0.2.1 两 EXE 实测 NotSigned；真实嘉立创 EDA 客户端 v0.3.2 复验未执行（旧包复用不扩大为新验证），独立干净 Windows 10/11 VM 最终验收未做；扩展广场上架未由本仓库宣称；FIX40 视频简介未改。官方 validator 缺 `validate-source.js` 与 live EDA/模型调用仍记 SKIP/NOT RUN；有限 DFM 不替代完整官方 DRC/实物验证。

## 3. 当前树许可与历史风险的明确边界

- **当前 v0.2.2 工作树**：以机器台账与 `verify_provenance.py --all-tree` 为准，当前扫描 `unresolved=0`、旧无许可样例原样/同源残余未命中当前树；12 个 MIT approved roots（含每目录独立 NOTICE/SPDX/哈希）与 5 个 first-party 合成/原创 roots 逐项登记。该结论只覆盖当前树与台账（最终发布 ZIP 另由 `--release-zips` 复扫），不是法律意见，也不是对旧权利方的授权。
- **旧历史不撤回/不清零**：v0.2.0/v0.2.1 已发布 tags、Release 附件、Git 历史对象继续含旧样例/旧派生（v0.2.1 发布树当时仍有 11 个旧 easyeda 派生目录、265 个文件等风险）、旧轮次隐私 raw 和 `rc3` 标签 14 张无明确许可旗舰 PNG；未改旧 tag、未撤回旧 Release、未重写历史，不称“旧历史已清偿/已从所有归档清除”。新 v0.2.2 迁移属后续整改事实，详见 [THIRD_PARTY_NOTICES](../THIRD_PARTY_NOTICES.md)与[第三方来源事实](legal/THIRD_PARTY_PROVENANCE.md)。

## 4. 历史已发布 v0.2.1（unsigned prerelease，仅历史；不用于 v0.2.2）

- **发布身份（已发生，不改）**：v0.2.1 已作为未签名 GitHub Pre-release 发布：产品基线 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、GitHub Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>、`prerelease=true`、`draft=false`。两 EXE 当时实测 `NotSigned`，不称已签名/正式稳定版。
- **v0.2.1 资产（历史，不用于 v0.2.2）**：

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- **v0.2.1 历史验证**：冻结提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0：离线 discovered **1001** / passed **999** / failed 0 / errors 0 / skipped **2**，Offline PASS，12 fixtures PASS，证据 ARCHIVED PASS（当时清单 244 项、现行 238 项为 v0.2.2 撤回后的当前清单）；wheel 隔离安装/版本与语义（ruleoff config_changed、篡改基线 ERROR）通过，Windows 洁净重建 dirty=false/版本 0.2.1.0/0.2.1/NotSigned/1230 清单及内置 EXE 8/8 通过。**这些仅属 v0.2.1 冻结版本，不替代 v0.2.2 结果。**
- **v0.2.1 托管 CI 事实**：tag 源 `36d5e0d…` 首次 GitHub Actions 未绿仅因两个测试跨平台假设（Linux `rglob` 选页顺序、MIT P1 上游图片悬空 BLOB 官方校验 `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不触产品运行时/已发布资产，GitHub Actions run `50098405085` 全部 6 jobs `completed/success`。tag/资产未改。
- **v0.2.1 保留风险（历史）**：旧 wheel 长描述为构建时冻结的预发布草案文本（不改）；v0.2.1 发布树旧 easyeda 派生 11 目录/265 文件未清偿、其 release 附件/Git 历史未撤回；v0.2.2 当前树另行整改不反写旧版。旧扩展 v0.3.2 与 v0.2.0 资产复用、当轮隐私仅撤 google 1 份（244 项）等细节见 [v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)。

## 5. 历史已发布 v0.2.0/CC1（更早基线）

- **v0.2.0** 已作为 unsigned prerelease 发布：提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`、tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`、Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>。历史资产 wheel `d9b77743…e3a5a6`、Windows ZIP `c6a18232…beef6`、扩展 `f0fa7dc0…bb1c38`、source `c428b2c8…7420e`、SHA256SUMS `841a781d…3d3`；历史离线 867/865/2 skip，详情见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。v0.2.0 发布后先有 `a006af0` 文档回填，随后 CI/测试/打包维护**无运行时变化、含 CI/测试/打包维护**（不是仅 docs-only），再进入 v0.2.1；v0.2.0 资产/tag 保持固定。
- **旧 `competition-rc1` Release `id=485689953`** 及旧 tag `competition-rc1`（解引用 `6e9be39155794273e3c28d58944543b904e54903`）保留历史原样（仅历史追溯），正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明。旧 `v0.3.1` 扩展未内嵌 Apache 全文；历史 `rc3` 旗舰 PNG 14 张未清偿。
- **历史检查命令**：`python scripts/verify_evidence.py` 当前为 238 项、矩阵/reconciliation 通过；当前 `python scripts/verify_provenance.py --all-tree` 为 PASS。v0.2.2 最终发布门禁、资产、CI 尚待回填。

#嘉立创EDA AI生态热身赛
