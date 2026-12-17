# 0.2.0 修复候选的发行计划与历史占位（仍非发行说明）

> **状态（更新）：本文件保留为发布计划/历史占位模板，不是当前版本事实来源。** 记录时的实际状态是：源码已升 **0.2.0**、修复候选已集成、最终预提交 `verify.py --all` 离线段 867 discovered / 865 passed / 0 failed / 0 errors / 2 skipped 且证据段 PASS（归档校验见审核日志 `run/precommit-verify-all.log`），Windows 两个 EXE 本地实构且版本资源 0.2.0.0/0.2.0、仍未签名，扩展本地候选 v0.3.2 已内嵌许可并自测；**尚未 commit/push、尚未上传任何新附件、未发布**。实际哈希/候选包/测试结果只在维护中的[当前发布与证据状态](../RELEASE_STATUS.md)登记；发布后由 lead 回填 commit/tag/URL/实测哈希。本页下方旧占位从未对应已上传文件，禁止把它们或旧 CC1 哈希填入新发行页、写成可下载附件。

## 1. 定位与发布门禁

- 0.2.0 是修复版本候选，不覆盖旧 `competition-rc1` 标签或旧附件；旧标签/附件保持历史身份。
- 没有 commit/push、新 tag、Release URL 与实际上传哈希前，所有对外入口只可写「本地候选/未发布」，不得称「已发布」「已签名」「最终独立验收」。
- 待 lead 干净提交并实际发布后，另写正式 Release notes，并从真实发布物回填下列身份；本页历史占位不自动转成正式记录。

## 2. 实际本地候选与仍未上传的发布物（详细值见状态页）

| 对象 | 已发生的本地事实 | 尚未发生/发布后回填 |
|---|---|---|
| 源码 | `pyproject.toml`、`src/eprj3_doctor/__init__.py` 均 0.2.0；本地离线验证 discovered 867 / passed 865 / failed 0 / errors 0 / skipped 2（symlink） | 干净提交 `<PUBLISH_COMMIT>`、正式 tag `<PUBLISH_TAG>`、实际发布时间；若重建再实测 |
| Windows | 安全/打包代理报告本地实构两个 EXE：FileVersion `0.2.0.0`、ProductVersion `0.2.0`，Authenticode `NotSigned` | 正式归档名/大小/SHA256 为 `<WINDOWS_ZIP_SHA256>` 等占位，待 lead 上传后回填；未在真实干净 Windows 虚拟机最终验收 |
| 扩展 | 本地候选 v0.3.2，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；含 `LICENSES/Apache-2.0.txt` 原文和声明；扩展代理回归报告通过 | 未上传 Release/扩展广场；若正式从最终提交重建，以新生成物实测哈希为准；真实 EDA 客户端 v0.3.2 复验未执行；发布附件哈希 `<EEXT_SHA256>` |
| Python 分发 | 源码集成安装/`eprj3-doctor --version` 本地记录 0.2.0；离线套件通过 | 正式发布用 wheel 的最终文件名/大小/SHA256 `<WHEEL_SHA256>` 与 Release URL `<RELEASE_URL>` 待 lead 上传后回填；旧 0.1.0 wheel 不是候选 |
| 公开源码归档/校验文件 | 尚无已上传事实 | 发布后回填实际归档名/大小/SHA256 与 `SHA256SUMS.txt`；不得把审核工作区临时文件当下载链接 |
| Project REAL 新包（如需） | 内部研究展示；正式最终 JSON 仍待产出，不因离线测试升级 | 未产出/未上传，不编造附件；`<NEW_REAL_ARTIFACT_NAME>`/哈希保持未适用或待产出 |

## 3. 历史占位表（仅说明未被填实；不得用于发布）

| 历史计划槽位 | 旧占位 | 当前说明 |
|---|---|---|
| wheel SHA256 | `<FILL_AFTER_BUILD_wheel_sha256>` | 本地已有 0.2.0 验证环境，但正式上传 wheel 身份与哈希待 lead 回填；本占位未上传 |
| 扩展 SHA256 | `<FILL_AFTER_BUILD_eext_sha256>` | 本地候选 v0.3.2 的实际 SHA256 已在状态页登记；仍未上传，是否原样发布由 lead 决定，本条不冒填 |
| Windows ZIP SHA256 | `<FILL_AFTER_BUILD_win_zip_sha256>` | 本地 EXE 实构/版本资源已报告，正式 ZIP 上传身份未提供；未上传 |
| 源码归档 SHA256 | `<FILL_AFTER_BUILD_source_zip_sha256>` | 待正式归档生成/上传后回填 |
| SHA256SUMS.txt | `<FILL_AFTER_BUILD_checksums_sha256>` | 待正式上传后回填 |
| 发布说明字段 | `<VERSION>`、`<ACTUAL_TOTAL>`、`<PASS>`、`<SKIP>`、`<SIGNATURE_STATUS>`、`<ENV>` 等 | 当前实际本地结果见状态页（0.2.0、867/865/2 skip、NotSigned）；正式说明待发布事实齐全后另写，不把历史模板当已发布文案 |

## 4. 发布前仍需逐项确认（勾选只代表实际完成后可更新）

- [x] 源码版本升 0.2.0（实际文件已核）；修复候选集成；最终预提交 `verify.py --all` 离线段记录 867 discovered/865 passed/0 failed/0 errors/2 skipped，证据段 PASS（见状态页/审核日志 `run/precommit-verify-all.log`；官方 validator/live 项按日志 SKIP/NOT RUN）。
- [x] 扩展候选 v0.3.2 本地内嵌 Apache-2.0 原文、修改与第三方声明，扩展代理自测回归报告通过（旧 v0.3.1 不改称内嵌）。
- [x] Windows 本地构建报告：两个 EXE 版本资源 0.2.0.0/0.2.0；仍 **NotSigned**，不把未签名写成已签名。
- [ ] 干净 commit/push；固定正式 tag/Release URL；从该提交实际发布/登记 wheel、Windows ZIP、扩展、源码归档文件名/大小/SHA256，验证外部链接可用。
- [ ] 真实 EDA 客户端复验 v0.3.2；真实干净 Windows 虚拟机验证；代码签名（有证书才可写有效签名）；非本轮已执行项。
- [ ] 模型兼容性若需对 0.2.0 宣称，面向该版本重新调用并保留可核原始回执；否则继续写加工案例/未重测。
- [ ] Project REAL 若需称正式最终验收，先产出正式最终 JSON 与可核材料；否则继续写内部研究/待产出。
- [ ] 许可开放项由负责人/权利方处理：easyeda 示例许可待确认、历史旗舰 PNG 在 rc3/Git 历史未清偿、CERN 等边界不替法务下结论；扩展候选内嵌事实不消除其他项。

## 5. 正式发行说明模板（发布完成前不启用）

> EPRJ3 Doctor Studio `<VERSION>`（`<PUBLISH_COMMIT>`）为修复版本；实际测试总数 `<ACTUAL_TOTAL>`（`<PASS>` 通过、`<SKIP>` 跳过、`<FAIL>` 失败、`<ERROR>` 错误），环境 `<ENV>`；离线结论 `<OFFLINE_RESULT>`。Windows 包已实构候选版本资源 0.2.0.0/0.2.0 且签名状态 `<SIGNATURE_STATUS>`（当前为 NotSigned）；正式附件 `<RELEASE_URL>` 与各 SHA256 以实际上传清单为准。模型兼容性 `<RETEST_STATUS>`（当前 0.2.0 未重测）；Project REAL `<FINAL_JSON_STATUS>`（当前正式最终 JSON 待产出）；仍开放许可/外部认证见状态页。旧 `competition-rc1` 仅为历史预发行。

## 6. 旧 Release 页面更正建议（仍需 lead 在托管平台实际执行）

若托管平台允许编辑旧 Pre-release 正文且不改附件，可在旧 `competition-rc1` 页面加历史/已知缺陷说明：旧包为脏工作树构建且未签名、旧扩展未内嵌 Apache 全文、easyeda 示例许可待确认、rc3 历史 PNG 未清偿；模型只是作者加工案例、非官方认证且 0.2.0 未重测；Project REAL 为内部研究不可全量复现、正式最终 JSON 待产出。旧页面不应再被当作新修复版；实际是否编辑、发布时间与结果由 lead 操作留证。
