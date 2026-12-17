# 版本关系与发布命名（v0.2.0 已发布 unsigned prerelease）

> **状态口径（发布回填）：** **v0.2.0 修复候选已公开发行为 GitHub 未签名 Pre-release**。产品源码基线 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8` 已推送到 main，annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用该提交并已推送；Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>、`prerelease=true`、`draft=false`。发布后 main 仅文档回填（本次 docs-only commit），不改已发布资产。实际资产/测试/限制见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.0 发行说明](../../RELEASE_NOTES.md)。

## 1. 当前已发布身份与组件版本

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 已发布修复版本 | **v0.2.0（unsigned prerelease）** | 产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`；此前 5 修复提交已推送；发布后仅 docs 回填 |
| 发布 tag | annotated `v0.2.0` | tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` → 解引用 `caa6932…9ee8`，已推送；旧标签不移动 |
| GitHub Release | id `486568183` | <https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>；Pre-release=true、draft=false；5 个已上传资产见状态页/README |
| Python 包 | **0.2.0** | `pyproject.toml`、`__init__.py`、隔离 venv wheel `__version__`/METADATA/CLI 均 0.2.0；已发布 `eprj3_doctor-0.2.0-py3-none-any.whl` 274,386 B，SHA256 `d9b77743…e3a5a6` |
| Windows 便携版 | **0.2.0 本地洁净重建并已上传** | 已发布 `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,265,911 B，SHA256 `c6a18232…beef6`；`_build_info` head `caa6932…`、dirty=false/dirty_files=0、core0.2.0、tag release-0.2.0、input_fingerprint `83dc2585…f7832991`；两 EXE FileVersion0.2.0.0、ProductVersion0.2.0、ProductName EPRJ3 Doctor Studio、Company eprj3-doctor contributors；**两 EXE NotSigned**；包内1230文件哈希/输入清单通过，仅当前CANDIDATE无旧PRE-INTEGRATION |
| 嘉立创 EDA 扩展 | **v0.3.2 已作为 v0.2.0 Release 附件发布**；历史 v0.3.1 保持冻结 | 已上传 `eprj3-doctor_v0.3.2.eext` 69,382 B，**发布附件 SHA256 `f0fa7dc0…bb1c38`**（GitHub API digest）；本地旧候选被洁净重建覆盖，新 ignored `.eext` 同大小69,382 B、SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（JSZip 时间戳非确定性，非上传资产）；包内嵌 Apache原文/声明，版本三处0.3.2，扩展代理洁净HEAD回归通过；真实 EDA 客户端 v0.3.2 未复验。旧 v0.3.1 旧包未内嵌 |
| Project REAL 研究展示 | 冻结 `v2.1`；正式最终 JSON 待产出 | 内部研究加工展示包，不可全量复现，不是 v0.2.0 验收/发布资产；旧 RC3/RC2 材料保留历史标注 |

这些版本是组件身份：产品/源码/Python/Windows 0.2.0、扩展 v0.3.2、历史 REAL v2.1 各自独立，对外名称 EPRJ3 Doctor Studio。旧 `0.1.0` wheel/便携版与 v0.3.1 扩展只属历史 CC1，不是 v0.2.0 修复版；旧 Release 正文已补注被 v0.2.0 替代，旧 tag/资产未撤。

## 2. 已发布 v0.2.0 资产（实际 GitHub API 身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

**扩展哈希区分：** `f0fa…bb1c38` 是 GitHub Release 已上传附件 digest；`4c6a…debd49bc` 是洁净 HEAD `caa6932` 重跑 npm 重建后的本地 ignored 字节摘要。两者同源码同内容、同为69,382 B，ZIP 时间戳不同使容器哈希不同；不把已上传资产误称 `4c6a…`，也不把本地当前文件仍写 `f0fa…`。

## 3. 历史 CC1 冻结身份（仅追溯）

- `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 `rc1`/`rc2`（`3d07c35…`）/`rc3`（`0270307…`）保持原 tag。
- 旧 CC1 发行清单记录：Windows ZIP `833545e4…4f260`、wheel `0.1.0` `074c8311…62b3f`、扩展 `v0.3.1` `762a535f…5f39`、Project REAL V2.1 `ae381b50…11137`。这些只证明旧附件身份，不是 v0.2.0/v0.3.2 发布哈希。旧 Release id `485689953` 正文已 PATCH 历史预发行/缺陷/由 v0.2.0 替代声明并保留原正文；旧 tag/附件未动。
- `2aa7131` 修改过 `src/` 与测试，旧标签后并非只有文档/CI；`caa6932` 为已发布产品基线，本次 docs-only 回填不改变它。

## 4. 本轮测试与限制

- 实际发布记录：最终预提交 `scripts/verify.py --all` 离线 discovered **867** / passed **865** / failed0 / errors0 / skipped2（symlink），Offline PASS；fixtures 全 PASS；证据段 PASS（归档）；官方 validator 缺脚本 SKIP、live 未跑。wheel 隔离 venv 版本0.2.0与安全语义实测通过；Windows 洁净重建/版本资源/包完整性通过但仍 NotSigned；扩展代理洁净 HEAD `npm ci`/verify通过且包结构/许可内嵌见上。以上不等同全部验收或独立最终验收完成。
- **仍未完成/限制**：unsigned（两 EXE NotSigned）；真实 EDA 客户端 v0.3.2 未复验；未做独立干净 Windows 虚拟机最终验收；0.2.0 模型兼容未重测（仅 CC1 加工案例、非认证）；Project REAL 正式最终 JSON 待产出、不可全量复现；easyeda 示例许可待权利方确认、历史旗舰 PNG 未清偿；FIX40 视频简介未改；扩展广场上架未由本仓库宣称。旧 CC1 686/643、RC3 537、RC2 376 只属历史，不与本轮 867/865/2 skip 混算。

#嘉立创EDA AI生态热身赛
