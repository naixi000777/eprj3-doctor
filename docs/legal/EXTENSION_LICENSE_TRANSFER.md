# EPRJ3 Doctor EDA 扩展 v0.3.1 许可传递说明

> 适用对象：冻结扩展 `eprj3-doctor_v0.3.1.eext`（SHA256 `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`）。  
> 本文件不修改 `.eext`；用于解释独立附件、仓库和扩展广场分发的许可传递方式。它不是法律意见。

## 1. 实际审计事实（2026-12-17）

- 上游模板：`https://github.com/easyeda/easyeda-api-sdk`，package.json 版本 `1.6.32`，`license: Apache-2.0`，作者 `JLCEDA <support@lceda.cn>`。
- 审计时上游 `main` HEAD：`a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`（2026-12-15），package.json 同为 1.6.32；浅克隆根目录只有 LICENSE，没有 NOTICE 文件；`raw.githubusercontent.com/.../main/NOTICE` 和 `NOTICE.txt` 均返回 404。
- 上游 LICENSE 原文（11083 字节）保存在 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`，SHA256 `4fc23796769bab80a753ecdd30515e48dc576c3837847be46b912dff351af716`。
- 扩展 `extensions/lceda/.sdk-manifest.json` 记录模板 v1.6.32、生成时间 2026-12-08 与 6 个框架文件哈希。把扩展的 `build/`、`config/` 12 个文件与上游同版本目录比较：**11 个字节一致**，`build/utils.ts` 多出两行（`fs.ensureDirSync(path.dirname(outputPath));` 与行内注释），用于 fresh clone 时自动创建 `build/dist`。该修改已在源码中有行内说明，是否构成 Apache-2.0 §4(b) 的“显著通知”存在解释空间；保守方案是在后续版本文件头增加明确修改声明，本轮不改产品文件以保持指纹。
- 冻结 `.eext` 的 ZIP 条目只含：`.edaignore`、`.sdk-manifest.json`、`CHANGELOG.md`、`extension.json`、`LICENSE`、`README.md`、`dist/index.js`、`iframe/doctor.html`、`images/`、`locales/` 等运行文件；**不含** `build/`、`config/` 模板源文件。扩展 `LICENSE` 已说明模板归属 Apache-2.0、扩展自有代码 MIT、演示工程 MIT。
- 上游未发现 NOTICE；不能据此断言所有历史版本都不存在 NOTICE。模板生成时的精确 commit 未记录，是审计不确定点。

## 2. 推荐传递方案

### A. 源码仓库

- `extensions/lceda/LICENSE`：扩展自有 MIT + 模板 Apache-2.0 说明。
- `extensions/lceda/build/`、`config/`：模板源文件按 Apache-2.0 分发；修改文件保留修改说明。
- `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`：上游精确许可证全文。
- `docs/legal/THIRD_PARTY_LICENSES.md`：来源、revision、NOTICE 检查与不确定事项。
- 若后续修改 `build/utils.ts`，建议在文件头给出“Modified by eprj3-doctor contributors: ensure build/dist directory before packaging; see ...”。

### B. GitHub Release 的扩展独立附件

冻结 `.eext` 不修改，与 `extension-license-companion-v0.3.1.zip` 放在同一 Release：

- `eprj3-doctor_v0.3.1.eext`（原哈希）；
- `extension-license-companion-v0.3.1.zip`：至少包含 `LICENSE`（扩展自有 MIT+说明）、`LICENSE-easyeda-api-sdk-Apache-2.0.txt`、本文件、`THIRD_PARTY_LICENSES.md` 与上游 HEAD/无 NOTICE 的审计记录；也可直接随附 `licenses-3rd-party.zip`。
- Release 正文写明“扩展自有代码 MIT；模板框架 Apache-2.0（JLCEDA/EasyEDA）；上游审计未发现 NOTICE”。

这样下载 `.eext` 的接收者在同一分发渠道获得许可副本；不要求修改冻结包。

### C. 扩展广场单独上传

- 上传文件保持冻结 `.eext` 不变。
- 在扩展广场的版本说明 / 开源许可 / 仓库链接字段同时写明：
  - 自有代码：MIT；
  - 模板：`easyeda-api-sdk` v1.6.32，Apache-2.0，Copyright [2024] JLCEDA；
  - 许可全文与第三方审计：`https://github.com/naixi000777/eprj3-doctor/blob/main/docs/legal/THIRD_PARTY_LICENSES.md`（发布后链接生效）；
  - 本项目非嘉立创官方产品，使用 EDA 名称仅说明兼容性。
- 若平台允许在扩展条目附加文件，上传 `extension-license-companion-v0.3.1.zip` 或在详情中附完整 Apache-2.0 文本。若平台仅接受单个 `.eext` 且描述无法提供完整许可副本，严格满足 Apache-2.0 §4(a) 的保守路径是后续版本重新打包、把 `LICENSES/` 放进 `.eext` 并重新验收；本轮不这样做，因为会改变冻结 `.eext` 和哈希。上传前请核对平台实际字段能力。

### D. 源码与二进制边界

- 模板 `build/`、`config/` 是构建期工具，不在 `.eext` 运行包内；`.eext` 的 `dist/index.js` 来自扩展自有 `src/` 的构建。保守做法仍随扩展附件提供完整许可，以覆盖不同司法辖区的解释差异。
- 任何未来修改 `.eext` 都需要重新构建、逐文件哈希比较、重新验收并更新扩展版本/签名/哈希；本轮禁止，亦未执行。

## 3. 仍需 YG / 法务确认

1. 扩展广场是否支持除 `.eext` 外的许可附件、或因版本说明承载完整 Apache 文本。
2. 是否接受“行内修改注释”作为§4(b)通知，或在未来版本增加更明确文件头声明。
3. 上游 NOTICE 的历史范围：当前审计 HEAD 无 NOTICE；若 YG 要求穷尽核验，需要取得模板生成时的精确 commit 再确认。
