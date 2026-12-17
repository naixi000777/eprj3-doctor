# 版本关系与发布命名（v0.2.1 已发布 unsigned prerelease；历史 v0.2.0）

> **当前口径：** **v0.2.1 已作为 GitHub unsigned prerelease（未签名 Pre-release）公开发行。** 产品源码基线提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e` 已推送到 main；annotated tag `v0.2.1` 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46` 解引用该提交并已推送；Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>、`prerelease=true`、`draft=false`，5 个实际资产。两 EXE 实测 `NotSigned`；签名不列为 v0.2.1 目标，不称已签名/正式稳定版。现行状态见[发布与证据状态](../../RELEASE_STATUS.md)，正式说明见 [v0.2.1 公开发行说明](../../RELEASE_NOTES.md)；历史 **v0.2.0** 已发布事实保持独立，见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)。

## 1. 当前已发布身份与组件版本

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 当前已发布修复版本 | **v0.2.1（unsigned prerelease）** | 源码基线提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`；annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46` → 解引用该提交；Release id `486652121`，`prerelease=true`、`draft=false`。 |
| Python 包与 CANDIDATE | **0.2.1** | `pyproject.toml`、`__init__.py`、隔离 venv 安装 Release wheel 的 `__version__`/METADATA/CLI 均为 0.2.1；31 个产品文件与 tag 提交字节一致。Windows 包内 CANDIDATE 为 v0.2.1 unsigned prerelease 发布口径；已发布 wheel `eprj3_doctor-0.2.1-py3-none-any.whl` 296,378 B，SHA256 `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5`。 |
| Windows 便携版 | **0.2.1 已发布** | `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,326,801 B，SHA256 `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`。洁净 `36d5e0d…` 重建：`_build_info` `dirty=false`、`dirty_files=0`、core `0.2.1`、tag `release-0.2.1`、inputs 59、input_fingerprint `5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、**NotSigned**；包内 1230 文件哈希/manifest 通过。内置 EXE API 8/8 声明视图实测符合预期。 |
| 嘉立创 EDA 扩展 | **v0.3.2（v0.2.1 Release 复用同一历史资产）** | v0.2.1 Release 附件 `eprj3-doctor_v0.3.2.eext` 69,382 B，SHA256 `f0fa7dc0…bb1c38`；扩展源码 v0.2.0→v0.2.1 diff 为空，复用 v0.2.0 已实测并发布的同一 `.eext`，不是新构建文件。历史洁净重建本地 ignored 字节 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（JSZip 时间戳非确定性）非上传资产；真实 EDA 客户端 v0.3.2 复验未执行。历史 v0.3.1 未内嵌。 |
| 历史版本 | **v0.2.0（unsigned prerelease）** | 历史已发布基线提交 `caa6932…`，tag 对象 `ccaf0dc…`，Release id `486568183`；历史资产/验证见 §3。 |
| Project REAL | 内部研究展示，冻结材料标为 v2.1 | 不可全量复现，正式最终 JSON 待产出，不是 v0.2.0 或 v0.2.1 发布验收/发布资产。 |

- 组件身份彼此独立：v0.2.1 是当前已发布 Python/Windows 产品版本；EDA 扩展复用 v0.3.2 同一资产；Project REAL 不随产品发布号上升。
- 旧 `0.1.0` wheel/便携版、v0.3.1 扩展与旧 CC1 资产只属历史，不是当前修复版。旧 `competition-rc1` Release 正文已补注历史预发行/已知缺陷/由 v0.2.0 替代声明，旧 tag/资产未撤。

## 2. 当前已发布 v0.2.1 资产（实际 GitHub Release 身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

## 3. 历史已发布 v0.2.0 资产（仅追溯，不用于 v0.2.1）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

**扩展哈希区分（历史）：** v0.3.2 `.eext` 的 `f0fa…bb1c38` 是上传附件 digest，v0.2.0 与 v0.2.1 Release 复用同一资产；`4c6a…debd49bc` 只是历史洁净 HEAD 重建的本地 ignored 字节摘要（非上传资产），不因 ZIP 时间戳非确定性而改写资产 digest。

## 4. 历史 CC1、维护线与 v0.2.1 验证

- `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 `rc1`/`rc2`（`3d07c35…`）/`rc3`（`0270307…`）保持原 tag。旧 CC1 清单记录：Windows ZIP `833545e4…4f260`、wheel `0.1.0` `074c8311…62b3f`、扩展 `v0.3.1` `762a535f…5f39`、Project REAL V2.1 `ae381b50…11137`，只证明旧附件身份。
- `2aa7131` 修改过 `src/` 与测试，旧标签后并非只有文档/CI。v0.2.0 发布后先有 `a006af0` 文档回填，随后 `4cdbfb1`/`63649b2`/`f318d60` 等 CI、测试和打包可移植性维护**无运行时变化、含 CI/测试/打包维护**，不改已发布资产，不是“仅 docs-only”。之后进入含运行时修复的 v0.2.1，已提交、打 tag 并发布。
- **v0.2.1 实际验证（冻结提交 `36d5e0d…` 干净树）**：`scripts/verify.py --all` exit 0，离线 discovered **1001** / passed **999** / failed 0 / errors 0 / skipped 2（symlink），Offline PASS；12 fixtures 全 PASS；证据段 ARCHIVED PASS（清单 244 项）。Release wheel 隔离 venv 的版本/元数据/CLI 为 0.2.1、31 个产品文件与 tag 字节一致；wheel 独立测试 `ruleoff` exit3 INCONCLUSIVE/T002 `config_changed`，篡改基线 exit2 ERROR/`baseline_content_hash_mismatch`；Windows 洁净重建 dirty=false、版本资源 0.2.1.0/0.2.1、`NotSigned`、1230 文件哈希/manifest 通过，内置 EXE API 8/8 声明视图符合预期。以上为实际本地/构建/归档验证，不等同全部/独立最终验收或真实客户端验证。
- **托管 CI 与 tests-only 维护**：tag 源 `36d5e0d…` 首次 GitHub Actions 未绿仅因两个测试跨平台假设（Linux `rglob` 选页顺序、MIT P1 上游图片悬空 BLOB 官方校验 `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`（不触运行时/已发布资产），GitHub Actions run `50098405085` 全部 6 jobs `completed/success`（extension-verification、ubuntu 3.10/3.11/3.12、windows 3.11、upstream-compatibility）。tag/资产未改。
- **v0.2.0 历史验证**：离线 discovered **867** / passed **865** / skipped 2，Offline PASS，fixtures/证据段 PASS；当时 wheel/Windows/扩展验证见历史说明。仅属 v0.2.0，不替代 v0.2.1 结果。
- **保留限制**：v0.2.1 已发布但两 EXE `NotSigned`、签名非目标；真实 EDA 客户端 v0.3.2 未复验（复用同包不扩大为新验证）；未做独立干净 Windows 虚拟机最终验收；0.2.0 与 v0.2.1 模型兼容均未重测；Project REAL 正式最终 JSON 待产出、不可全量复现；FIX40 视频简介未改；扩展广场上架未宣称。v0.2.1 已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但专项逐 SHA256 审计仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE；仅 `typec-breath-led` 与 `mit-example` 来源已确认，残余派生待权利方确认/重派生，属发布后未清偿风险，不称全部替换/许可清零；历史旗舰 PNG 未清偿。旧 CC1 686/643、RC3 537、RC2 376 只属历史，不与 v0.2.0 的 867/865/2 或 v0.2.1 的 1001/999/2 混算。

#嘉立创EDA AI生态热身赛
