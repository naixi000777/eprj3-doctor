# 当前发布与证据状态（v0.2.1 开发候选，尚未发布）

> **当前状态：v0.2.1 是开发中的 unsigned prerelease 候选（未签名预发行草案），尚未打 `v0.2.1` tag、尚未创建 GitHub Release，也没有可声称已发布的 v0.2.1 wheel、Windows ZIP、扩展附件或实测哈希。** `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 已升到 **0.2.1**；拟议发布身份是 **unsigned prerelease**，签名不列为 v0.2.1 目标。最终提交、构建产物、全量验证数、tag/Release 身份与资产摘要由 lead 在候选冻结并实际发布后回填，本页不提前宣称已发布、已签名、全部验收完成或 v0.2.1 已通过全量验证。

## 1. v0.2.1 当前开发/候选口径

| 对象 | 当前可核事实 |
|---|---|
| 源码版本 | `pyproject.toml` 的 `[project].version` 与 `src/eprj3_doctor/__init__.py` 的 `__version__` 均为 **0.2.1**（开发候选）；版本号写入不等于已构建 wheel 或已发布。 |
| 包内元数据 / CANDIDATE | 打包源 `packaging/windows/docs/CANDIDATE.txt` 已按 **v0.2.1 unsigned prerelease 发布包**口径维护：不再使用“0.2.0 修复候选、尚未公开发布”的旧占位文字，版本指向 0.2.1、`release-0.2.1`，仍明确未签名、非正式稳定版。生成 wheel 时 METADATA 版本由源码版本派生，预期为 0.2.1；**当前尚未声称已有冻结构建，包内 METADATA/CANDIDATE、FileVersion/ProductVersion 与附件哈希须在冻结构建后实测回填。** 包内文字本身不构成已公开发行证明。 |
| 发布状态 | 无 `v0.2.1` tag、无 Release URL、无 GitHub Release id、无已上传附件、无 v0.2.1 最终 SHA256。候选草案见 [v0.2.1 候选发行说明](RELEASE_NOTES.md)；实际发布事实仍由 lead 回填。 |
| 候选修复范围 | 计划纳入：多板语义 Diff 的作用域身份与全几何检漏；非法载荷 schema 隔离与 DELETE_DOC 高低票归并；堆叠引脚完整状态/NC/歧义优先级与未知量纲；关规则演示 `config_changed` 与基线信任分离；BOM 分组、同 `board_uuid` 多 PCB 物理文档隔离与固定规则 id；Studio 多板 Diff 分组与键盘可访问性；文档/证据归档隐私；新增明确 MIT 派生示例并删除旧 easyeda 独立目录（旧同源派生残留仍待处置，见 §1.2）。以上是候选开发内容，不把开发项提前写成已发布版本的全量验收结论。 |
| 签名非目标 | v0.2.1 目标是 unsigned prerelease；代码签名不是本轮目标。未对任何未构建的 v0.2.1 EXE 预称 `NotSigned` 实测结果；若最终构建产物仍无受信签名，只在实测后如实记录，不称已签名或正式稳定版。 |
| 维护线变更性质 | v0.2.0 已发布资产之后，`a006af0` 是文档回填；随后 `4cdbfb1`/`63649b2`/`f318d60` 等 CI、测试与打包可移植性维护**无运行时变化、含 CI/测试/打包维护，不改已发布资产**，不能概括为“发布后仅 docs-only”。当前 main 已进入含运行时修复的 v0.2.1 开发候选，更不是 docs-only 发布。已发布 v0.2.0 tag/资产保持固定。 |

### 1.1 验证口径（不预填 v0.2.1 结果）

- 当前文档代理可独立实测的是文档/证据隐私相关校验与测试；具体输出在收尾回报与最终冻结记录中留存。**本文不把专项测试通过写成 v0.2.1 全量 `verify.py --all` 通过。**
- v0.2.1 的最终全量离线数、fixtures、证据段、wheel 隔离安装/METADATA/CLI、Windows 洁净重建与版本资源、实际附件摘要尚未在本文记账为 PASS；由 lead 在最终冻结后按真实执行结果回填。任何未执行的 live EDA 客户端、付费模型调用或独立干净 Windows 虚拟机验收继续记 SKIP/NOT RUN，不伪造回执。

### 1.2 模型、Project REAL、许可与视频的现行边界

- **模型兼容性保持降级**：公开的 CC1 加工诊断案例仍是作者经第三方渠道调用后整理的记录（4 输入、渠道返回 7 个模型 ID、28 份加工回答；作者记录 27 份符合其判据、6 个模型 ID 归档 4/4、MiniMax 3/4，M2 有可机械复核的对象 ID 抄写异常）。原始 HTTP 请求/响应、完整回执、请求头与渠道签名未公开，型号只是渠道返回名，**不等同任何厂商官方认证**。**v0.2.0 发布前/后及 v0.2.1 开发/候选均未重测模型兼容性**；旧案例不构成 v0.2.0 或 v0.2.1 兼容性认证。历史 RC2 机器清单旧冻结源码锚为 `c287c768936e2ba87a3ec150c8842e5104a4fb48`，当前 `docs/ai-runs` 的混合版本归档只作旧证据，混合口径见[证据对账](../evidence/RECONCILIATION.md)，详见 [CC1 案例归档](cc1-matrix/README.md)。
- **Project REAL 保持降级**：仍是内部研究展示，不可全量复现。冻结规格/基线、十份交付副本、原始 runs/workspaces、官方原始回执未公开；历史 RC3 首轮 65/15/5、十次机器均 FAIL 属内部研究摘要；作者内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 来自内部 summary，**正式最终 JSON 待产出**，既非独立最终验收，也非 v0.2.0 发布验收或 v0.2.1 候选验收。T03/T06 只按公开加工审计引文强度：T06 较完整披露旧绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行仅较弱披露旧 `DeviceName` 链接残留，未显式点名 Protel2 PARTTYPE 后果且完成声明仍 success，原始报告未公开；不写两者同等充分披露，也不据此断言隐瞒。三个仓库 fixture 最小受控案例可独立复跑，与 REAL 十次实验分开。
- **第三方许可（v0.2.1 未关闭风险）**：`typec-breath-led` 来源为作者仓库 `https://github.com/linxi27667/agent-eda-flow`（MIT，Jeason Liu，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）。许可证专项代理已删除旧 `tests/fixtures/eprj3-example` 独立目录、新增明确 MIT 派生 `tests/fixtures/mit-example` 并更新引用；**但逐 SHA256 审计发现当前树仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可的旧样例逐字节相同且无 NOTICE**：`good-board/project` 与 `dfm-testpoint` 各 13，`dfm-annular`/`dfm-clearance`/`sch-pcb-mismatch`/`silk-over-pad`/`no-outline`/`dup-refdes`/`floating-net` 各 12，`drc-cases` 12 子场景 144，`multiboard-scope` 约 11+。**当前公开样本仅 `typec-breath-led`（MIT）与 `mit-example`（MIT 派生）来源已确认；上述残余派生仍待权利方确认/重派生，属 v0.2.1 未关闭的许可风险，不写“全部替换/许可清零/已清偿”**，明细见[第三方声明](../THIRD_PARTY_NOTICES.md)、[来源事实](legal/THIRD_PARTY_PROVENANCE.md) §2.2 与[许可审计](legal/THIRD_PARTY_LICENSES.md)。Apache-2.0 模板初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；已发布 v0.2.0 扩展包内嵌原文是历史已上传包事实，不代表 v0.2.1 新包已构建或验证。
- **历史旗舰 PNG 未清偿**：`rc3` 标签仍保有 14 张未明确许可的 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 历史保留；当前候选未包含这些图不改变旧标签/历史归档风险，未撤回旧归档、未重写历史，不称“已清偿/已从所有归档清除”。
- **FIX40 视频简介未改**：B 站历史视频仍保留原发布素材，视频简介中的旧口径/版本说明未随 v0.2.0 或 v0.2.1 文档修改；不把视频当作新版本签名、模型重测或全部验收证据。

## 2. 已发布事实：v0.2.0（unsigned prerelease，历史基线）

> 以下均为已经发生的 v0.2.0 发布事实，不回写、不移动或替换。当前工作树的 0.2.1 开发候选不改变 v0.2.0 资产身份。

- **v0.2.0 修复候选已作为未签名 GitHub Pre-release 公开发行。** 产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`；annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用到该提交；GitHub Release `id=486568183`：<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，`prerelease=true`、`draft=false`。发布身份是 unsigned prerelease：当时 Windows 两个 EXE `NotSigned`，不称正式稳定版、已签名或全部独立验收完成。
- **发布后维护事实**：`main` 先有 `a006af0` 的文档回填，再有 `4cdbfb1`/`63649b2`/`f318d60` 等 CI、测试与打包可移植性维护（无运行时变化、无已发布资产变化）；随后进入当前 v0.2.1 开发候选。原“发布后仅 docs-only”的旧表述已由本页更正。历史扩展 **v0.3.2 已随 v0.2.0 Release 发布**（历史附件 digest 见上表）；v0.2.1 尚无新扩展附件发布事实。
- **v0.2.0 已发布资产（历史 GitHub API 实际身份）**：

| 资产 | 大小（字节） | SHA256 / API digest |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- **v0.2.0 历史验证记录（不套给 v0.2.1）**：最终预提交 `python scripts/verify.py --all` 当时记录离线 discovered **867** / passed **865** / failed 0 / errors 0 / inconclusive 0 / skipped **2**（symlink），`Offline verification: PASS`；fixtures 全 PASS；证据段 PASS。官方 validator integration 因缺 `validate-source.js` 为 SKIP，live EDA/模型未执行。这是 v0.2.0 冻结前本地记录，不证明 v0.2.1 当前状态。
- **v0.2.0 历史打包记录**：从 `caa6932…` 洁净重建的 `_build_info.json` 记录 `dirty=false`、`dirty_files=0`、`core=0.2.0`、`tag=release-0.2.0`、`input_fingerprint=83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两个 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、`NotSigned`，历史包内 1230 文件哈希通过。v0.2.0 wheel 隔离 venv 曾实测 `__version__`/METADATA/CLI 为 0.2.0；v0.2.0 扩展包结构/许可内嵌/自动化回归由对应代理记录。以上均为 v0.2.0 历史，不是 v0.2.1 已构建/已通过证据。
- **旧资产与旧标签（仅历史追溯）**：旧 `competition-rc1` Release `id=485689953`、旧 tag `competition-rc1`（解引用 `6e9be39155794273e3c28d58944543b904e54903`）及旧附件保持历史原样；正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明。v0.2.0 扩展本地洁净重建字节 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc` 只是历史本地 ignored 新字节（JSZip 写入当前时间戳使 ZIP 时间戳非确定性），不是已上传附件哈希，也不是 v0.2.1 新包。历史细节见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。

## 3. 当前证据完整性与发布前门禁

- `python scripts/verify_evidence.py`：核对当前受管证据的 SHA-256 清单、矩阵覆盖/行元数据与 `evidence/reconciliation.json` 账本。v0.2.1 隐私修复后当前归档不保留含未脱敏本机用户目录路径的 raw 原件；该条历史原始字节摘要仍保留在 legacy/账本中作历史锚，不伪称为当前可取得原件。规则见 [evidence/README.md](../evidence/README.md)与[对账记录](../evidence/RECONCILIATION.md)。
- `python scripts/build_compat_manifest.py --check`：按真实归档复算当前兼容矩阵；旧矩阵快照仅在 `evidence/archive/legacy/` 归档。
- `python scripts/verify.py --all`：最终候选门禁由 lead 在冻结前统一执行并回填；历史 v0.2.0 数不当作 v0.2.1 数。

## 4. 仍开放的边界（发布前不扩大宣称）

- v0.2.1 未发布，未签名是目标选择而非已完成签名；真实 EDA 客户端 v0.3.2（以及此后新扩展包）复验未执行；未做独立干净 Windows 虚拟机最终验收。
- v0.2.1 未重测模型兼容性；Project REAL 正式最终 JSON 待产出、不可全量复现；历史旗舰 PNG 与旧 rc3 归档未清偿；FIX40 视频简介未改；扩展广场上架不由本仓库宣称。
- 有限离线 DFM 不替代官方完整 DRC，不保证完整电气/实物正确；外部环境未提供的 validator/live 项只记 SKIP/NOT RUN。

#嘉立创EDA AI生态热身赛
