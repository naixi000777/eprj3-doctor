# v0.2.0 发布后回填与历史占位对照（旧计划已由实际发布取代）

> **状态（历史归档）：** 本文件只保留 v0.2.0 发布计划/历史发布对照，不再是当前状态来源。v0.2.0 已实际发布（提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`、tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`、Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>）；v0.2.1 已作为 unsigned prerelease 发布（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`），历史正式说明见 [v0.2.1 历史公开发行说明](V0.2.1_RELEASE_NOTES.md)与 [v0.2.0 历史说明](V0.2.0_RELEASE_NOTES.md)。**当前源码为 v0.2.2 整改候选，尚未发布**（静态版本0.2.2；无 v0.2.2 tag/Release/最终资产/最终 CI，待 lead 收尾回填），现行口径见[发布与证据状态](../RELEASE_STATUS.md)与 [v0.2.2 候选说明](../RELEASE_NOTES.md)。v0.2.0 发布后 CI/测试/打包维护无运行时变化（含 CI/测试/打包，不只是 docs-only）；后续 v0.2.1 已发布，v0.2.2 另行整改，不复用旧资产。

## 1. 历史计划槽位 → 实际发布身份

| 旧计划槽位/占位意图 | 已被以下真实发布事实取代 |
|---|---|
| 源码提交 / tag / Release URL（曾用待发布占位） | 产品提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`；annotated tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` → 解引用该提交；<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，id `486568183`，prerelease=true，draft=false |
| wheel 名称 / SHA256 占位 | 已上传 `eprj3_doctor-0.2.0-py3-none-any.whl`，274,386 B，SHA256 `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6`；隔离 venv 安装 `__version__`/METADATA/CLI 0.2.0 与安全语义实测通过 |
| Windows ZIP 哈希占位 | 已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip`，20,265,911 B，SHA256 `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6`；洁净 HEAD `caa6932…` 重建，`_build_info` dirty=false/dirty_files=0、core0.2.0、tag release-0.2.0、input_fingerprint `83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；1230 文件哈希/输入清单通过；两 EXE 版本资源 0.2.0.0/0.2.0，仍 NotSigned |
| 扩展 `.eext` 发布哈希占位 | 已上传 `eprj3-doctor_v0.3.2.eext`，69,382 B，**GitHub API 发布附件 digest `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**。注意：洁净 HEAD `caa6932` 重跑 npm 后本地 ignored 包被重建覆盖，新本地字节同69,382 B、SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`；JSZip 当前时间戳使 ZIP 容器非字节可复现，新本地哈希不是已上传附件哈希 |
| 源码归档 SHA256 占位 | 已上传 `eprj3-doctor-0.2.0-source.zip`，18,495,900 B，SHA256 `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| SHA256SUMS 哈希占位 | 已上传 `SHA256SUMS.txt`，395 B，SHA256 `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |
| 正式说明字段（版本/总数/通过/跳过/签名状态等旧模板项） | 历史 v0.2.0 unsigned prerelease；最终预提交 `verify.py --all` 离线 discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink），Offline PASS，fixtures 全 PASS，证据段 PASS（归档校验）；官方 validator 缺脚本 SKIP、live 未跑；Windows Authenticode NotSigned。这些仅属 v0.2.0，不套给 v0.2.1；见 [v0.2.0 历史发行说明](V0.2.0_RELEASE_NOTES.md) |
| Project REAL 新包槽位 | 未产出/未上传；v0.2.0 Release 资产不含新 REAL 包；仍是内部研究展示，正式最终 JSON 待产出，不编造资产 |

旧计划中形如尖括号的 FILL/PUBLISH 占位均为历史模板记号，已经从现行状态/README/验收/版本关系中移除或替换为上面真实值；任何下载以实际 Release 页面与 API digest 为准。

## 2. 发布后核对结果

- [x] 产品源码基线、annotated tag 对象/解引用、main 推送与 GitHub Release id/草稿/预发行状态已由发布负责人实际创建并回填；此前 5 个修复提交已推送。
- [x] 5 个历史 v0.2.0 实际资产的名称、字节大小、SHA256/API digest 已记录；发布时回填只改文档。其后 CI/测试/打包维护无运行时变化、不改已发布源码、构建物、tag 或上传资产；不能再说发布后仅 docs-only。含运行时修复的 v0.2.1 已另行完成冻结/构建并发布（v0.2.1 实际事实见[发布状态](../RELEASE_STATUS.md)，不复用 v0.2.0 资产）。
- [x] 扩展代理洁净 HEAD `caa6932` 执行 `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy22/22、fix-menu26/26、Chrome iframe18/18、mutation4/4（FIX-21 变体21/26 exit1、FIX-20 变体14/18 exit1）、lint exit0、根契约unittest6/6；dist/index.js 与 iframe/doctor.html 哈希保持 `b52a2d29…c286e7f0` / `db522de7…ab6d9`，包内许可/声明哈希不变。重建覆盖本地 ignored `.eext` 的哈希差异仅反映 ZIP 时间戳非确定性，不改变已上传附件。
- [x] 旧 `competition-rc1` Release id `485689953` 原 tag/附件未动，正文已 PATCH 增加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文。原先「建议更正旧 Release 正文」已实际完成，不再列为待办。
- [x] 最终预提交 `python scripts/verify.py --all` 的离线 867/865/2 skip、fixtures 全 PASS、证据段 PASS 已回填状态/验收/README；官方 validator integration SKIP、live 未跑保持如实披露。

## 3. 仍未完成的边界（发布不冒充全部验收）

- **unsigned prerelease**：Windows 两 EXE `NotSigned`；无有效可信代码签名，不称正式稳定版或已签名。
- **真实 EDA 客户端 v0.3.2 未复验**；扩展广场上架状态未由本仓库宣称；旧 v0.3.1 历史记录不自动套给 v0.3.2。
- **未做独立干净 Windows 虚拟机最终验收**：洁净 HEAD 重建、版本资源与包内哈希/清单校验通过不替代该环境证据。
- **0.2.0 与已发布 v0.2.1 均未重测模型兼容性**：CC1 加工诊断案例非官方认证、原始完整回执缺失；不称这两个版本兼容。
- **Project REAL 正式最终 JSON 待产出**，内部研究展示不可全量复现；非 0.2.0 发布验收。
- **许可历史限制**：v0.2.0 发布时旧 easyeda 示例 revision 缺 LICENSE、待权利方确认；v0.2.1 当时仅删独立目录并新增 mit-example，旧树仍有旧 easyeda 派生 11 目录/265 文件等残余未清（历史，不追改）；v0.2.2 当前树按机器台账/门禁 `--all-tree` 实测 1116 扫描/unresolved=0、12 个明确 MIT approved roots（原 typec/mit-example＋10 个由 mit-example 原创性再派生的新样例，各 NOTICE/SPDX/哈希，新字节/新 ID，非旧数据改名）＋5 first-party roots，旧 292 旧文件/52 闭环副本不再保留当前树，`--release-zips` 待最终构建。旧权利方未确认、旧 tags/附件/Git 历史/历史 rc3 旗舰 PNG 14 张未撤回、未重写历史，不称旧历史清偿（见 [第三方来源事实](../legal/THIRD_PARTY_PROVENANCE.md)）。P01/P03 强互惠设计源不分发。历史 v0.3.2 内嵌 Apache 原文只覆盖历史附件模板传递事实。
- **FIX40 视频简介未改**：B 站历史视频及简介保留旧素材/旧口径，未更新为 v0.2.0 或 v0.2.1；不当作新版本签名/模型重测/全部验收证据。
- 离线有限 DFM 不替代官方完整 DRC/实物验证；v0.2.0 发布后的维护无运行时变化、含 CI/测试/打包，不改已发布产物；v0.2.1 已另行冻结/验证并作为 unsigned prerelease 发布；当前 v0.2.2 整改候选尚未发布，最终事实待 lead 回填（见 [v0.2.2 候选说明](../RELEASE_NOTES.md)）。

## 4. 后续发布说明模板（仅当另发新版本时）

> 本页历史模板不再对应 v0.2.0 的实际说明；v0.2.0 正式说明已归档为 [v0.2.0 历史说明](V0.2.0_RELEASE_NOTES.md)，v0.2.1 历史说明为 [v0.2.1 历史公开发行说明](V0.2.1_RELEASE_NOTES.md)。v0.2.2 当前仅为整改候选草案（[候选说明](../RELEASE_NOTES.md)），尚未发布；最终冻结/发布须使用真实新 commit/tag/归档与实测数，不复用旧资产或旧数字。
