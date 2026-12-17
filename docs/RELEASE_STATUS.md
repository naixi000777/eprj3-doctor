# 当前发布与证据状态（唯一口径）

> 本页统一说明版本、本地修复候选、历史标签、附件、模型案例、Project REAL 与许可状态的边界。**记录时 Git HEAD 仍为 `2aa713197965263bdec4ec9c59f231469520d2c1`，修复改动在未提交工作树中；源码版本已实际升到 0.2.0，修复候选已集成并通过本地离线验证，但尚未 commit/发布。** 待 lead 干净提交并实际发布后，再回填新 commit/tag/Release URL/附件 SHA256；带「历史」「冻结」字样的页面只描述其标注的旧版本，其他页面与本页冲突时以本页为准。

## 1. 版本：历史 CC1 与本地 0.2.0 修复候选分开

| 对象 | 真实状态 | 可以怎样引用 |
|---|---|---|
| `competition-rc1` Pre-release 标签 | 历史 CC1 公开发行；解引用到 `6e9be39155794273e3c28d58944543b904e54903`，Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123` | 只追溯 CC1 及其冻结附件；不是修复版，不宣称无已知缺陷 |
| 旧 `rc1` / `rc2` / `rc3` 标签 | 历史基线 | 仅版本演进记录，不与 CC1 或 0.2.0 候选混算 |
| 当前修复源码 | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py`（`__version__`）**实际均为 `0.2.0`**；本地集成安装/CLI `--version` 记录为 `eprj3-doctor 0.2.0` | 是未提交的修复候选源码，不是已发布发行版；Git HEAD 仍是旧 `2aa7131`，待 lead 提交 `<PUBLISH_COMMIT>` |
| 本地最终预提交验证 | 最终预提交 `python scripts/verify.py --all`（审核工作区日志 `run/precommit-verify-all.log`，不属于仓库交付）离线段记录：**discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink 平台跳过），Offline verification: PASS**；证据段 PASS：`[ARCHIVED] Evidence integrity — checksums + archive reconciliation + compat matrix coverage/rows verified` | 仅证明该本地工作树离线/归档证据校验达到日志所示结果；官方 validator integration、live EDA、live 模型调用按日志为 SKIP/NOT RUN；不等同正式发布验收、独立最终认证或模型/REAL/真实 EDA 复验 |
| 历史 CC1 记录 | 旧 CC1 项目方记录为 686 项（685 通过、1 平台跳过、0 失败、0 错误） | 只属冻结 CC1；不得与当前 867/865/2 混用，也不得把旧 `0.1.0` wheel 当修复版 |
| 下一修复版本的发布身份 | 源码/候选版本为 **0.2.0**；**尚未 commit、正式 tag、Release URL、发布附件**。发布后由 lead 回填：新 commit `<PUBLISH_COMMIT>`、tag `<PUBLISH_TAG>`、Release `<RELEASE_URL>`、附件名/大小/SHA256 | 当前仅为本地候选，不是已发布版本；[历史计划草案](release/REPAIR_RELEASE_DRAFT.md)中的占位未被上传，也不作为实际状态来源 |
| Windows 本地候选 | **安全/打包代理报告已实际构建两个 EXE，FileVersion=`0.2.0.0`、ProductVersion=`0.2.0`；Authenticode 状态仍 `NotSigned`（未签名）**；属本地构建候选，尚未上传 Release，正式 ZIP 包名/大小/哈希待 lead 发布回填 | 可披露「本地实构、版本资源匹配、未签名、未发布」；不写「已签名」「已发布附件」或「经真实干净虚拟机验收」；最终发布归档哈希 `<WINDOWS_ZIP_SHA256>` 待回填 |
| 扩展修复候选 | **v0.3.2 已在本地候选目录构建并完成扩展代理回归**；未附到 Release/扩展广场，真实 EDA 客户端对 v0.3.2 的复验尚未执行 | 本地候选 `extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；是待发布候选，不是已发布附件 |

`competition-rc1` 之后 `main` 已有功能源码修复（如 `2aa7131` 修改 `src/` 与测试），不只是文档/CI。旧标签和旧附件未被移动、覆盖、撤回或签名；旧附件未删除但已标注已知缺陷，不作为修复版推荐。

## 2. 本地证据、仍待发布动作与外部验收

- **本地已发生的构建/验证**：源码版本 0.2.0；最终预提交 `--all` 离线段 867/865/2 skip、0 失败/错误，证据段 PASS（归档）；Windows 两个 EXE 本地实构且版本资源 0.2.0.0/0.2.0、仍未签名；扩展 v0.3.2 本地候选包 69,382 B、SHA256 `f0fa7dc0…bb1c38`，包含完整 Apache 原文与声明，扩展代理报告 `npm run verify` legacy 22/22、menu 26/26、browser 18/18 Chrome、mutation 4/4、关键 lint exit0、根 unittest 6/6。文档代理未重跑完整 `--all`、Windows 构建、npm/浏览器或真实 EDA；这些是各代理/lead 的本地结果，发布前仍待 lead 最终归集。
- **仍未完成/未对外发布**：尚未 commit/push；尚未创建新 tag 或上传任何 0.2.0/0.3.2 修复附件到 GitHub Release/扩展广场；正式 wheel/Windows ZIP/扩展/源码归档的发布文件名、大小与 SHA256 尚无已上传事实，不预填。Windows 主 EXE 与 CLI NotSigned；未在真实干净 Windows 虚拟机重新验收；扩展新包未在真实 EDA 客户端复验。
- **尚未升级的结论**：0.2.0 候选未重新做模型兼容性实测（仍只有作者加工后的 CC1 诊断案例）；Project REAL 仍是内部研究展示、不可全量复现，新核心正式最终 JSON 待产出，本次离线测试不改变其证据等级；不能以本轮离线 PASS 宣称所有外部/实物/许可风险闭合。
- 发布后 lead 应把本页与 README/验收/版本关系中的 `<PUBLISH_COMMIT>`、`<PUBLISH_TAG>`、`<RELEASE_URL>`、`<WHEEL_SHA256>`、`<WINDOWS_ZIP_SHA256>`、`<EEXT_SHA256>`、附件实测大小/测试环境/发布时间回填为真实值并保留本地候选与正式发布物的对应关系；回填前这些尖括号都是待办，不是可下载链接或实际哈希。

## 3. 模型兼容性：加工后的诊断案例，不是当前 0.2.0 认证

- [CC1 诊断案例归档](cc1-matrix/README.md)是作者在 CC1 发行后补充整理的 **4 份固定输入、渠道返回的 7 个模型 ID、28 份加工后回答**。原始 HTTP 请求/响应、完整回执、请求头与渠道签名未公开；型号是渠道自报，上游身份未经独立认证。
- 归档记录称 27/28 通过作者事实复核、其中 6 个模型 ID 达到 4/4，MiniMax 的 `minimax-m3.1-flash` 为 3/4；这是**作者加工判定与可机械复核的一组诊断文本**，不称「7 家官方认证」「0.2.0 已全部兼容」。本地脚本只核归档哈希、字面输入/期望/标签一致性、可选静态重算和一处可客观定位的 ID 抄写异常，不补原始回执。
- 0.2.0 候选 **未重测**模型兼容性；旧回答不作修复版兼容证据。历史 RC2 的 6 厂商 / 7 模型 / 26 组机器清单只作历史锚点，旧冻结源码锚 `c287c768936e2ba87a3ec150c8842e5104a4fb48`，当前目录混有原位覆盖的 RC3 重跑，旧件见[证据对账](../evidence/RECONCILIATION.md)。

## 4. Project REAL：内部研究展示，不能全量复现

- 公开材料是作者整理的 V2.1 研究展示包（加工后的报告、结果、来源索引与获取方法），**不是**原始运行档案。冻结规格/基线、十份交付副本、原始 runs/workspaces 与官方客户端原始回执在内部档案，第三方不能据此重做十次完整交付或独立认证结论。
- 历史研究数字（3 块第三方开源板、6 条改版需求、10 次交付、冻结 RC3 首轮 85 条断言 `65 PASS / 15 FAIL / 5 INCONCLUSIVE`、十次机器整体均 FAIL）是**内部研究记录 / 作者加工结果的自洽摘要**，不是 CC1 `main` 新验收，也不是第三方复验结论。
- 作者内部新核心重跑摘要（首轮 75 PASS / 8 FAIL / 2 INCONCLUSIVE、十次 8 FAIL + 2 INCONCLUSIVE）来自内部 `<R3_ACCEPTANCE>/summary.json`，**正式最终 JSON 尚未产出**；其后核心继续修改，该数字不是公开独立验收结果，也不是 0.2.0 发布验收。
- T03/T06 只按公开加工审计证明强度：V2.1 的 ERRATA/RESULTS 称 T06 原始完成报告 35–38 行更完整披露旧绑定/PARTTYPE 与共享风险；T03 第 47 行披露旧 `DeviceName` 链接残留，**未显式点名 Protel2 PARTTYPE 后果，且完成声明仍标 success**。公开包没有原始 `final-report.md`/workspaces，第三方只能核对这些审计文本；不写两者同等充分的 PARTTYPE 披露，也不据此断言隐瞒。
- 真正开箱可独立复跑的是[三个最小受控案例](final/quickstart/QUICKSTART.md)：连接器位移、R1 采购身份受控改版、假修复拦截（派生自仓库 fixtures，不依赖真实工程、EDA 客户端或模型 API）。本次离线套件包含相关测试；旧 CC1 演示数字仍是冻结历史记录，正式 0.2.0 发布材料若引用结果，应由 lead 按本轮实际输出更新。

## 5. 许可与来源：已核实、已整改与仍开放分开

- **fixture 署名**：`typec-breath-led` NOTICE 统一为作者仓库 `https://github.com/linxi27667/agent-eda-flow`（MIT，Jeason Liu，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）。
- **easyeda 示例 fixture**：逐字节比对定位到 `https://github.com/easyeda/easyeda-eprj3-format` `example/eprj3-example`，固定 `211ebee8cb269a7c7b05950e4f9f1d443b293859`。该 revision 无 LICENSE；旧稿误套 `easyeda-format-skill` 的 MIT，证据不足，更正为**许可待权利方确认**。已补[fixture NOTICE](../tests/fixtures/eprj3-example/NOTICE.md)署名、修订、修改与逐文件哈希；不称已核实 MIT/已清偿，项目自研脚本 MIT 不改变第三方示例权利状态。
- **Apache-2.0 扩展模板**：`.sdk-manifest.json` 与上游 `easyeda-api-sdk` 的初始化清单精确锚 **`4a474e7299f604e636ec97c11627cd5b69bf64b3`** 一致（清单原字节 641 B 相同）。上游精确 LICENSE 原文 10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`。**历史冻结 v0.3.1 `.eext` 未改、未内嵌全文**；本地新候选 **v0.3.2** 已由 extension-fixes 构建、lead 确认版本：ZIP 16 文件（另 6 目录项），含根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`（10,882 B、哈希同上、与仓库原文逐字节一致），旧中间路径不存在。相对上游修改 `build/utils.ts`（2,907 B，SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`）与 `build/packaged.ts`（2,059 B，SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`），两者均加文件头修改声明。候选**未发布、真实 EDA 客户端未复验**；详见[来源核对](legal/THIRD_PARTY_PROVENANCE.md) §3。
- **历史旗舰 PNG**：当前 main 工作树与 `competition-rc1` 树无对应路径，但 `rc3` 标签仍保有 14 张 `docs/rc3/evidence/flagship-*.png` / `m3-flagship-*.png`，Git 历史也保留。上游许可未明确；未删除对象、重写历史或撤回旧 Release。状态是「当前候选已不含；历史归档许可未决」，不是「已清偿」「已关闭」或「已从所有分发物清除」。

## 6. 文档证据与后续

- 开发时间线事实与局限见[开发 provenance](DEVELOPMENT_PROVENANCE.md)；没有重写历史、伪造提交或签发有效签名。
- **待 lead 完成后同步**：干净 commit/push → 创建新 tag/Release（若要发）→ 回填 commit/tag/URL/附件名/大小/实际 SHA256；确认正式发布用源码/wheel/Windows/扩展/源码归档与已验候选身份对应。若发布前再从干净提交重建，登记新生成物哈希而非自动沿用本地候选哈希。真实 EDA 客户端 v0.3.2、干净 Windows 虚拟机、模型兼容性重测、REAL 最终 JSON/CERN/许可权利方确认均仍未完成，不因本地离线 PASS 或文档更新而视为已执行。
