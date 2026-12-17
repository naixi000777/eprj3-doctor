# EPRJ3 Doctor Studio v0.2.2 整改候选验收台账（unsigned prerelease 草案，尚未发布）

> **当前结论：v0.2.2 代码/合规整改进行中，尚未发布。** 当前源码静态版本为 **0.2.2**，目标为 unsigned prerelease；**尚无 `v0.2.2` tag、Release、最终资产/哈希或最终全量/构建/CI/签名实测结论**。本页记录整改阶段已可核事实、专项范围与仍待 lead 冻结/发布后回填的字段，不宣称 v0.2.2 已发布、已通过最终全量/独立验收。现行唯一状态入口是 [发布与证据状态](docs/RELEASE_STATUS.md)，候选草案见 [v0.2.2 整改与候选说明](docs/RELEASE_NOTES.md)。历史 v0.2.1 已发布事实与遗留风险见 [v0.2.1 历史公开发行说明](docs/release/V0.2.1_RELEASE_NOTES.md)，不因 v0.2.2 整改追改。

## A. v0.2.2 当前整改候选台账（第一阶段/进行中）

| 编号 | 项目 | 当前状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 版本、打包元数据、wheel 根治 | 整改中/候选源文件；未发布、未冻结构建 | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 静态版本 **0.2.2**；`pyproject.toml` 的 `readme` 为稳定 `packaging/PYPI_README.md`（无“尚未发布/待验证/当前阶段”等时间性状态），避免新 wheel 内嵌根 README 发布状态。**旧 v0.2.1 wheel 不改**：版本字段正确，但内嵌长描述是构建时冻结的预发布草案，属历史附件。v0.2.2 实际 wheel/METADATA/CLI/长描述与隔离安装待最终构建实测；当前无最终成品/哈希。 |
| A2 | N-01 基线真值/外部锚回归 | 整改实现与专项矩阵；最终全套待复跑 | 有 baseline 的断言只使用经完整性/外部绑定验证的 `baseline["snapshot"]` 作为 before 真值，runtime `before_ir` 仅诊断；无 baseline 兼容路径若声明外部锚，runtime before 必须实际匹配；采购身份仅 full 外部绑定成功可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`。`tests/test_v022_baseline_trust.py` 14 项矩阵覆盖默认/profile/config/项目配置与 CLI/Studio/MCP/API；合法 `ruleoff` 的 `config_changed`、真篡改 ERROR 保持。最终运行结果不在此预填。 |
| A3 | C-R09 引脚确认精度 | 整改实现与专项回归 | 仅 definite/internal/NC/set contradiction 或 multiset mismatch 才确认 `mismatch`；完整互换而第三引脚悬空等为 `INCONCLUSIVE`；顺序无关。`tests/test_v022_pin_classification.py` 9 项；最终以冻结复跑为准。 |
| A4 | P2 语义投影与低风险清理 | 整改中（launcher/demo 等仍收尾） | `fix_contract` 语义投影 **v4** 纳入逻辑 `board_uuid`/`raw_board_uuid`；非有限坐标走 `INCONCLUSIVE`/`ERROR`；物料类别/量纲矛盾记 `snapshot_semantic_inconsistency`、不得 PASS。BOM 可选规范化状态、launcher/demo 收尾由相关代理完成并据实补最终报告。 |
| A5 | 当前树许可与 provenance 门禁 | 当前树台账与 `--all-tree` 实测 PASS；新发行物复扫待构建 | 台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁已接入 `verify.py --all` 与 CI，支持 `--all-tree --release-zips`。当前树本地实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`。12 个 MIT approved roots＝typec-breath-led、mit-example＋10 个由 mit-example 重新派生的新样例，每目录有 NOTICE/SPDX/哈希（新字节/新 ID，非旧 easyeda 改名）；5 个 first-party roots＝`drc-cases` 自创合成 12 场景＋4 个原本项目自有最小样例。旧 10 board-shaped fixtures 的 292 旧文件不再保留当前树；`scripts/build_synthetic_fixtures.py` 重新派生。4 个 docs 闭环工程副本 52 文件已从当前树移除，`docs/closed-loop` 保留派生脚本/报告/hash，`docs/rc2-closed-loop` 由脚本临时重建。`--release-zips` 对最终新发行源码/归档物尚未执行，不预称通过。 |
| A6 | 历史 AI 归档输出事实校验 | 冻结事实辅助校验已建立 | `docs/ai-runs-frozen-report-facts.json` 仅保存派生位号/网络/token 事实，无工程字节/模型原文复制；`scripts/validate_ai_runs.py` 对这 4 个历史 fixture 用冻结事实，不拿新派生样例重算冒充旧输出。历史模型/矩阵非 v0.2.2 新模型重测或官方认证。 |
| A7 | 证据归档隐私（当前树） | 7/7 撤回已落地；当前门禁通过；新发布物待构建检查 | 当前 `evidence/checksums.sha256` **238 项**、`evidence/archive/**` **27 文件**（24 个 RC3 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication` 无 raw；`reconciliation.json` 31 条中 **7/7** 脱敏条目均 `privacy_withheld: true`、`original_bytes_available: false`、非空原因；历史 `old_sha256` 仅 legacy 锚，7 份脱敏副本独立绑定原 `new_sha256`。原路径出现、改名复制/原字节异名复现等负向门禁纳入测试；当前本地 `verify_evidence.py` → `evidence integrity OK (238 files; compat matrix coverage/rows verified; reconciliation OK)`。旧 Git 历史/旧 tag/旧 Release 附件 raw 无法撤回，不称历史已清除。 |
| A8 | 文档专项与当前工作树门禁（非最终发布结果） | 文档整改阶段进行中 | 当前整改阶段实际局部证据：上述 evidence 238 项通过、provenance `--all-tree` 1116/0 PASS；文档/真值测试已改为区分 v0.2.2 当前候选与历史 v0.2.1 已发布事实。**v0.2.2 最终 `verify.py --all` 全量计数、全部 fixtures/新专项、wheel/Windows 构建/EXE 视图/签名、托管 CI、发布 ZIP 许可/隐私复扫均待 lead 收尾后回填，不在本页预称 PASS；不沿用 v0.2.1 的 1001/999/2、244 项或旧资产哈希。** |
| A9 | 目标发布性质与签名 | 目标 unsigned prerelease；最终事实待回填 | 签名不作为已宣称成果；v0.2.2 实际 EXE/包 Authenticode、版本资源与附件哈希须构建后实测，当前不填占位/假哈希。 |
| A10 | 外部验证与保留边界 | 持续保留 | 真实嘉立创 EDA 客户端 v0.3.2 复验未执行（旧包复用不扩大为新验证）；未做独立干净 Windows 10/11 VM 最终验收；模型兼容性未重测；Project REAL 仍是内部研究展示、不可全量复现、正式最终 JSON 待产出、非 v0.2.2 发布验收；FIX40 视频简介未改；扩展广场上架未宣称；官方 validator 缺脚本与 live 项仍记 SKIP/NOT RUN。 |

### A.1 v0.2.2 发布待回填清单（真实、无占位哈希）

1. 冻结构建 commit / annotated tag 对象 / 推送状态、GitHub Release id/URL 与 `prerelease`/`draft`。
2. 5 类实际资产名/大小/SHA256（wheel、Windows ZIP、扩展按实际复用或新构建、source ZIP、SHA256SUMS）。
3. 干净树最终 `verify.py --all` 输出（discovered/passed/failed/errors/skipped、fixtures、证据/许可/隐私门禁）与最终专项回归；本阶段不预填 v0.2.2 的计数。
4. wheel 隔离安装 `__version__`/METADATA/CLI/稳定长描述；Windows `_build_info`/input_fingerprint/版本资源/Authenticode/包内 1230 清单/内置 EXE 视图与关键语义。
5. `verify_provenance.py --all-tree --release-zips` 对最终新发行物/源码包的复扫、托管 CI run/jobs、发布资产与签名实测；在真实执行前保持“待回填”。

## B. 保留的模型、Project REAL 与历史许可/隐私边界

- **模型（降级）**：CC1 后 4 输入/28 份加工回答是作者经第三方渠道调用后整理的诊断案例；渠道返回七个模型 ID，作者记录 27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 有可机械复核 ID 抄写差异）；无原始完整回执/上游认证，型号仅渠道返回名。**v0.2.0、已发布 v0.2.1 与 v0.2.2 候选均未重测模型；不等同任何厂商官方认证**，不称官方认证/全部兼容。历史 RC2 机器清单锚为 **6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）**，仅旧归档口径，不是 v0.2.2 模型重测；当前 `docs/ai-runs` 混有 14 组 RC2 原件与 12 组 RC3 重跑件，旧件另存，逐项见[证据对账](evidence/RECONCILIATION.md)。历史输出事实校验用 [冻结事实](docs/ai-runs-frozen-report-facts.json)，不复制工程字节/模型原文。
- **Project REAL（降级）**：内部研究展示，不可全量复现；正式最终 JSON 待产出。内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 及历史 65/15/5、十次 FAIL 均非独立最终验收或 v0.2.2 发布验收；原始 runs/workspaces、冻结规格/基线与官方回执未公开。T06 披露较完整、T03 仅较弱披露旧 DeviceName 残留且未点名 PARTTYPE 后果，原始报告未公开，只按加工审计引文强度，不作全量认证或隐瞒判定。
- **旧许可/隐私风险不因 v0.2.2 当前树整改追改**：v0.2.0/v0.2.1 已发布 tags、Release 附件、Git 历史对象与 `rc3` 14 张无明确许可 PNG 保留旧内容/旧风险；v0.2.1 发布树当时仍有旧 easyeda 派生 11 目录/265 文件等问题、旧 wheel 冻结草案长描述、当轮仅撤回 google 1 份 raw（244 项）。v0.2.2 当前树台账显示 unresolved=0 与 7/7 撤回，只证明当前树/当前门禁并待新发行物复扫，不表示旧历史已清偿/清除；未改旧 tag、未撤回旧 Release、未重写历史，也不是法律意见或权利方授权。详见 [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES.md)、[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)、[证据对账](evidence/RECONCILIATION.md)。

## C. 历史已发布 v0.2.1（unsigned prerelease；仅历史，不替代 v0.2.2 结果）

- 发布身份：v0.2.1 已作为未签名 GitHub Pre-release 发布：产品基线提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`，annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`，Release id `486652121`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>，`prerelease=true`、`draft=false`；当时两 EXE 实测 `NotSigned`，不称已签名或正式稳定版。
- 历史资产：wheel `eprj3_doctor-0.2.1-py3-none-any.whl` 296,378 B `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5`；Windows ZIP `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,326,801 B `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`；扩展 `eprj3-doctor_v0.3.2.eext` 69,382 B `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`（复用 v0.2.0 同包、源码 diff 为空）；source `eprj3-doctor-0.2.1-source.zip` 18,555,885 B `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c`；SHA256SUMS 395 B `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b`。均属历史，不用于 v0.2.2。
- 历史验证：冻结提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0，离线 discovered **1001** / passed **999** / failed0/errors0/skipped2（symlink），Offline PASS；12 fixtures PASS、证据 ARCHIVED PASS（当时清单 244 项）；wheel 隔离安装/版本与语义（ruleoff config_changed、篡改基线 ERROR）通过；Windows 洁净重建 dirty=false、两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、NotSigned、1230 清单及内置 EXE 8/8 通过。以上仅属 v0.2.1，非 v0.2.2 结果。
- 历史托管 CI：tag 源 `36d5e0d…` 首次 GitHub Actions 未绿仅因两处测试跨平台假设（Linux rglob 选页顺序、MIT P1 上游图片悬空 BLOB `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不触产品运行时/已发布附件；run `50098405085` @ `a4dee41` 全部 6 jobs `completed/success`。tag/资产未改。
- **v0.2.0 历史**：已作为 unsigned prerelease 发布，提交 `caa6932…`、tag 对象 `ccaf0dc…`、Release id `486568183`；离线 867 discovered/865 passed/skipped2，fixtures/证据 PASS，当时 EXE NotSigned；历史资产摘要与发布后维护（无运行时变化、含 CI/测试/打包）见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)及 [v0.2.1 历史公开发行说明](docs/release/V0.2.1_RELEASE_NOTES.md)。这些历史数不套给 v0.2.2。

## D. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（未重新认证，不与 v0.2.0/v0.2.1/v0.2.2 混算） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` Pre-release 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 tag/附件未动，正文已标注被 v0.2.0 替代；旧 Windows 脏构建、未签名。 |
| 历史测试数字 | 项目方记录 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 中 642 通过、1 跳过。完整独立验收原件未公开，只属旧冻结项目方记录，不与 v0.2.0 的 867/865/2、v0.2.1 的 1001/999/2 或 v0.2.2 候选混算。 |
| 历史模型/REAL | 模型加工案例非官方认证，后续版本均未重测；历史 RC2 清单口径为 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）。Project REAL V2.1 内部研究不可全量复现、正式最终 JSON 待产出，T03/T06 只按加工引文强度。 |
| 历史许可/隐私 | 旧 v0.3.1 扩展未内嵌 Apache；v0.3.2 已发布包内嵌原文；旧 `eprj3-example`、后续 v0.2.1 残余样本、旧 raw/附件、历史 `rc3` 14 张旗舰 PNG 等旧风险保留、未撤回；v0.2.2 当前树另行整改不等于旧历史清零。 |

## E. 核对命令与当前本地实测（阶段事实，不是 v0.2.2 最终发布结果）

```bash
python scripts/verify_evidence.py          # 当前本地：evidence integrity OK (238 files; compat matrix coverage/rows verified; reconciliation OK)
python scripts/verify_provenance.py --all-tree  # 当前本地：PASS violations=0；files_scanned=1116 unresolved=0 ... approved_roots=12 first_party_roots=5
python scripts/verify.py --all             # v0.2.2 最终结果待 lead 收尾后回填，不在文档预填
python docs/cc1-matrix/verify.py           # 仅 CC1 归档哈希/机械一致性；SELF-REPORTED，不补模型原始回执
```

现行口径见 [发布与证据状态](docs/RELEASE_STATUS.md)；当前草案见 [v0.2.2 整改与候选说明](docs/RELEASE_NOTES.md)；历史见 [v0.2.1 历史公开发行说明](docs/release/V0.2.1_RELEASE_NOTES.md)、[v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)与 [CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)。
