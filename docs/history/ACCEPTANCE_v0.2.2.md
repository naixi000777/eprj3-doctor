> **历史快照（v0.2.2 已发布回填时点）：** 以下保留 v0.2.2 验收台账原文，仅作历史追溯；现行版本验收见仓库根目录 ACCEPTANCE.md。仅调整了相对链接前缀以保持可访问。

# EPRJ3 Doctor Studio v0.2.2 已发布验收台账（unsigned prerelease）

> **当前结论：v0.2.2 修复候选已作为未签名 GitHub Pre-release 公开发行。** 最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876` 已推送；annotated tag `v0.2.2` 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28` 解引用该提交并已推送；GitHub Release id `486751144`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>，标题 `EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)`，`prerelease=true`、`draft=false`，实际 5 个资产。**本页记录 v0.2.2 的实际本地/克隆/构建/归档/托管 CI 验证与仍保留的限制，不宣称全部验收或独立最终验收完成；两 EXE 实测 `NotSigned`/`timestamped=false`，签名不作为本轮目标/成果。** 本文档回填只改文档，不改源码、构建物、evidence 或已上传资产；回填提交的新托管 CI 由发布负责人在推送后核验。

## A. v0.2.2 已发布版本验收台账

| 编号 | 项目 | 状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 版本、提交、tag 与打包元数据 | **已发布（unsigned prerelease）** | 源码基线 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`；tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`；Release id `486751144`、URL 见上；静态版本 0.2.2，`pyproject.toml` `readme = "packaging/PYPI_README.md"` 稳定包装说明根治长描述。从 tag 洁净克隆 `python -m build`；`verify_pypi_metadata.py` PASS（Name eprj3-doctor、Version 0.2.2、Requires-Python>=3.10、License MIT、text/markdown）；安装后 METADATA Description 稳定 **4768 chars**、无禁词；隔离 venv `--no-index --no-deps` 安装后导入 site-packages、`__version__`/METADATA/CLI 均 0.2.2；隔离安装上 N-01/pin/lowrisk 37 tests OK。内部 sdist 未发布，provenance 扫 115 文件 PASS。旧 v0.2.1 wheel 不改，内嵌预发布草案长描述属历史。 |
| A2 | 最终本地干净树全量 | **PASS（实际记录）** | 最终提交 `c27e1f0…` 干净树 `python -X utf8 scripts/verify.py --all` **exit 0**：离线 discovered **1093** / passed **1088** / failed **0** / errors **0** / inconclusive **0** / skipped **5**（无 EDA、两扩展本机产物需先构建、两符号链接环境）；official-validator **3/3 passed**；合计 discovered **1096** / passed **1091** / failed/errors 0 / skipped **5**；**12 fixtures 全 PASS**；证据段 ARCHIVED PASS（清单 **238 项**）；provenance PASS（`files_scanned=1116`、unresolved=0）。live EDA/付费模型未跑。不扩大到独立最终验收/全部平台完成。 |
| A3 | 独立干净克隆复验 | **PASS（同提交）** | 独立本地新克隆同提交 `c27e1f0…` full exit0：离线 discovered 1093 / passed 1086 / failed 0 / errors 0 / skipped 7（另两扩展集成因干净克隆无 `node_modules`/构建产物跳过），official-validator 3/3、证据/provenance PASS；与本地预处理环境 skipped5 的差异如实保留。 |
| A4 | 新增专项与前端/扩展回归 | **已执行并纳入验证** | v0.2.2 新专项共 **92**：N-01 `test_v022_baseline_trust` 14、C-R09 `test_v022_pin_classification` 9、低风险 `test_v022_lowrisk` 14、隐私 `test_v022_privacy` 17、provenance `test_v022_provenance` 27、打包 `test_v022_packaging_metadata` 11；离线总数比 v0.2.1 **+92**。真实 Chrome 原套件 13/13、v0.2.1 diff 8/8 通过；扩展源码未改，本地 `npm run verify` 通过：legacy22/22、menu26/26、Chrome18/18、mutation4/4、key lint。 |
| A5 | N-01 基线真值/外部锚 | **已实现并发布** | 有 baseline 的断言只使用经完整性/外部绑定验证的 `baseline["snapshot"]` 为 before 真值，runtime `before_ir` 仅诊断；无 baseline 兼容路径若声明外部锚，runtime before 须实际匹配；采购身份仅 full 外部绑定成功可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`。合法 ruleoff 保持 `config_changed`、真篡改 ERROR。专项 14 项含 CLI/Studio/MCP/API 与默认/profile/config/项目配置对抗；隔离 wheel 安装上新 N-01/pin/lowrisk 37 OK。 |
| A6 | C-R09 引脚确认精度 | **已实现并发布** | 仅 definite/internal/NC/set contradiction 或 multiset mismatch 才确认 `mismatch`；完整互换+第三悬空等为 `INCONCLUSIVE`，顺序无关。`tests/test_v022_pin_classification.py` 9 项纳入新专项/全量/隔离安装验证。 |
| A7 | P2 低风险语义与未实施项 | **已实施项交付；可选 BOM 归一未实施** | `fix_contract` 投影 **v4** 纳入逻辑 `board_uuid`/`raw_board_uuid`；非有限坐标 `INCONCLUSIVE`/`ERROR`；物料类别/量纲矛盾 `snapshot_semantic_inconsistency`。低风险专项 14 项包含已实施清理；**可选 BOM 归一未实施，继续保持保守拆行**，不把未实施增强写成已交付。 |
| A8 | Windows 洁净重建、版本资源、签名与发布 EXE API | **重建/包校验/API 8/8 通过；两 EXE NotSigned；未做独立干净 VM 最终验收** | v0.2.2 ZIP `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,293,044 B，SHA256 `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f`。从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` core0.2.2、build_tag `release-0.2.2`、head_commit `c27e1f0…`、working_tree_dirty=false、dirty_files=[]、inputs59、input_fingerprint `da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**NotSigned/timestamped=false**；构建生成 1222 文件 SHA256，独立 `verify_build.py` 核验输入/manifest/package SHA/ZIP 一致；含 SHA 扫描 1223 文件 provenance PASS。实际启动发布 EXE `--no-window` API：health version `0.2.2 · release-0.2.2`、headless build head `c27e1f0…`；8/8 声明视图符合预期：`material error` FAIL（7 项 pass6/fail1，exit1）、`material fixed` PASS（7/7，exit0）、`material compare` PASS（7/7，exit0）、`connector compare` FAIL（2 项 pass1/fail1，exit1）、`connector before` PASS（2/2，exit0）、`fakefix deleted` FAIL（3 项 pass2/fail1，exit1）、`ruleoff` INCONCLUSIVE（exit3：T001 PASS、T002 INCONCLUSIVE `config_changed`、T003 PASS）、`moved` FAIL（1 fail，exit1）；退出 API 进程 exit0。独立干净 Windows 10/11 VM 端到端验收未做。 |
| A9 | EDA 扩展 v0.3.2 资产 | **v0.2.2 Release 复用同一历史资产；真实 EDA 客户端未复验** | Release 资产 `eprj3-doctor_v0.3.2.eext` 69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；扩展源码 `v0.2.0..v0.2.2` diff 为空，复用 v0.2.0/v0.2.1 同一已发布 `.eext`，不是新构建字节。包内嵌 `LICENSES/Apache-2.0.txt` 原文 10,882 B SHA256 `4822eb00…622e4` 与第三方/修改声明；历史洁净重建本地 ignored 字节 `4c6a8594…debd49bc` 因 JSZip 时间戳非确定性，非上传资产。真实嘉立创 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未宣称；复用不扩大为新验证。 |
| A10 | 当前树许可 provenance 与最终扫描 | **当前树与全部最终发行物 PASS violations=0；旧历史不清偿** | 台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁入 `verify.py --all`/CI，支持 `--all-tree --release-zips`。当前树 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、violations=0。12 个 MIT approved roots＝原 typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例（新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，非旧 easyeda 改名）；5 first-party＝drc-cases 自创合成12场景＋4 个原本项目自有最小样例。旧 10 board-shaped fixtures 292 旧文件、4 docs 闭环副本 52 文件不再保留当前树；旧 tags/附件/Git 历史/历史 rc3 PNG 未撤回、不称旧历史清偿/法律意见。最终扫描修复真实 setuptools sdist 目录成员误报（接受安全目录成员、仍拒绝 link/special；新增回归在最终 tag）：wheel37、sdist115、source ZIP1116、eext16、Win ZIP1223、解包目录1223 全部 PASS violations0。 |
| A11 | 历史 AI 归档与当前树隐私 | **冻结事实校验已建立；当前树 7/7 撤回、238/27；旧历史不撤回** | `docs/ai-runs-frozen-report-facts.json` 仅派生位号/网络/token 事实，无工程字节/模型原文复制；`scripts/validate_ai_runs.py` 对 4 个历史 fixture 用冻结事实，不拿新样例重算冒充。当前证据：7/7 脱敏条目 `privacy_withheld: true`/`original_bytes_available: false`/原因非空；`checksums.sha256` **238 项**、`archive/**` **27 文件**（24 RC3 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication` 无 raw；7 份脱敏副本独立绑定原 `new_sha256`，旧 `old_sha256` 仅历史摘要锚；门禁负向含原路径/目录/symlink、改名复制/原字节异名复现失败。旧 Git 历史/旧 tags/旧 Release 附件 raw 无法撤回，不称历史清除。 |
| A12 | 托管 GitHub Actions（发布源） | **run 50111087730 全部 8 jobs completed/success** | 发布源提交 `c27e1f0…` 的实际 run `50111087730` = completed/success：extension-verification、provenance-release-verification、pypi-metadata-verification、release-verification（ubuntu3.10/3.11/3.12、windows3.11 共4）、upstream-compatibility 全部成功。**文档回填提交推送后会另起 CI，由 lead 最终核验；不预称回填提交已通过。** |
| A13 | 公开发行与资产 | **已发布（unsigned prerelease）** | Release id `486751144`、URL 见上；5 个实际资产：wheel 293,145 B `00bc5d71…f0916`；Windows ZIP 见 A8；扩展见 A9；源码 `eprj3-doctor-0.2.2-source.zip` 16,746,939 B `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54`（最终 tag `git archive`）；`SHA256SUMS.txt` 391 B `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f`。完整哈希见 [发布状态](../RELEASE_STATUS.md)/README/发行说明。 |
| A14 | 保留边界与历史版本 | **已发布不改旧历史；本次仅文档回填** | 模型全版本未重测、不等同任何厂商官方认证；Project REAL 仍是内部研究展示、不可全量复现、正式最终 JSON 待产出、非 v0.2.2 发布验收；真实 EDA 客户端 v0.3.2 未复验、独立干净 Windows VM 未最终验收；FIX40 视频简介未改；扩展广场上架未宣称；官方 validator 本次3/3、live EDA/模型未跑、有限 DFM 不替代官方完整 DRC/实物验证。v0.2.1/v0.2.0 已发布事实与遗留风险保留，详见下文。 |

## B. 已发布 v0.2.2 资产摘要（GitHub Release 实际身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.2-py3-none-any.whl` | 293,145 | `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,293,044 | `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.2-source.zip` | 16,746,939 | `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54` |
| `SHA256SUMS.txt` | 391 | `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f` |

扩展资产为复用 v0.2.0/v0.2.1 同一已发布 `.eext`（extensions diff 为空，非新构建）；wheel/Windows/源码 ZIP/SHA256SUMS 为 v0.2.2 新上传，source ZIP 为最终 tag `git archive`。

## C. 历史已发布 v0.2.1（unsigned prerelease；仅历史，不替代 v0.2.2 结果）

- 发布身份：v0.2.1 已作为未签名 GitHub Pre-release 发布：产品基线提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`，annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`，Release id `486652121`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>，`prerelease=true`、`draft=false`；当时两 EXE 实测 `NotSigned`，不称已签名或正式稳定版。
- 历史资产：wheel `eprj3_doctor-0.2.1-py3-none-any.whl` 296,378 B `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5`；Windows ZIP `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,326,801 B `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`；扩展 `eprj3-doctor_v0.3.2.eext` 69,382 B `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`（v0.2.0/v0.2.1 同包）；source `eprj3-doctor-0.2.1-source.zip` 18,555,885 B `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c`；SHA256SUMS 395 B `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b`。
- 历史验证：冻结提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0，离线 discovered **1001** / passed **999** / skipped **2**，12 fixtures PASS、证据 ARCHIVED PASS（当时清单 244 项）；wheel 隔离安装/版本/语义通过；Windows 洁净重建两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、NotSigned、1230 清单、内置 EXE 8/8 通过。托管 CI：tag 源首次未绿仅因两处测试跨平台假设（Linux rglob 选页顺序、MIT P1 上游图片悬空 BLOB `REF_DANGLING`），不伪称 tag 自身首跑已绿；`a4dee41` tests-only 维护后 run `50098405085` 全部 6 jobs 成功。**这些仅属 v0.2.1，不替代 v0.2.2 结果。**
- 旧 v0.2.1 wheel 内嵌预发布草案长描述不改；v0.2.1 发布树当时仍有旧 easyeda 派生 11 目录/265 文件等残余、旧树仅撤 google 1 份 raw（244 项）、旧 tags/附件/Git 历史/历史 rc3 PNG 未撤回，不称旧历史已清偿；详见 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)。
- **历史 v0.2.0**：已作为 unsigned prerelease 发布，提交 `caa6932…`、tag 对象 `ccaf0dc…`、Release id `486568183`；离线 867 discovered/865 passed/skipped2，fixtures/证据 PASS，当时 EXE NotSigned；历史资产摘要与发布后维护（无运行时变化、含 CI/测试/打包）见 [v0.2.0 历史发行说明](../release/V0.2.0_RELEASE_NOTES.md)及 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)。这些历史数不套给 v0.2.2。

## D. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（未重新认证，不与 v0.2.0/v0.2.1/v0.2.2 混算） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` Pre-release 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 tag/附件未动，正文已标注被 v0.2.0 替代；旧 Windows 脏构建、未签名。 |
| 历史测试数字 | 项目方记录 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 中 642 通过、1 跳过。完整独立验收原件未公开，只属旧冻结项目方记录，不与 v0.2.0 的 867/865/2、v0.2.1 的 1001/999/2 或 v0.2.2 的 1096/1091/5 混算。 |
| 历史模型/REAL | 模型加工案例非官方认证，后续版本均未重测；历史 RC2 清单口径为 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）。Project REAL V2.1 内部研究不可全量复现、正式最终 JSON 待产出，T03/T06 只按加工引文强度。 |
| 历史许可/隐私 | 旧 v0.3.1 扩展未内嵌 Apache；v0.3.2 已发布包内嵌原文；旧 easyeda 示例、v0.2.1 旧树残余、旧 raw/附件、历史 rc3 14 张旗舰 PNG 等旧风险保留、未撤回；v0.2.2 当前树另行整改不等于旧历史清零。 |

## E. 核对命令与交付边界

```bash
python scripts/verify_evidence.py          # 当前：evidence integrity OK (238 files; compat matrix coverage/rows verified; reconciliation OK)
python scripts/verify_provenance.py --all-tree  # 当前：files_scanned=1116 unresolved=0 ... approved_roots=12 first_party_roots=5; PASS violations=0
python scripts/verify.py --all             # 发布源 c27e1f0… 干净树：实际 exit0；1096/1091/0 fail/0 error/5 skip，official 3/3，证据/provenance PASS
python docs/cc1-matrix/verify.py           # 仅 CC1 归档哈希/机械一致性；SELF-REPORTED，不补模型原始回执
```

现行口径见 [发布与证据状态](../RELEASE_STATUS.md)；正式 v0.2.2 说明见 [v0.2.2 公开发行说明](../RELEASE_NOTES.md)；历史见 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)、[v0.2.0 历史发行说明](../release/V0.2.0_RELEASE_NOTES.md)与 [CC1 历史验收记录](../final/product/ACCEPTANCE_TABLE.md)。
