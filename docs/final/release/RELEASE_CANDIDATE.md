# EPRJ3 Doctor Studio — CC1 历史 Pre-release 记录（不是修复版发行）

> **历史状态（整改后）：** 本页只记录 CC1 冻结项目方验收与旧 Pre-release `competition-rc1`，不是当前 main 状态，也不是新修复版说明。现行口径仅以[发布与证据状态](../../RELEASE_STATUS.md)为准。
> **历史发行身份：** 解引用提交 `6e9be39155794273e3c28d58944543b904e54903`；Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧记录称公开源码 1253 文件。
`main` 在旧标签之后已有修复提交 `2aa7131`、`3e7e73b`、`d59c207`、`e397c12`、`1012499`。**当前源码为 v0.2.2 代码/合规整改候选，尚未发布**（静态版本 0.2.2，无 v0.2.2 tag/Release/最终资产/最终全量或 CI 结论，待 lead 收尾回填），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.2 整改与候选说明](../../RELEASE_NOTES.md)。历史 **v0.2.1** 已作为 unsigned prerelease 发布（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id486652121，正式历史说明见 [v0.2.1 历史公开发行说明](../../release/V0.2.1_RELEASE_NOTES.md)）；历史 **v0.2.0** 已发布（产品基线 `caa6932…`、tag 对象 `ccaf0dc…`、Release id486568183，见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)）。v0.2.0 发布后先有文档回填，随后 CI/测试/打包维护无运行时变化、含 CI/测试/打包维护（不只是 docs-only），不移动旧标签、不替换旧附件；之后进入含运行时修复的 v0.2.1 并发布。旧 `competition-rc1` Release id485689953 原 tag/附件未动，正文已加历史/缺陷/替代声明。v0.2.1 历史遗留（旧 easyeda 旧树 11 目录/265 文件、旧 wheel 草案长描述、旧 raw、历史 rc3 PNG）未追改；v0.2.2 当前树台账/门禁 `--all-tree` 1116 扫描/unresolved=0、12 approved roots、5 first-party，旧 292/52 副本不再保留当前树；隐私 7/7 撤回、238/27；旧 tags/附件/Git 历史未撤回、不称旧历史清除。模型/REAL 降级、真实客户端/干净 VM/FIX40 等未完成；不称 v0.2.2 已发布或全部/独立验收完成。

## 1. 发行身份

- 产品名：**EPRJ3 Doctor Studio**
- 宣传语：**AI 帮你改板，Doctor 帮你验板。**
- 产品候选：`competition-candidate-1`
- 公开预发行标签：`competition-rc1`（[GitHub Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)）
- 构成：RC3 公开基线 + 已验收 Windows 便携版 + 可靠性核心 + EDA 扩展 v0.3.1 源码与包 + Project REAL V2.1 证据 + 公开发行文档与许可材料。
- 验收决定：冻结产品功能，以 Pre-release 公开；不宣称 1.0 稳定版。组件版本独立，见[版本关系](../product/VERSION_RELATIONS.md)。

## 2. 版本与哈希

| 组件 | 版本/标识 | 身份锚 |
|---|---|---|
| 公开历史基线 | `rc3` | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`，src tree `799e7b03…` |
| CC1 公开发行 | `competition-rc1` | commit `6e9be39155794273e3c28d58944543b904e54903`；Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123` |
| Python wheel | `eprj3-doctor 0.1.0` | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f` |
| Windows 便携版 | build_tag `competition-candidate-1` | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| EDA 扩展 | `v0.3.1` | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39` |
| Project REAL 证据包 | `v2.1` | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137` |
| CC1 公开源码 ZIP | `eprj3-doctor-competition-candidate-1-r3-public-source.zip`，1253 文件 | `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce` |
| 冻结源码快照（去 `.git` 指针） | `competition-candidate-1-source-no-git.zip`，1281 文件 | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5` |
| 统一候选源码指纹 | 产品 145 / 构建 314 / 样例 432 文件 | 产品 `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`；构建 `a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`；样例 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498` |

公开候选副本仅做文档/证据脱敏、内部记录移除与公开材料补充，**产品源码指纹、样例指纹和四个冻结二进制保持原值**。文档清理会改变构建输入指纹，变化原因与前后对照见公开发行交付清单。公开源码 ZIP 与 Git 检出树的产品指纹差异仅来自 46 个文本文件的换行规范化，详见[版本关系](../product/VERSION_RELATIONS.md)。

## 3. CC1 历史验收记录（项目方记录，本次未重跑/独立重新认证）

- **独立测试**：683 项离线 + 3 项官方格式集成 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**（2026-12-17，本机 Windows / Python 3.11.9）。
- **GitHub Actions**：发行后修复 Python 3.10 验证工具兼容性，五个 job 成功（Ubuntu 3.10/3.11/3.12、Windows 3.11、upstream-compatibility）；各 runner 为 686 discovered / 681 passed / 5 environment-skipped / 0 failed。
- **核心**：可靠性第三轮通过；信任锚反例（替换、删除、重算、降级、错目标）全部阻断；CLI/MCP 的退出码、错误输入中文提示与 13 个只读 MCP 工具已验证。
- **Windows 便携版**：ZIP 1230 项内容哈希全过；74 项本机 WebView2 DOM 回归 0 失败；独立验收复核四外部工程 CLI 对照、八视图、并发实例、报告与退出。**未在干净 Windows 虚拟机复验。**
- **EDA 扩展**：v0.3.1 包校验通过，真实客户端 V4.1.123 历史验收覆盖 R1 物料错误与定位回读。独立重建按源码形态区分：发行源码 ZIP 的原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 差异，规范化后内容一致。ZIP 容器 SHA256 因时间戳等元数据不同而不同，比较单位是逐 entry 内容哈希；冻结 `.eext` 未改。最终独立验收未重新安装到客户端。
- **Project REAL（旧记录/内部研究）**：V2.1 展示包 24/24 是作者历史核查记录，不是公开可全量复现的独立验收；内部新核心重跑摘要 75 PASS / 8 FAIL / 2 INCONCLUSIVE、十次 8 FAIL + 2 INC 的来源是内部 summary，**正式最终 JSON 待产出**且 main 核心已再变，不称新核心最终验收。详见[内部对照记录](../evidence/RELIABILITY_COMPARISON.md)。
- **多模型兼容性（降级为加工案例）**：CC1 发行后补充的是作者经第三方中转/渠道调用后整理的加工答案；渠道返回七个模型 ID，作者记录 28 份回答、27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 含可机械复核的 ID 抄写差异）。公开包没有原始 HTTP 回执/请求头/渠道签名，上游身份未认证；**不等同官方认证，v0.2.0 与 v0.2.1 均未重测**，不称「六家全部通过/已兼容最新版」。本地脚本只核归档完整性/字面输入与标签一致性/有限 ID 探针并有明确局限，见 [CC1 案例归档](../../cc1-matrix/README.md)与[证据对账](../../../evidence/RECONCILIATION.md)。

## 4. 已知边界

1. 干净 Windows 10/11 虚拟机端到端验证未执行。
2. Windows 便携版与 EDA 扩展没有完整端到端联动；扩展是轻量独立检查层，未内置伴随服务。
3. 离线检查不替代官方完整 DRC，不证明实物电气正确性，不提供完整电路仿真，不支持全部 EDA 格式。
4. 采购权威判定仅覆盖冻结快照内 3 条贴片电阻；其余料号待核实，不猜测电气参数。
5. 旧基线/旧规格迁移是预期保护行为，不静默 PASS；需重建 v2 基线或补齐 `full_sha256` 外部锚。
6. Project REAL 是内部研究展示，第三方规格/基线、交付、原始 runs/官方回执未公开，不能全量复现十次；T03/T06 披露仅按加工审计引文强度（T03 较弱、未点名 PARTTYPE），不称最终新核心验收。
7. 旧 CC1 Windows 二进制未签名，脏构建披露见前；CC1/v0.2.0/v0.2.1 发布时旧 easyeda 示例/派生风险为历史遗留，旧 v0.3.1 未内嵌 Apache。v0.2.2 当前树已按机器台账/门禁 `--all-tree`（1116 扫描/unresolved=0、12 approved MIT roots、5 first-party）原创性再派生/迁移，旧 292 旧文件/52 闭环副本不再保留当前树；旧 v0.2.1 旧树 11 目录/265 文件、旧 tags/附件/Git 历史、rc3 14 张旗舰 PNG 未撤回、不称旧历史清偿；`--release-zips` 待最终构建；非法律意见。v0.2.2 目标 unsigned prerelease，签名/构建/最终验证待发布回填。详见[第三方来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)与[许可审计](../../legal/THIRD_PARTY_LICENSES.md)。

## 5. 历史公开发行记录（本次未更新线上 Release）

- GitHub 仓库与 `competition-rc1` Pre-release 已公开，发行附件可通过 [Release 附件页](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)取得。
- 正式主视频 V2.1 已在 [B 站](https://www.bilibili.com/video/BV1BFmozxEVS/)公开；社区短片 V2.1 已制作并锁定。
- 发行后补充的加工诊断案例在 [docs/cc1-matrix](../../cc1-matrix/README.md)（非官方认证/未重测修复版）。
- EDA 扩展附件已随 Release 提供；扩展广场审核、技术文章审核与正式赛事申报属于外部流程，以对应平台实际状态为准，本仓库不将其表述为必然已上架或已提交。
- 上述「功能保持冻结」只描述当时发行阶段，不代表其后 main 现状；后续已有源码修复与 v0.2.0、v0.2.1 发布（v0.2.1 提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id486652121）；当前 main 为 v0.2.2 整改候选，尚未发布，最终身份/资产待 lead 冻结回填，不复用 CC1 身份、哈希或验收结论。

## 6. 参赛话题

#嘉立创EDA AI生态热身赛
