# EDA 扩展许可传递说明（v0.2.2 已发布 unsigned prerelease；v0.3.2 为复用历史资产）

> **状态口径：** **v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果）。本页记录扩展 **v0.3.2** 的 Apache-2.0 模板许可传递事实、v0.2.2 Release 复用同一资产与历史遗留边界。**历史 v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`），v0.2.0 见历史记录；旧 tag/附件不因 v0.2.2 整改追改。工程说明不是法律意见，模板许可内嵌不等于其他许可/法务全部确认。

## 1. 已核来源与模板修改事实

- 上游模板 `https://github.com/easyeda/easyeda-api-sdk`，`package.json` 版本 `1.6.32`、`license: Apache-2.0`、作者 `JLCEDA <support@lceda.cn>`；审计 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。
- **初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`**：`extensions/lceda/.sdk-manifest.json`（641 B）与该提交清单原字节一致（version=1.6.32、generatedAt=2026-12-08T09:32:53.466Z、六框架文件哈希）；清单锚不等同整个扩展来自单一提交。
- `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与上游 LICENSE 原文逐字节一致：10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；旧稿 `4fc23796…` 不实已更正。所查上游 HEAD 无 NOTICE，只覆盖审计 revision。
- 相对上游框架基线，本仓库 `build/`+`config/` 12 文件中 10 个与上游字节一致；修改两文件并显著声明 `Modified by EPRJ3 Doctor contributors`：`build/utils.ts` 上游 2,449 B → 最终 2,907 B / SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`；`build/packaged.ts` 上游 1,280 B → 最终 2,059 B / SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`（新增打包前必需许可/声明校验）。详见[来源事实](THIRD_PARTY_PROVENANCE.md)。

## 2. 历史 v0.3.2 已发布包与洁净重建（不用于 v0.2.2 新包）

| 项目 | 历史实测/发布事实 |
|---|---|
| v0.2.0 已上传 Release 资产 | `eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`（GitHub API digest；发布时上传构建） |
| v0.2.1 Release 复用 | 扩展源码 v0.2.0→v0.2.1 diff 为空，v0.2.1 Release 复用同一 `.eext`（同一 SHA256）；不是新构建字节，也不扩大为新的真实客户端验证 |
| 历史洁净 HEAD 本地重建 | 扩展代理在 `caa6932…` 跑 `npm.cmd ci` exit0、`npm.cmd run verify` exit0；重建覆盖本地 ignored 文件，新 `.eext` 仍 69,382 B，因 JSZip 写当前时间戳 ZIP 字节非确定，**本地新 SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`**；不是已上传附件哈希，本地旧候选文件曾被重建覆盖 |
| ZIP 结构/许可原文 | 16 文件条目 + 6 目录项；根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`；旧错误路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内。Apache 原文 10,882 B，SHA256 `4822eb00…622e4`，与 canonical/上游原字节一致 |
| 版本/回归（历史代理报告） | 根版本均 0.3.2；洁净 HEAD `npm.cmd run verify` exit0：legacy 22/22、fix-menu 26/26、Chrome iframe 18/18、mutation 4/4、lint exit0、根契约 unittest 6/6 |
| 未执行/边界 | 真实嘉立创 EDA 客户端对 v0.3.2 复验尚未执行（旧 v0.3.1 V4.1.123 历史记录不自动套给新包，复用同包不扩大为新验证）；扩展广场上架未由本仓库宣称；其他许可/法务开放项不因包内嵌而全部确认；旧 v0.3.1 没有内嵌 Apache-2.0 全文，旧 Release 的 companion 不改变旧包事实 |

## 3. v0.2.2 当前状态与后续分发边界

- v0.2.2 Release 已实际复用既有 v0.3.2 `.eext`（v0.2.0..v0.2.2 extensions 源码 diff 为空，不是新构建字节）；最终发行物 eext 16 文件 provenance PASS violations0。真实 EDA 客户端 v0.3.2 复验未执行，扩展广场上架未宣称，不把复用当作新构建或新客户端验证；旧 v0.3.1 未内嵌全文。
- 当前树许可/provenance 整改（MIT 派生样例与旧 easyeda 残留迁移、`verify_provenance.py` 门禁）详见 [THIRD_PARTY_NOTICES](../../THIRD_PARTY_NOTICES.md)、[许可审计](THIRD_PARTY_LICENSES.md)与[来源事实](THIRD_PARTY_PROVENANCE.md)；不把当前树迁移写成旧历史已经清偿，也不追改历史扩展附件。
- 历史冻结 v0.3.1 `.eext` 未内嵌全文、保持历史；旧 `competition-rc1` Release id `485689953` 的 tag/附件未撤；历史 `rc3` 旗舰 PNG 未清偿仍开放。任何未来新发布只可把实际新构建物按新版本登记真实哈希，不覆盖已发布 v0.2.0/v0.2.1 资产身份。
