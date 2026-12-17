# EPRJ3 Doctor Studio v0.2.0 修复候选公开发行说明（unsigned prerelease）

#嘉立创EDA AI生态热身赛

> **实际发布状态：** v0.2.0 修复候选已公开发行为 GitHub **Pre-release（unsigned prerelease，未签名预发行）**。`prerelease=true`、`draft=false`；Release id `486568183`；地址 <https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>。本文是正式回填的 v0.2.0 发行说明；旧 CC1 说明只作历史追溯，见[CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)。

## 1. 版本、提交与 tag

- 产品源码基线提交：`caa6932ca177d81c5841bf4b7c7a1f3716039ee8`（`docs: reconcile evidence and separate historical claims from 0.2.0 candidate`），已推送到 `main`；此前 5 个修复提交 `2aa7131`、`3e7e73b`、`d59c207`、`e397c12`、`1012499` 已推送。
- annotated tag `v0.2.0`：tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`，解引用到 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，已推送。
- 发布后 `main` 只追加文档回填（本次为 docs-only commit）；不回写、不移动 `v0.2.0`，不替换已上传资产。旧 `competition-rc1` 标签/附件保持历史原样。
- 产品版本：源码 `pyproject.toml`、`src/eprj3_doctor/__init__.py` 0.2.0；隔离 venv 中 wheel 的 `__version__`、METADATA、CLI `--version` 实测均 0.2.0；Windows 两个 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、ProductName `EPRJ3 Doctor Studio`、Company `eprj3-doctor contributors`。
- 扩展组件独立版本 v0.3.2；Project REAL 研究展示仍为 v2.1（内部研究材料，见限制）。

## 2. 已发布资产（GitHub API 实际名/大小/digest）

下载从 [v0.2.0 Release 页面](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0) 获取；下表为已上传资产身份，本仓库源码归档不替代发布资产。

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

## 3. 本版内容与发布时实际验证

- 本版集成修复候选：解析/规则/设计测试的 fail-closed 与边界修复、Studio 不可信渲染/本地边界加固、EDA 扩展假绿与多板就绪回读修复、动作写入/重定向/构建输入加固、证据对账与历史声明降级等。逐项设计仍以实际代码/规范和测试为准，不把「候选修复」扩大成所有软件缺陷或外部认证完成。详细变更可查 `2aa7131..caa6932` 提交及测试；保留的局限见 §4。
- **全量离线/证据预检**：最终预提交 `python scripts/verify.py --all`（审核工作区日志 `run/precommit-verify-all.log`）记录 offline discovered **867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink）**，`Offline verification: PASS`；fixtures 全 PASS；证据段 PASS（checksums、archive reconciliation、compat matrix coverage/rows verified）。官方 validator integration 因缺少 `validate-source.js` 为 SKIP；live EDA/模型调用未执行。此数为预提交本地结果，发布后的 docs-only 回填未改产品源码或测试逻辑。
- **Windows 洁净 HEAD 重建已验证**：从 `head=caa6932…` 重建的 `_build_info.json` 记录 `dirty=false`、`dirty_files=0`、`core=0.2.0`、`tag=release-0.2.0`、`input_fingerprint=83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`。两个 EXE 的版本资源为 0.2.0.0/0.2.0、ProductName/Company 如上；`Get-AuthenticodeSignature` 两 EXE **NotSigned**。包内 1230 文件哈希/输入清单校验通过；ZIP 只含当前 `CANDIDATE` 文本，不含历史 `PRE-INTEGRATION` 残留。
- **wheel 隔离 venv 实测**：`__version__`/METADATA/CLI 均 0.2.0；恶意 `Host` → 403、跨 `Origin` → 403、无 `Origin` 的 `text/plain` → 415、正常同源 JSON 保存 → 200；启用 W001 且出现新 finding 得 `FAIL/new_findings`，依赖规则被禁用得 `INCONCLUSIVE/relied_rule_disabled`。
- **扩展 v0.3.2 发布包与洁净重建**：GitHub API 实际发布附件 `eprj3-doctor_v0.3.2.eext` 的 SHA256 是 **`f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（69,382 B，由发布时的本地候选构建上传）；扩展代理后来覆盖了本地旧候选文件，不改变已上传资产。洁净 HEAD `caa6932` 上 `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy 22/22、fix-menu 26/26（artifact `dist/index.js` SHA256 `b52a2d297f4fb6d9b99ef959a8655ef534461f39ba0074d134b58698c286e7f0`）、Chrome iframe 18/18（artifact `iframe/doctor.html` SHA256 `db522de7c1d02378cd2d6a53d4dcb99cd9473228ace7c32faf28aba01dfab6d9`）、mutation 4/4（FIX-21 变体 21/26 exit1、FIX-20 变体 14/18 exit1）、lint exit0、根契约 unittest 6/6。**洁净重建的本地 ignored `.eext` 仍 69,382 B，SHA256 为 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`；JSZip 写入当前时间戳使 ZIP 字节非确定性，已上传附件不是 `4c6a…`，本地当前文件也不再是 `f0fa…`。** 两份构建同源码同内容：ZIP 16 文件条目+6 目录项，根含 `LICENSE`、`THIRD_PARTY_NOTICES.md`，内嵌 `LICENSES/Apache-2.0.txt`（10,882 B，上游原文字节，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）；`package.json`/`extension.json`/`package-lock.json` 根版本 0.3.2；相对上游模板修改 `build/utils.ts`（2,907 B，`0af2c307…05d43f`）与 `build/packaged.ts`（2,059 B，`23db5356…8df3ec`），均含修改声明。扩展代理报告 `npm run verify` legacy22/22、menu26/26、browser18/18 Chrome、mutation4/4、关键 lint exit0、根 unittest6/6。旧 v0.3.1 历史包未内嵌原文，不改称已内嵌。
- 以上离线 PASS、离线套件/安装/安全行为/包完整性结果为实际本地验证记录，不等同全部验收、独立最终验收、真实客户端认证或所有平台完成。

## 4. 发布时明确保留的限制与未完成项

1. **unsigned prerelease**：Windows 主程序与 CLI 两 EXE 的 Authenticode 状态仍 `NotSigned`，没有可信代码签名；本版不称已签名或稳定正式版。
2. **真实 EDA 客户端 v0.3.2 未复验**：扩展新包已发布且包结构/许可/自动化回归通过；未在真实嘉立创 EDA 客户端重装验证 v0.3.2。旧 v0.3.1 的 V4.1.123 历史记录不能直接套给新包；扩展广场上架状态不由本仓库宣布。
3. **未做独立干净 Windows 虚拟机最终验收**：虽已完成从洁净 HEAD 的 Windows 重建、版本资源、包内哈希/清单核对，但没有另行在一台干净 Windows 虚拟机完成最终端到端独立验收；现有本机 WebView2/回归记录不替代该环境证据。
4. **0.2.0 未重测模型兼容性**：CC1 后的 4 输入/28 份加工回答仅是作者经第三方渠道调用后整理的诊断案例，渠道返回型号未经上游独立认证，原始完整回执未公开；旧案例不是 0.2.0 兼容性认证，也不宣称官方认证、全部兼容或通用准确率。
5. **Project REAL 正式最终 JSON 待产出**：V2.1 是内部研究加工展示包，不可全量复现；冻结规格/基线、十次交付、原始 runs/workspaces、官方原始回执未公开；内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收，也不是 0.2.0 发布验收。T06 披露较完整、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE，原始报告未公开，只按加工审计引文强度；不据此作全量认证或隐瞒判定。
6. **许可仍未全部闭合**：`typec-breath-led` 作者 MIT/来源已统一；easyeda 示例实际来自 `easyeda-eprj3-format @211ebee…` 且该 revision 无 LICENSE，**许可待权利方确认**，不称已核实 MIT/已清偿；历史 rc3 标签仍有 14 张未明确许可的旗舰布局 PNG、Git 历史保留，**未清偿**，本次未撤回旧 rc3 归档或重写历史；P01/P03 强互惠设计源不随包分发。扩展 v0.3.2 内嵌 Apache 原文只解决该包模板许可传递事实，不代表其他许可以及法律全部确认。
7. **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，简介中的旧版本/旧口径未更新为 v0.2.0；不把历史视频当作 0.2.0 最新证据。
8. **历史 CC1 旧附件**：旧 `competition-rc1` Release（id `485689953`）原 tag/附件保留未撤，正文已 PATCH 加入历史预发行、已知缺陷、由 v0.2.0 替代声明并保留原正文；旧附件不是修复版。旧 CC1 686/643 等项目方数字仍是历史记录，不与 v0.2.0 本轮 867/865/2 skip 混算。
9. 离线有限 DFM 不替代投板前完整官方 DRC，不保证完整电气正确性或实物验证；官方 validator integration 本次因缺脚本 SKIP，live EDA/模型未跑；未签名、真实客户端与干净 VM 等限制不因发布说明而消失。

## 5. 现行入口与证据

- 现状与资产身份唯一口径：[发布与证据状态](RELEASE_STATUS.md)；验收台账：[ACCEPTANCE](../ACCEPTANCE.md)；版本关系：[VERSION_RELATIONS](final/product/VERSION_RELATIONS.md)。
- 发布/分发工作收尾：本次发布后仅有文档回填提交；后续若修缺陷须另行新版本重新验证，不复用 v0.2.0 资产或宣称其已被替换。
- 旧 CC1 历史材料：[CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](final/product/ACCEPTANCE_TABLE.md)、[CC1 加工诊断案例归档](cc1-matrix/README.md)、[证据对账](../evidence/RECONCILIATION.md)。
