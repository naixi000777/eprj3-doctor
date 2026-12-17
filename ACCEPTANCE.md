# EPRJ3 Doctor Studio v0.2.0 已发布验收台账（unsigned prerelease）

> **当前结论（发布回填后）：** v0.2.0 修复候选已作为未签名 GitHub **Pre-release** 公开发行。产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8` 推送到 main，annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用该提交并已推送；Release `id=486568183`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，`prerelease=true`、`draft=false`。**本页记录实际发布的本地/构建验证与仍保留的限制，不宣称全部验收或独立最终验收完成。** 发布后 main 仅文档回填（本次 docs-only 提交）。

## A. 已发布版本的验收/限制台账

| 编号 | 项目 | 状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 真实开发 provenance | Git 事实已整理，历史不重写 | [provenance](docs/DEVELOPMENT_PROVENANCE.md)；不补造原始会话/动机，不把无签名线性历史当真实性证明；发布身份以 `caa6932…` 与 tag 对象为准 |
| A2 | 版本元数据与文档 | 源码/wheel/CLI 0.2.0；文档已回填 | `pyproject.toml`、`__init__.py`、隔离 venv wheel `__version__`/METADATA/CLI 均 0.2.0；正式说明见 [v0.2.0 发行说明](docs/RELEASE_NOTES.md)，资产/限制见[当前状态](docs/RELEASE_STATUS.md) |
| A3 | 全量离线测试与归档证据 | **PASS（本地实际记录）** | 最终预提交 `python scripts/verify.py --all`（审核日志 `run/precommit-verify-all.log`）：离线 discovered **867** / passed **865** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink），Offline PASS；fixtures 全 PASS；证据段 PASS（checksums、archive reconciliation、compat matrix coverage/rows verified）。官方 validator integration 缺 `validate-source.js` 为 SKIP，live EDA/模型调用未执行。此数为预提交本地验证，发布后 docs-only 回填不改产品逻辑 |
| A4 | wheel 隔离安装、安全与断言语义 | **实测通过（发布负责人/安全代理）** | wheel 在隔离 venv 安装：`__version__`/METADATA/CLI 0.2.0；恶意 Host→403、跨 Origin→403、无 Origin text/plain→415、正常同源 JSON 保存→200；启用 W001 且出现新 finding→`FAIL/new_findings`；依赖规则禁用→`INCONCLUSIVE/relied_rule_disabled` |
| A5 | EDA 扩展 v0.3.2 发布包与洁净重建 | 已发布并通过构建/代理回归；真实 EDA 客户端复验待执行 | Release 实际附件 SHA256 `f0fa7dc0…bb1c38`（69,382 B，GitHub API digest）；洁净 HEAD `caa6932` `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy22/22、fix-menu26/26（dist/index.js `b52a2d29…c286e7f0`）、Chrome18/18（iframe `db522de7…ab6d9`）、mutation4/4（FIX-21 变体21/26 exit1、FIX-20 变体14/18 exit1）、lint exit0、根契约unittest6/6。因 JSZip 当前时间戳，本地 ignored 重建新字节 SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（同69,382 B），**非上传资产哈希**。包内嵌 Apache原文（10,882 B、SHA `4822eb00…622e4`）与声明，根版本0.3.2；扩展代理报告值，未由文档代理重跑。**真实 EDA 客户端 v0.3.2 未复验**；旧 v0.3.1 历史包不改称内嵌 |
| A6 | 第三方许可/来源 | 部分闭合，仍有开放权利项 | `typec-breath-led` 作者 MIT/来源已统一；easyeda 示例实际 `easyeda-eprj3-format @211ebee…` 缺 LICENSE，**许可待权利方确认**；历史 rc3 旗舰 PNG 14 张仍存、Git 历史保留，**未清偿**；P01/P03 设计源不分发；扩展模板原文内嵌属包事实，不等于法务全部确认 |
| A7 | 模型兼容性 | 加工案例，非认证；0.2.0 未重测 | CC1 后 4 输入/28 份加工回答、渠道返回七个模型 ID、作者记录 27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 有可机械复核 ID 抄写异常）；无原始完整回执/上游认证，0.2.0 兼容性未测 |
| A8 | Project REAL | 内部研究展示，不可全量复现 | 正式最终 JSON 待产出；内部新核心摘要 75/8/2、十次 8F+2I 非最终独立验收/非 v0.2.0 验收；T06 披露较完整、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE 后果，原始报告未公开，只按加工审计引文强度 |
| A9 | Windows 洁净 HEAD 重建、版本资源、签名 | 重建/包校验通过；**两 EXE NotSigned**；未做独立干净 VM 最终验收 | 发布 ZIP `EPRJ3-Doctor-Studio-Windows-x64.zip`，20,265,911 B，SHA256 `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6`。`_build_info` head `caa6932…`、`dirty=false`、`dirty_files=0`、core0.2.0、tag `release-0.2.0`、input_fingerprint `83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、ProductName `EPRJ3 Doctor Studio`、Company `eprj3-doctor contributors`；包内1230文件哈希/输入清单通过；ZIP仅含当前CANDIDATE，不含PRE-INTEGRATION残留。真实干净 Windows 虚拟机最终端到端验收未执行 |
| A10 | 公开发行与资产 | **已发布（unsigned Pre-release）** | Release id486568183、URL见上；资产：wheel274,386 B `d9b77743…e3a5a6`；Windows ZIP见A9；扩展见A5；源码 `eprj3-doctor-0.2.0-source.zip` 18,495,900 B `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e`；`SHA256SUMS.txt` 395 B `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d`。完整SHA与下载入口在[当前状态](docs/RELEASE_STATUS.md)/README |
| A11 | 旧 Release 处置 | 正文已 PATCH；旧 tag/资产未动 | 旧 `competition-rc1` Release id485689953 的旧标签/附件保持原样未撤；正文已加入历史预发行/已知缺陷/由v0.2.0替代声明并保留原正文；旧附件仅历史追溯 |
| A12 | 发布后变更边界 | docs-only 回填 | 本次只改 docs/README/ACCEPTANCE/tests，不改源码/构建物/已上传资产；v0.2.0 tag/资产固定，后续修缺陷另新版本 |

## B. 已发布资产摘要（实际 GitHub API 身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

## C. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（未重新认证，不与 v0.2.0 混算） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` Pre-release 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 tag/附件未动，正文已标注被 v0.2.0 替代 |
| 历史测试数字 | 项目方记录 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 中 642 通过、1 跳过。完整独立验收原件未公开，只属旧冻结项目方记录；当前 v0.2.0 实际离线记录为 867/865/2 skip |
| 历史产品规格/Windows | CC1 的 18 断言/13 MCP/旧 Windows 脏构建未签名等保留历史口径；v0.2.0 以实际提交、新规范与该轮测试为准；旧 Windows ZIP 哈希只证旧附件完整性 |
| 历史模型 | 加工案例非官方认证，0.2.0 未重测。历史 RC2 机器清单锚：6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）；当前 `docs/ai-runs` 混有 14 组 RC2 原件与 12 组 RC3 重跑件，旧件另存，逐项见[证据对账](evidence/RECONCILIATION.md) |
| 历史 Project REAL | V2.1 内部研究不可全量复现，正式最终 JSON 待产出，T03/T06 只按加工引文强度 |
| 历史许可 | 旧 v0.3.1 未内嵌；easyeda 示例许可待确认；rc3 旗舰 PNG 仍存 14 张未清偿；P01/P03 设计源不分发。v0.3.2 已发布包内嵌原文只解决该包模板许可传递事实 |

## D. 证据边界与未完成项

- 最终预提交离线 PASS/归档证据 PASS、fixtures 全 PASS、wheel 安装与安全断言实测、Windows 洁净重建/版本资源/包完整性均属实际本地验证；**不等同全部验收/独立最终验收/全部平台完成**。
- **未签名 unsigned prerelease**：Windows 两 EXE `NotSigned`，不称有效签名或稳定正式版。
- **真实 EDA 客户端 v0.3.2 未复验；未做独立干净 Windows 虚拟机最终验收；0.2.0 模型未重测；Project REAL 正式最终 JSON 待产出；easyeda 许可与历史旗舰 PNG 未清偿；FIX40 视频简介未改**。B 站历史视频/简介保留旧口径，不作为 v0.2.0 签名/模型重测证据。
- 有限离线 DFM 不替代官方完整 DRC，不保证完整电气/实物正确；官方 validator 缺脚本 SKIP、live 项未跑，不写成通过。

## E. 核对命令与文档

```bash
python scripts/verify.py --all       # 预提交记录：离线 867 discovered / 865 passed / 0 failed / 0 errors / 2 skipped；证据段 PASS；validator/live 项 SKIP/NOT RUN
python docs/cc1-matrix/verify.py     # 仅归档哈希/机械一致性；SELF-REPORTED，不补模型原始回执
python docs/cc1-matrix/verify.py --source .  # 仅追加静态核心重算，不认证模型身份
```

正式 v0.2.0 说明见 [RELEASE_NOTES](docs/RELEASE_NOTES.md)，实际资产/限制见 [RELEASE_STATUS](docs/RELEASE_STATUS.md)；旧 CC1 详细材料保留在 [CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)。发布后的文档回填不改变已上传资产，后续修订另起版本。
