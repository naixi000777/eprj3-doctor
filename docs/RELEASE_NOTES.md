# EPRJ3 Doctor Studio v0.2.2 公开发行说明（unsigned prerelease）

#嘉立创EDA AI生态热身赛

> **历史版本提示：** 本文仅记录已冻结的 **v0.2.2** 发布；当前版本为 **v0.4.2**，请查阅 [README](../README.md)、[ACCEPTANCE](../ACCEPTANCE.md) 与 [v0.4.2 发行说明](release/V0.4.2_RELEASE_NOTES.md)。

> **实际发布状态：** v0.2.2 已作为 GitHub **Pre-release（unsigned prerelease，未签名预发行）** 公开发行：`prerelease=true`、`draft=false`；Release id `486751144`；地址 <https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>；发布标题 `EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)`。本文是实际发布后的正式说明，不预称发布后文档回填提交的托管 CI 已绿。历史 v0.2.1 见 [v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)，历史 v0.2.0 见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)，旧 CC1 仅作历史追溯。现行口径见[发布与证据状态](RELEASE_STATUS.md)。

## 1. 版本、提交、tag 与打包元数据

- 最终发布源码提交：**`c27e1f0cbb15877b12d82a85b1dda69f6331e876`**，已推送到 `main`（含 N-01/C-R09/低风险语义/打包/许可/隐私整改与 sdist 目录成员 provenance 回归）。
- annotated tag `v0.2.2`：tag 对象 **`ed3dfad021dda8a7a6e8f45088023c6ac42dde28`**，解引用到 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`，已推送。
- 发布记录与资产不回写、不移动旧 tag `v0.2.0`/`v0.2.1`、不替换旧附件；本文档回填只记录已经发生的 v0.2.2 发布事实，不改产品源码/构建物/已上传资产。回填提交推送后会另起 CI，由发布负责人核验，不在本文预称该回填 CI 已绿。
- 源码静态版本 **0.2.2**；`pyproject.toml` `readme = "packaging/PYPI_README.md"` 使用稳定包装说明（无“尚未发布/待验证/当前阶段”等时间性状态）。从 tag 洁净克隆 `python -m build` 实构 wheel，`verify_pypi_metadata.py` PASS：Name `eprj3-doctor`、Version `0.2.2`、Requires-Python `>=3.10`、License MIT、Description-Content-Type `text/markdown`；安装后 METADATA Description 为稳定 **4768 chars**、无禁词。
- 隔离 venv `--no-index --no-deps` 安装 wheel 后导入 site-packages，`__version__`/METADATA/CLI 均 **0.2.2**；在隔离安装上新 N-01/pin/lowrisk **37 tests OK**。内部 sdist 未发布，provenance 扫 115 文件 PASS。
- 旧 v0.2.1 wheel 不改：其版本字段 0.2.1 正确，但内嵌长描述是构建时冻结的预发布草案文本，属不可变历史附件；v0.2.2 起长描述改用稳定 `packaging/PYPI_README.md`。扩展组件独立版本 v0.3.2 为复用资产（见 §2）。

## 2. 已发布资产（实际名/大小/SHA256）

下载以 [v0.2.2 Release 页面](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2) 为准；下表为实际 5 个已上传资产身份。

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.2-py3-none-any.whl` | 293,145 | `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,293,044 | `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.2-source.zip` | 16,746,939 | `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54` |
| `SHA256SUMS.txt` | 391 | `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f` |

- 扩展资产 `eprj3-doctor_v0.3.2.eext` 复用 v0.2.0/v0.2.1 的同一已发布 `.eext`：源码 `v0.2.0..v0.2.2` 的 extensions diff 为空，不是新构建字节；不伪称 v0.2.2 新扩展，也不扩大为真实 EDA 客户端 v0.3.2 已复验。真实嘉立创 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未宣称。
- `eprj3-doctor-0.2.2-source.zip` 为最终 tag 的 `git archive` 产物，不是旧候选快照；其余 wheel/Windows/source/SHA256SUMS 均为 v0.2.2 Release 新上传资产，历史 v0.2.1/v0.2.0 哈希不用于本版。

## 3. 本版内容与实际验证

- **本版内容**：N-01 基线真值/外部锚回归（有 baseline 断言只使用经完整性/外部绑定验证的 snapshot 为 before 真值，runtime 仅诊断；无 baseline 声明外部锚时 runtime before 须匹配；采购身份仅 full 外部绑定可信，否则 INCONCLUSIVE/`baseline_full_anchor_required`；合法 ruleoff `config_changed` 与真篡改 ERROR 保持）；C-R09 引脚确认精度（仅 definite/internal/NC/set contradiction 或 multiset mismatch 确认错接，完整互换+第三悬空等保持 INCONCLUSIVE）；P2 `fix_contract` 投影 v4 纳入逻辑 `board_uuid`/`raw_board_uuid`、非有限坐标 INCONCLUSIVE/ERROR、物料量纲矛盾 `snapshot_semantic_inconsistency`；许可 provenance 与 7/7 隐私撤回、稳定 wheel 长描述。**可选 BOM 归一未实施，继续保持保守拆行**，不声称该增强已实现。
- **本地最终提交干净树全量（`c27e1f0…`）**：`python -X utf8 scripts/verify.py --all` **exit 0**；离线 discovered **1093** / passed **1088** / failed **0** / errors **0** / inconclusive **0** / skipped **5**（无 EDA、两扩展本机产物需先构建、两符号链接环境）；official-validator **3/3 passed**；合计 discovered **1096** / passed **1091** / failed/errors 0 / skipped **5**；**12 fixtures 全 PASS**；证据段 ARCHIVED PASS（清单 **238 项**）；provenance PASS（`files_scanned=1116`、unresolved=0）。live EDA/付费模型调用未运行，官方 validator 本次 3/3。
- **独立干净克隆复验（同提交）**：全量 exit 0：离线 discovered 1093 / passed 1086 / failed 0 / errors 0 / skipped 7（另两扩展集成因干净克隆无 `node_modules`/构建产物跳过），official-validator 3/3、证据/provenance PASS；与本地有预处理环境的 skipped 5 差异如实保留。
- **新增专项共 92 项**：N-01 `test_v022_baseline_trust` 14、C-R09 `test_v022_pin_classification` 9、低风险 `test_v022_lowrisk` 14、隐私 `test_v022_privacy` 17、provenance `test_v022_provenance` 27、打包 `test_v022_packaging_metadata` 11；v0.2.2 离线测试总数比 v0.2.1 +92。低风险专项含已实施清理，不等于所有可选增强都改动。
- **前端与扩展**：真实 Chrome 原套件 13/13、v0.2.1 diff 8/8 通过；扩展源码未改，本地 `npm run verify` 通过：legacy 22/22、menu 26/26、Chrome 18/18、mutation 4/4、key lint 通过。
- **最终 provenance 扫描**：修复真实 setuptools sdist 目录成员误报后，脚本接受安全目录成员、仍拒绝 link/special（新增回归，已在最终 tag）；wheel 37、sdist 115、source ZIP 1116、eext 16、Win ZIP 1223、解包目录 1223 全部 PASS violations=0；`verify_provenance.py --all-tree --release-zips` 最终复核 PASS，当前树台账 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`。
- **Windows 洁净重建**：从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` core `0.2.2`、`build_tag=release-0.2.2`、`head_commit=c27e1f0…`、`working_tree_dirty=false`、`dirty_files=[]`、inputs 59、`input_fingerprint=da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**NotSigned / timestamped=false**。构建生成 1222 文件 SHA256，独立 `verify_build.py` 核验输入/manifest/package SHA/ZIP 一致；含 SHA 扫描 1223 文件 provenance PASS。
- **发布 EXE 实际 API 8/8**：实际启动发布 EXE `--no-window` API：health version `0.2.2 · release-0.2.2`、headless build head `c27e1f0…`；8/8 视图符合预期：`material error` FAIL（7 项 pass6/fail1，exit1）、`material fixed` PASS（7/7，exit0）、`material compare` PASS（7/7，exit0）、`connector compare` FAIL（2 项 pass1/fail1，exit1）、`connector before` PASS（2/2，exit0）、`fakefix deleted` FAIL（3 项 pass2/fail1，exit1）、`ruleoff` INCONCLUSIVE（exit3：T001 PASS、T002 INCONCLUSIVE `config_changed`、T003 PASS）、`moved` FAIL（1 fail，exit1）；退出 API 进程 exit0。
- **托管 GitHub Actions（发布源）**：对发布源提交 `c27e1f0…` 的实际 run **`50111087730` = completed/success**，全部 **8 个 jobs** 成功：`extension-verification`、`provenance-release-verification`、`pypi-metadata-verification`、`release-verification`（ubuntu 3.10/3.11/3.12、windows 3.11 共 4）、`upstream-compatibility`。本文档回填提交推送后会另起 CI，由 lead 最终核验；不预称回填提交已绿。

## 4. 当前树许可、历史风险与隐私边界

- **许可 provenance（当前 v0.2.2 发布树）**：台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；门禁 `scripts/verify_provenance.py` 已接入 `verify.py --all`/CI，支持 `--all-tree --release-zips`。当前树 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`。12 个明确 MIT approved roots＝原 `typec-breath-led`、`mit-example`＋10 个由 `mit-example` 原创性再派生的新样例（good-board、dfm-annular、dfm-clearance、dfm-testpoint、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net、multiboard-scope；新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，不是旧 easyeda 数据改名）；5 个 first-party roots＝`drc-cases` 自创合成 12 场景＋4 个原本项目自有最小样例（client-native-minimal、nc-minimal、real-boundary-fragmented-outline、real-boundary-malformed-fields）。旧 10 board-shaped fixtures 292 旧文件、4 docs 闭环工程副本 52 文件不再保留当前树；`docs/closed-loop` 保留派生脚本/报告/哈希，`docs/rc2-closed-loop` 由脚本临时重建。最终发行物复扫 PASS 见 §3。
- **历史 AI 归档**：`docs/ai-runs-frozen-report-facts.json` 仅保存派生位号/网络/token 事实，无工程字节/模型原文复制；`scripts/validate_ai_runs.py` 对 4 个历史 fixture 用冻结事实，不拿新派生样例重算冒充旧输出；历史模型/矩阵非 v0.2.2 重测或官方认证。
- **证据隐私（当前树）**：v0.2.1 已撤回 google raw（当时 244 项）后，v0.2.2 再撤回另 6 份：**7/7** 脱敏条目全部 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`；当前 `evidence/checksums.sha256` **238 项**、`evidence/archive/**` **27 文件**（24 个 RC3 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication/` 无 raw；7 份当前脱敏副本独立绑定原 `new_sha256`，旧 `old_sha256` 仅历史锚。门禁正负回归含原路径/目录/symlink、改名复制/原字节异名复现失败、`--write` 门禁。细则见 [evidence/README.md](../evidence/README.md)与[证据对账](../evidence/RECONCILIATION.md)。
- **旧历史不撤回/不清零**：v0.2.0/v0.2.1 已发布 tags、Release 附件、旧源码包/缓存与 Git 历史对象仍可能含旧 easyeda 样例/旧派生/旧 raw；v0.2.1 旧树当时有 11 个旧派生目录/265 文件等许可残余、仅撤回 google 1 份 raw；历史 `rc3` 标签仍有 14 张未明确许可旗舰 PNG。未改旧 tag、未撤回旧 Release、未重写历史或下架，不称“旧历史已清偿/所有风险清零/已从所有归档清除”；本页是工程事实，不是法律意见。旧 v0.2.1 wheel 内嵌预发布草案长描述不改。
- **旧扩展模板事实**：v0.3.2 `.eext` 含 Apache-2.0 原文/声明；旧 v0.3.1 未内嵌；v0.3.2 历史洁净重建本地 ignored 新字节 `4c6a8594…debd49bc`（非上传资产）与上传资产 f0fa… 不同。v0.2.2 复用同包不是新构建/新客户端验证；模板许可内嵌不等于其他许可/法务全部确认。

## 5. 明确保留的限制与未完成项（发布不消除）

1. **unsigned prerelease**：v0.2.2 两 EXE 实测 `NotSigned`、`timestamped=false`；签名不作为本轮目标/成果，不称已签名、正式稳定版或全部/独立验收完成。
2. **真实 EDA 客户端 v0.3.2 未复验**：v0.2.2 Release 复用 v0.2.0/v0.2.1 同一 `.eext`（extensions diff v0.2.0..v0.2.2 为空）；未在真实嘉立创 EDA 客户端重装验证 v0.3.2，旧 v0.3.1 V4.1.123 记录不套给新包；扩展广场上架未由本仓库宣称。
3. **未做独立干净 Windows 10/11 虚拟机最终验收**：已完成从 tag 洁净重建、版本资源/签名实测、包完整性/manifest/ZIP/哈希及发布 EXE API 8/8，但不替代独立干净 VM 完整端到端验收。
4. **v0.2.2 未重测模型兼容性**：CC1 后 4 输入/28 份加工回答是作者经第三方渠道调用后整理的诊断案例，原始回执/签名未公开、型号为渠道返回名，**不等同任何厂商官方认证**；不称官方认证、全部兼容或通用准确率。
5. **Project REAL 正式最终 JSON 待产出**：V2.1 内部研究展示、不可全量复现；内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收或 v0.2.2 发布验收。T06 披露较完整、T03 第 47 行仅较弱披露旧 DeviceName 且未点名 PARTTYPE、声明仍 success，原始报告未公开，只按加工引文强度，不据此作全量认证或隐瞒判定。
6. **许可仍未对旧历史闭合，不称全部清偿**：当前 v0.2.2 树按台账/门禁 unresolved=0、12 MIT approved roots/5 first-party、旧 292/52 副本不再当前树；但旧 v0.2.0/v0.2.1 tags/附件/Git 历史旧样例、旧 raw 与历史 rc3 14 张 PNG 未撤回、未重写历史；旧权利方未确认，不是法律意见；`rc3` PNG 未清偿，P01/P03 强互惠设计源不分发。
7. **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，未更新为 v0.2.0/v0.2.1/v0.2.2；不把历史视频当作新版本签名/模型重测/全部验收证据。旧 CC1 `competition-rc1` Release id `485689953` 原 tag/附件未撤，正文已加历史声明；旧 CC1 686/643 等仅历史，不与 v0.2.2 的 1096/1091/5 或 v0.2.1 的 1001/999/2 混算。
8. **可选 BOM 归一未实施**：继续保持保守拆行，不把未实施增强写成已交付；官方 validator 本次 3/3、live EDA/模型调用未跑，有限离线 DFM 不替代完整官方 DRC/实物验证。

## 6. 现行入口与历史材料

- 现状与资产身份唯一口径：[发布与证据状态](RELEASE_STATUS.md)；验收台账：[ACCEPTANCE](../ACCEPTANCE.md)；版本关系：[VERSION_RELATIONS](final/product/VERSION_RELATIONS.md)。
- 历史材料：[v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)、[v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)、[CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](final/product/ACCEPTANCE_TABLE.md)、[CC1 加工诊断案例归档](cc1-matrix/README.md)。
- 本文档回填不改源码/构建物/evidence/tag/附件；回填提交的托管 CI 由 lead 推送后核验，文档不预称回填 CI 已通过。
