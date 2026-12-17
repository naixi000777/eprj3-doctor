# 版本关系与发布命名（CC1 历史 + 0.2.0/0.3.2 本地候选）

> **状态口径（记录时）：** 源码版本已实际升 **0.2.0**，修复候选已集成并通过本地离线验证（867 discovered / 865 passed / 2 skipped，0 failed/errors）；Windows 两个 EXE 已本地实构（版本资源 0.2.0.0/0.2.0，NotSigned），扩展本地候选 v0.3.2 已内嵌许可原文并自测。全部仍在未提交工作树，**尚未 commit/push、未上传新 tag/Release 附件、未发布**；正式 commit/tag/URL/归档哈希待 lead 完成后回填。现行唯一入口为[发布与证据状态](../../RELEASE_STATUS.md)；旧 CC1 标签/附件保持冻结历史，不被本次修改。

## 1. 版本身份与组件关系

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 历史 CC1 项目 | `competition-candidate-1` | 只对应旧冻结源码快照与历史发行附件，不是 0.2.0 候选 |
| 历史公开标签 | `competition-rc1` | GitHub Pre-release；解引用 `6e9be39155794273e3c28d58944543b904e54903`，Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；不移动、不改附件 |
| 当前本地修复候选 | 源码 **0.2.0**；Git HEAD 记录时仍 `2aa7131`，修复在未提交工作树 | 尚未形成正式发布 commit/tag/Release；正式 `<PUBLISH_COMMIT>`/`<PUBLISH_TAG>` 待 lead 回填 |
| Python 包 | **本地源码/集成安装 `eprj3-doctor 0.2.0`** | `pyproject.toml`、`src/eprj3_doctor/__init__.py` 均实际 0.2.0，本地安装/CLI `--version` 记录为 0.2.0；正式上传 wheel 的最终文件名/大小/SHA256 `<WHEEL_SHA256>` 待发布回填，不拿旧 0.1.0 wheel 充当候选 |
| Windows 便携版 | 本地构建候选 **0.2.0** | 安全/打包代理报告两个 EXE 已本地实构，FileVersion `0.2.0.0`、ProductVersion `0.2.0`；`Get-AuthenticodeSignature` 状态 `NotSigned`，仍未签名；未上传正式 ZIP，归档身份待回填 |
| 嘉立创 EDA 扩展 | 历史冻结 `v0.3.1`；本地候选 **`v0.3.2`** | v0.3.1 旧包未内嵌 Apache 全文；v0.3.2 本地候选 `extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`，包内嵌原文/声明、版本三处一致、扩展代理回归报告通过；尚未上传 Release/扩展广场、真实 EDA 客户端 v0.3.2 复验未执行 |
| Project REAL 研究展示 | 冻结 `v2.1`；新核心正式最终 JSON 待产出 | 内部研究加工展示包，不可全量复现，不是 0.2.0 验收/发布物；旧 RC3/RC2 材料保留原标注 |

这些版本是组件身份：修复候选源码版本 0.2.0、扩展候选 v0.3.2、历史 REAL v2.1 各自独立；对外产品名仍 EPRJ3 Doctor Studio。**版本号/组件已实际改动与「已上传/已发布」是两件事**，未回填的发布字段一律保持待办。

## 2. 历史 CC1 冻结身份锚（仅追溯，不是 0.2.0 哈希）

旧发行清单记录的冻结产物 SHA256/大小：Windows ZIP `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`（20,140,015 B）；wheel `eprj3_doctor-0.1.0-py3-none-any.whl` `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f`（243,861 B）；扩展 `eprj3-doctor_v0.3.1.eext` `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`（59,875 B）；Project REAL `Project-REAL-Evidence-v2.1.zip` `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`（109,535 B）；旧候选快照 `2ba4ba5d…`（1281 文件，去 `.git`）。这些只证明旧附件身份，**不是 0.2.0/0.3.2 的实际归档值**。

- `027030790f47238a6ea4ee0c93398bfb267fe8b6` 是 RC3 历史基线；`6e9be39…` 是 CC1 冻结提交，两者都不冒充修复候选。`2aa7131` 修改过 `src/` 与测试，故旧标签后并非只有文档/CI；当前整改继续在未提交工作树。
- 旧 Windows ZIP 的 `CANDIDATE.txt` 仍为验收前旧字样；旧 `_build_info.json` 记历史 RC3 基线与脏工作树，旧包哈希只证附件完整性，不证明洁净构建或已含修复。本地新 Windows 候选的洁净提交/最终归档仍待 lead 发布时固定与验证；未签名状态已如实披露。

## 3. 标签/Release 状态

| 名称 | 当前状态 | 说明 |
|---|---|---|
| `competition-rc1` | 已存在的历史 Pre-release，未撤回 | 解引用 `6e9be391…`，旧附件保持旧哈希；不作为 0.2.0 修复版下载入口 |
| `rc1` / `rc2` / `rc3` | 历史基线 | 解引用分别 `0aef1b5…` / `3d07c35…` / `0270307…`；不复用为修复版 |
| 0.2.0 修复候选 | **本地已升版/集成/离线验证；尚未 commit、tag、Release** | 新 tag 名称、Release URL `<RELEASE_URL>`、附件名/大小/实际 SHA256 待 lead 发布后回填；不得写成已发布/已签名 |
| 扩展 v0.3.2 | **本地候选已构建自测；尚未上传** | 候选路径/大小/SHA256见上表；是否原样上传/重建后使用新哈希由 lead 实际发布决定；真实 EDA 客户端复验未执行 |

## 4. 历史数字与当前本地验证分开

- CC1 旧 686 项/643 项核心、RC3 537、RC2 376 等均只属对应历史记录，不能混算。**当前本地候选的实际离线验证记录：discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink），Offline verification PASS**；这是本轮未提交工作树的本地结果，不是正式 0.2.0 发布验收或外部认证。
- 模型兼容性仍是作者加工后的 CC1 诊断案例，0.2.0 未重测、非官方认证；Project REAL 为内部研究展示不可全量复现，新核心正式最终 JSON 待产出。旧 RC2/RC3 归档混合口径见[证据对账](../../../evidence/RECONCILIATION.md)。
- 待 lead 干净提交并发布后，更新本节/状态页/README/验收书的正式 commit、tag、Release URL、附件实际大小/哈希与发布测试环境；本页旧 CC1 锚保持历史原值。

#嘉立创EDA AI生态热身赛
