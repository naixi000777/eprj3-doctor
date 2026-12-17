# EPRJ3 Doctor Studio v0.2.1 已发布验收台账（unsigned prerelease）

> **当前结论：** v0.2.1 修复候选已作为未签名 GitHub **Pre-release** 公开发行。产品源码基线提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e` 已推送，annotated tag `v0.2.1` 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46` 解引用该提交并已推送；Release id `486652121`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>，`prerelease=true`、`draft=false`，5 个实际资产。**本页记录 v0.2.1 的实际本地/构建/归档验证与仍保留的限制，不宣称全部验收或独立最终验收完成；两 EXE 实测 `NotSigned`，签名不列为 v0.2.1 目标。** 本次发布后回填只改文档，不改源码、构建物、evidence 或已上传资产；tag 源本地全量 exit0，发布后 tests-only 维护提交 `a4dee41` 的托管 CI 已全部成功（见 A3/A12）。

## A. v0.2.1 已发布版本的验收/限制台账

| 编号 | 项目 | 状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 版本、提交与 tag | **已发布（unsigned prerelease）** | 源码基线 `36d5e0d5917a20dbd5409f51c18d130006722a7e`；annotated tag `v0.2.1` 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46` 解引用该提交；GitHub Release id `486652121`，`prerelease=true`、`draft=false`，URL 见上。真实开发 provenance 见 [provenance](docs/DEVELOPMENT_PROVENANCE.md)，该页旧计数为历史快照，不重写历史或补造原始会话/动机。 |
| A2 | 版本元数据、wheel 与 CANDIDATE | **实测通过** | `pyproject.toml`、`__init__.py`、隔离 venv 安装的 Release wheel `__version__`/METADATA/CLI 均 **0.2.1**；wheel 内 31 个产品文件与 tag 提交逐字节一致、0 失配。Windows 包内 CANDIDATE 为 v0.2.1 unsigned prerelease 发布口径（不再写 0.2.0“尚未发布”旧占位），实测见 A5。 |
| A3 | 干净树全量离线/证据门禁与托管 CI | **本地 PASS；tag 首次托管 CI 未绿仅因测试跨平台假设，tests-only 后续维护 CI 全绿** | 在冻结提交 `36d5e0d…` 干净工作树执行 `python scripts/verify.py --all`：**exit 0**；离线 discovered **1001** / passed **999** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink），`Offline verification: PASS`；**12 个 fixtures 全 PASS**；证据段 `[ARCHIVED] Evidence integrity ... verified` PASS（SHA-256 清单 **244 项**，矩阵 coverage/rows 与 reconciliation 通过）。官方 validator integration 缺 `validate-source.js` 为 SKIP，live EDA/模型调用未执行。tag 源首次 GitHub Actions 失败仅因 Linux `rglob` 选页顺序与 MIT P1 上游图片悬空 BLOB 官方校验 `REF_DANGLING` 两个测试跨平台假设；不伪称 tag 自身托管 CI 首跑已绿。发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`（不触运行时/已发布资产），GitHub Actions run `50098405085` 全部 6 jobs `completed/success`（extension-verification、ubuntu 3.10/3.11/3.12、windows 3.11、upstream-compatibility）。这些不等同独立最终验收或真实客户端完成。 |
| A4 | wheel 隔离安装与语义实测 | **实测通过** | Release wheel 在隔离 venv 安装：`__version__`/METADATA/CLI 均 0.2.1。独立实测关规则演示 `ruleoff`：退出码 **3 / INCONCLUSIVE**、T002 reason **`config_changed`**；真正篡改基线：退出码 **2 / ERROR**、reason **`baseline_content_hash_mismatch`**。合法配置变化与基线篡改正确分离。 |
| A5 | Windows 洁净 HEAD 重建、版本资源、签名、内置 EXE API | **重建/包校验与声明视图通过；两 EXE NotSigned；未做独立干净 VM 最终验收** | Release ZIP `EPRJ3-Doctor-Studio-Windows-x64.zip`，20,326,801 B，SHA256 `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`。从干净 `36d5e0d…` 重建：`_build_info` `head_commit=36d5e0d…`、`dirty=false`、`dirty_files=0`、`core=0.2.1`、`tag=release-0.2.1`、inputs 59、`input_fingerprint=5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、**`NotSigned`**；包内 CANDIDATE/METADATA 与 1230 文件哈希/manifest 校验通过。实际启动内置 EXE API，**8/8 声明视图均符合预期**：`material error` FAIL（1）、`material fixed` PASS（0）、`material compare` PASS（0）、`connector compare` FAIL（1）、`connector before` PASS（0）、`fakefix deleted` FAIL（1）、`ruleoff` INCONCLUSIVE（3，T002 `config_changed`）、`moved` FAIL（1）。独立干净 Windows 10/11 虚拟机最终端到端验收未执行。 |
| A6 | EDA 扩展 v0.3.2 资产与复用 | **资产已随 v0.2.1 Release 可用；复用已实测历史包；真实 EDA 客户端 v0.3.2 复验未执行** | v0.2.1 Release 资产 `eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；扩展源码 v0.2.0→v0.2.1 diff 为空，复用 v0.2.0 已实测并发布的同一 `.eext`，不是新构建文件。包内嵌 `LICENSES/Apache-2.0.txt` 原文（10,882 B，SHA256 `4822eb00…622e4`）与第三方/修改声明；历史洁净重建本地 ignored 字节 `4c6a8594…debd49bc` 因 JSZip 时间戳非确定性，非上传资产。真实嘉立创 EDA 客户端未复验、扩展广场上架未宣称。 |
| A7 | 模型兼容性 | 加工案例，非认证；v0.2.0 与 v0.2.1 均未重测 | CC1 后 4 输入/28 份加工回答、渠道返回七个模型 ID、作者记录 27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 有可机械复核 ID 抄写异常）；原始完整回执/上游认证缺失，型号仅为渠道返回名。**不等同任何厂商官方认证；v0.2.1 未重测模型兼容性**，不称官方认证/全部兼容；旧 CC1/RC2/RC3 归档只作历史。 |
| A8 | Project REAL | 内部研究展示，不可全量复现，正式最终 JSON 待产出 | 内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收，也不是 v0.2.0/v0.2.1 发布验收；原始 runs/workspaces、冻结规格/基线与官方回执未公开。T06 披露较完整、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE 后果，原始报告未公开，只按加工审计引文强度，不作全量认证或隐瞒判定。 |
| A9 | 第三方许可与残余风险 | **v0.2.1 发布后仍未清偿，不称全部替换/清零** | `typec-breath-led`（`linxi27667/agent-eda-flow @ fb441236…`，MIT，Jeason Liu）及新增派生 `tests/fixtures/mit-example` 来源/Notice/逐文件哈希明确；旧 `tests/fixtures/eprj3-example` 独立目录已从当前发布树删除、专项测试改指 MIT 派生样例。**但专项逐 SHA256 审计发现当前发布树仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE**（good-board/project、dfm-testpoint 各 13；dfm-annular、dfm-clearance、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net 各 12；drc-cases 12 场景 144；multiboard-scope 约 11+）。仅 `typec-breath-led` 与 `mit-example` 来源已确认；残余派生待权利方确认/重派生，属 v0.2.1 未关闭风险。历史 rc3 旗舰 PNG 14 张仍存、Git 历史保留，**未清偿**；P01/P03 设计源不分发。详见 [来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md) §2.2与 [第三方声明](THIRD_PARTY_NOTICES.md)。 |
| A10 | 公开发行与资产 | **已发布（unsigned prerelease）** | Release id `486652121`、URL 见上；5 个实际资产：wheel 296,378 B `f9d02857…584c5`；Windows ZIP 见 A5；扩展见 A6；源码 `eprj3-doctor-0.2.1-source.zip` 18,555,885 B `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c`；`SHA256SUMS.txt` 395 B `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b`。完整 SHA256 见[当前状态](docs/RELEASE_STATUS.md)/README/发行说明。 |
| A11 | 证据归档隐私 | **当前树/当前清单已撤回 raw；历史边界保留** | 证据清单 **244 项**；`evidence/archive/.../google-adapter-identity.txt` 的未脱敏 raw 已从当前树与清单移除，旧哈希只作 legacy/账本 `privacy_withheld` 历史锚，不伪造哈希；已脱敏的当前 `docs/ai-runs/google-adapter-identity.txt` 仍绑定原 SHA256。其他 30 项原件及 6 个脱敏 raw 继续硬校验。旧 raw 仍可能存在于 Git 历史对象/旧冻结附件，不称历史对象清除。详见[证据对账](evidence/RECONCILIATION.md)。 |
| A12 | 发布后变更边界与历史版本 | **tag/资产冻结；发布后 a4dee41 tests-only 维护后 CI 全绿；本次仅文档回填** | 发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不触产品运行时/已发布附件/tag/资产，使 GitHub Actions run `50098405085` 全 6 jobs 成功；不伪称 tag 源首次托管 CI 已绿。本次文档回填仅改 docs/README/ACCEPTANCE/第三方声明/文档测试，不改源码、构建物、evidence、tag 或已上传资产。v0.2.0 发布后先有文档回填，随后 CI/测试/打包可移植性维护**无运行时变化、含 CI/测试/打包维护**，不改已发布资产（不是仅 docs-only）；再进入含运行时修复的 v0.2.1。v0.2.0 的 wheel/Windows/扩展/源码/SHA256SUMS 实际资产与历史验证保留见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)。旧 `competition-rc1` Release id `485689953` 的原 tag/附件未动，正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明。 |

## B. 已发布 v0.2.1 资产摘要（GitHub Release 实际身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

扩展资产为复用已实测且扩展源码 diff 为空的 v0.3.2 `.eext`，其摘要与历史附件一致；wheel/Windows/源码 ZIP/SHA256SUMS 为 v0.2.1 新上传资产。

## C. 历史已发布 v0.2.0（unsigned prerelease，不套给 v0.2.1）

- v0.2.0 已作为未签名 GitHub Pre-release 发布：产品提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`，Release id `486568183`，`prerelease=true`、`draft=false`；当时两 EXE `NotSigned`。实际资产：wheel 274,386 B `d9b77743…e3a5a6`；Windows ZIP 20,265,911 B `c6a18232…beef6`；扩展 `f0fa7dc0…bb1c38`；源码 18,495,900 B `c428b2c8…7420e`；SHA256SUMS 395 B `841a781d…3d`（完整值见历史说明）。
- v0.2.0 历史验证：离线 discovered **867** / passed **865** / failed 0 / errors 0 / skipped **2**，Offline PASS；fixtures 全 PASS、证据段 PASS；官方 validator 缺外部脚本 SKIP、live 未跑。这些仅属 v0.2.0 历史记录，不证明 v0.2.1 已通过，也不扩大为全部/独立验收完成。
- 历史 RC2 机器矩阵口径：**6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）**仅是旧归档锚，不是 v0.2.1 模型重测/官方认证。当前 `docs/ai-runs` 混有 14 组 RC2 原件与 12 组 RC3 重跑件，旧件另存，逐项见[证据对账](evidence/RECONCILIATION.md)。

## D. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（未重新认证，不与 v0.2.0/v0.2.1 混算） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` Pre-release 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 tag/附件未动，正文已标注被 v0.2.0 替代。 |
| 历史测试数字 | 项目方记录 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 中 642 通过、1 跳过。完整独立验收原件未公开，只属旧冻结项目方记录，不与 v0.2.0 的 867/865/2 skip 或 v0.2.1 的 1001/999/2 skip 混算。 |
| 历史产品规格/Windows | CC1 的 18 断言/13 MCP/旧 Windows 脏构建未签名等保留历史口径；旧 Windows ZIP 哈希只证旧附件完整性。 |
| 历史模型 | 加工案例非官方认证，v0.2.0 与 v0.2.1 未重测。历史 RC2 机器清单锚为 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）；当前 `docs/ai-runs` 混有 14 组 RC2 原件与 12 组 RC3 重跑件，旧件另存。 |
| 历史 Project REAL | V2.1 内部研究不可全量复现，正式最终 JSON 待产出，T03/T06 只按加工引文强度。 |
| 历史许可 | 旧 v0.3.1 未内嵌 Apache；v0.3.2 已上传包内嵌原文；旧 easyeda 独立样例无明确许可，rc3 旗舰 PNG 14 张未清偿，P01/P03 设计源不分发。v0.2.1 新增 MIT 派生样例并删旧目录，但残余 11 目录/265 文件未清偿，不反写历史或宣称清零。 |

## E. 保留的边界与未完成项

- **已发布 unsigned prerelease**：v0.2.1 两 EXE 实测 `NotSigned`；签名不列为目标，不称有效签名、已签名或稳定正式版；不宣称全部/独立最终验收完成。
- 真实 EDA 客户端 v0.3.2 复验未执行；独立干净 Windows 10/11 虚拟机最终验收未做；v0.2.1 模型未重测；Project REAL 正式最终 JSON 待产出；历史旗舰 PNG 与旧 rc3 归档未清偿；FIX40 视频简介未改；扩展广场上架未由本仓库宣称。
- 许可残余：当前发布树仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与原无许可样例逐字节相同且无 NOTICE，待权利方确认/重派生；不称全部替换/许可清零/已清偿。
- 有限离线 DFM 不替代官方完整 DRC/实物验证；官方 validator 缺脚本与 live 项未跑时保持 SKIP/NOT RUN，不写成通过。

## F. 核对命令

```bash
python scripts/verify_evidence.py          # 当前清单/矩阵/账本：244 项；隐私撤回规则见 evidence/README.md
python scripts/build_compat_manifest.py --check
python scripts/verify.py --all             # 冻结提交 36d5e0d… 干净树：离线 1001/999/2 skip，12 fixtures PASS，证据 ARCHIVED PASS
python docs/cc1-matrix/verify.py           # 仅 CC1 归档哈希/机械一致性；SELF-REPORTED，不补模型原始回执
```

现行口径见 [发布与证据状态](docs/RELEASE_STATUS.md)；正式发行说明见 [v0.2.1 公开发行说明](docs/RELEASE_NOTES.md)；历史见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)与 [CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)。
