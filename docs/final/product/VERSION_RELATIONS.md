# 版本关系与发布命名（v0.2.1 开发候选；历史 v0.2.0 已发布）

> **当前口径：** 当前源码是 **v0.2.1 开发/候选版本（unsigned prerelease 草案，尚未发布）**，`pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 均为 **0.2.1**；签名不列为 v0.2.1 目标。尚无 `v0.2.1` tag、Release URL、GitHub Release id、已上传附件或最终摘要；最终验证、构建与发布事实由 lead 回填。历史 **v0.2.0** 已作为 GitHub unsigned Pre-release 发布（提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`、annotated tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` → 解引用该提交、Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>、`prerelease=true`、`draft=false`）；其资产与验证保持历史身份。现行状态见[发布与证据状态](../../RELEASE_STATUS.md)，当前草案见 [v0.2.1 候选发行说明](../../RELEASE_NOTES.md)，历史说明见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)。

## 1. 当前开发候选与组件关系

| 层次 | 当前标识/版本 | 说明 |
|---|---|---|
| 当前开发候选 | **v0.2.1（未发布，unsigned prerelease 草案）** | 源码 `0.2.1`；无 tag/Release/已上传附件；最终全量数、构建和发布地址待冻结后回填，不称已发布/已签名/v0.2.1 已通过。 |
| Python 包元数据 / CANDIDATE | 源文件口径 **0.2.1** | `pyproject.toml`/`__init__.py` 已升 0.2.1；打包源 `CANDIDATE.txt` 已按 v0.2.1 unsigned prerelease 发布包口径维护，不再保留“0.2.0 候选、尚未发布”旧文字。生成 wheel 的 METADATA/版本与 Windows 包内 CANDIDATE/FileVersion/ProductVersion 须在冻结构建实测，当前不宣称已有成品。 |
| 历史产品版本 | **v0.2.0** | 历史已发布 unsigned prerelease；产品基线 `caa6932…`，tag 对象 `ccaf0dc…`，Release id `486568183`；5 个实际资产的名称/大小/摘要见 §2，不回写、不移动、不替换。 |
| 历史扩展组件 | **v0.3.2** | 已作为历史 v0.2.0 Release 附件提供（69,382 B，附件 digest `f0fa7dc0…bb1c38`）；旧 v0.3.1 冻结。真实 EDA 客户端 v0.3.2 未复验。v0.2.1 无新扩展附件发布事实。 |
| Project REAL | 内部研究展示，冻结材料标为 v2.1 | 不可全量复现，正式最终 JSON 待产出，不是 v0.2.0 或 v0.2.1 候选验收/发布资产。 |

- 当前组件身份彼此独立：v0.2.1 指正在开发的 Python/Windows 产品候选；扩展组件保留其实际 v0.3.2 历史身份；REAL 不随产品发布号上升。
- 旧 `0.1.0` wheel/便携版与 v0.3.1 扩展只属历史 CC1，不是修复版。旧 Release 正文已补注历史预发行/已知缺陷/由 v0.2.0 替代声明，旧 tag/资产未撤。

## 2. 历史已发布 v0.2.0 资产（GitHub API 实际身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

**扩展哈希区分（历史）：** `f0fa…bb1c38` 是 v0.2.0 Release 已上传附件 digest；`4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc` 是历史洁净 HEAD `caa6932` 重跑 npm 重建后的本地 ignored 字节摘要，属于非上传资产。两者同源码同内容、同为 69,382 B，ZIP 时间戳不同使容器哈希不同；不把已上传资产误称 `4c6a…`，也不把历史本地文件写成 `f0fa…`。这些与新版本构建无关。

## 3. 历史 CC1 与发布后维护

- `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 `rc1`/`rc2`（`3d07c35…`）/`rc3`（`0270307…`）保持原 tag。
- 旧 CC1 发行清单记录：Windows ZIP `833545e4…4f260`、wheel `0.1.0` `074c8311…62b3f`、扩展 `v0.3.1` `762a535f…5f39`、Project REAL V2.1 `ae381b50…11137`。这些只证明旧附件身份，不是 v0.2.0/v0.3.2 发布哈希。
- `2aa7131` 修改过 `src/` 与测试，旧标签后并非只有文档/CI。v0.2.0 发布后先有 `a006af0` 文档回填，随后 `4cdbfb1`/`63649b2`/`f318d60` 等 CI、测试和打包可移植性维护**无运行时变化、含 CI/测试/打包维护**，不改已发布资产，不是“仅 docs-only”。当前已进入含运行时改动的 v0.2.1 候选开发，也不是 docs-only。

## 4. 历史验证与仍保留限制

- **v0.2.0 历史验证**：发布预提交 `scripts/verify.py --all` 离线 discovered **867** / passed **865** / failed 0 / errors 0 / skipped 2（symlink），Offline PASS；fixtures 全 PASS；证据段 PASS（归档）；官方 validator 缺脚本 SKIP、live 未跑。wheel 隔离 venv 版本 0.2.0 与安全语义经历史实测；Windows 洁净重建/版本资源/包完整性通过但两 EXE `NotSigned`；扩展历史回归与包内许可事实见来源页。以上**仅属 v0.2.0**，不等同全部/独立验收完成，也不证明 v0.2.1 已通过。
- **v0.2.1 验证待冻结回填**：最终全量审计数、METADATA/CLI、Windows 构建、附件摘要与特定专项结果以 lead 冻结前真实记录为准，不用 v0.2.0 数字代填。
- **未完成/限制**：v0.2.1 未发布；签名非目标；真实 EDA 客户端 v0.3.2 未复验；未做独立干净 Windows 虚拟机最终验收；0.2.0 与 v0.2.1 模型兼容均未重测（仅 CC1 加工案例、非认证）；Project REAL 正式最终 JSON 待产出、不可全量复现；历史旗舰 PNG 未清偿；FIX40 视频简介未改；扩展广场上架未宣称。v0.2.1 当前候选已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但专项逐 SHA256 审计仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE；仅 `typec-breath-led` 与 `mit-example` 来源已确认，残余派生待权利方确认/重派生，属未关闭风险，不称全部替换/许可清零；见[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md) §2.2，不混写为旧权利方确认。旧 CC1 686/643、RC3 537、RC2 376 只属历史，不与 v0.2.0 的 867/865/2 skip 或 v0.2.1 候选混算。

#嘉立创EDA AI生态热身赛
