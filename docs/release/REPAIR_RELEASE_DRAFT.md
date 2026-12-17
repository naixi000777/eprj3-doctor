# v0.2.0 发布后回填与历史占位对照（旧计划已由实际发布取代）

> **状态（历史归档）：** 本文件只保留 v0.2.0 发布计划/历史发布对照，不再是当前状态来源。v0.2.0 已实际发布（提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`、tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`、Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>）；v0.2.1 已发布（提交36d5e0d…、tag对象1b4d446…、Release id486652121），见 [v0.2.1 历史公开发行说明](V0.2.1_RELEASE_NOTES.md)与 [v0.2.0 历史说明](V0.2.0_RELEASE_NOTES.md)。**v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>；两EXE实测NotSigned/timestamped=false，签名不作为目标/成果），现行口径见[发布与证据状态](../RELEASE_STATUS.md)与 [v0.2.2 公开发行说明](../RELEASE_NOTES.md)。v0.2.0发布后CI/测试/打包维护无运行时变化（含CI/测试/打包，不只是docs-only）；后续v0.2.1/v0.2.2已发布，回填提交CI由lead核验，不预称已绿。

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
- **许可历史限制**：v0.2.0发布时旧easyeda示例revision缺LICENSE、待权利方确认；v0.2.1旧树仍有旧派生11目录/265文件等残余（历史不追改）；v0.2.2已发布，当前树按台账/门禁实测1116扫描/unresolved=0、12个明确MIT approved roots（原typec、mit-example＋10个由mit-example原创性再派生的新样例，各NOTICE/SPDX/哈希，新字节/新ID，非旧数据改名）＋5 first-party roots，旧10 board-shaped fixtures 292旧文件、4 docs闭环副本52文件不再当前树；最终发行物 provenance wheel37/sdist115/source1116/eext16/Win1223/解包1223全PASS。旧权利方未确认、旧tags/附件/Git历史/历史rc3旗舰PNG14张未撤回、未重写历史、不称旧历史清偿、非法律意见（见 [第三方来源事实](../legal/THIRD_PARTY_PROVENANCE.md)）。P01/P03强互惠设计源不分发；历史v0.3.2内嵌Apache只覆盖历史附件模板传递事实；可选BOM归一未实施。
- **FIX40 视频简介未改**：B 站历史视频及简介保留旧素材/旧口径，未更新为 v0.2.0 或 v0.2.1；不当作新版本签名/模型重测/全部验收证据。
- 离线有限DFM不替代官方完整DRC/实物验证；v0.2.0发布后的维护无运行时变化、含CI/测试/打包，不改已发布产物；v0.2.1/v0.2.2已另行冻结/验证并作为unsigned prerelease发布；v0.2.2发布源本地全量exit0（1096/1091/5）、独立干净克隆、发布源run`50111087730` 8/8成功见[发布状态](../RELEASE_STATUS.md)。回填提交CI由lead推送后核验，不在文档预称已绿。

## 4. 后续发布说明模板（仅当另发新版本时）

> 本页历史模板不再对应v0.2.0的实际说明；v0.2.0正式说明归档为[v0.2.0历史说明](V0.2.0_RELEASE_NOTES.md)，v0.2.1历史说明为[v0.2.1历史公开发行说明](V0.2.1_RELEASE_NOTES.md)。v0.2.2已实际发布，正式说明为[v0.2.2公开发行说明](../RELEASE_NOTES.md)；实际验证/资产为新结果，不复用旧资产或旧数字；回填提交CI由lead推送后核验。
