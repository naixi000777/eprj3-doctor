# 版本关系与发布命名（v0.2.2 已发布 unsigned prerelease；历史 v0.2.1/v0.2.0）

> **当前版本入口：** 主产品已更新至 **v0.4.2**，最新说明见 [README](../../../README.md)、[ACCEPTANCE](../../../ACCEPTANCE.md) 与 [v0.4.2 发行说明](../../release/V0.4.2_RELEASE_NOTES.md)；下文保留 `v0.2.2` 历史记录。

> **当前口径：** **v0.2.2 已作为 GitHub unsigned prerelease（未签名 Pre-release）公开发行。** 最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876` 已推送；annotated tag `v0.2.2` 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28` 解引用该提交并已推送；Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`，实际 5 个资产；标题 `EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)`。两 EXE 实测 `NotSigned`/`timestamped=false`，签名不作为本轮目标/成果，不称已签名/正式稳定版。现行状态见[发布与证据状态](../../RELEASE_STATUS.md)，正式说明见 [v0.2.2 公开发行说明](../../RELEASE_NOTES.md)；历史 v0.2.1/v0.2.0 见 [v0.2.1 历史说明](../../release/V0.2.1_RELEASE_NOTES.md)与 [v0.2.0 历史说明](../../release/V0.2.0_RELEASE_NOTES.md)。

## 1. 当前已发布身份与组件版本

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 当前已发布修复版本 | **v0.2.2（unsigned prerelease）** | 源码基线 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`；annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28` → 解引用该提交；Release id `486751144`，`prerelease=true`、`draft=false`。 |
| Python 包与长描述 | **0.2.2** | 静态 `pyproject.toml`/`__init__.py` 0.2.2，`readme = "packaging/PYPI_README.md"` 稳定包装说明；从 tag 洁净克隆 `python -m build`，`verify_pypi_metadata.py` PASS，Name eprj3-doctor/Version0.2.2/Requires-Python>=3.10/License MIT/text/markdown；安装后 METADATA Description 稳定 4768 chars 无禁词；隔离 venv `--no-index --no-deps` 安装后 `__version__`/METADATA/CLI 均 0.2.2，隔离安装 N-01/pin/lowrisk 37 tests OK。内部 sdist 未发布，provenance 115 文件 PASS。已发布 wheel `eprj3_doctor-0.2.2-py3-none-any.whl` 293,145 B，SHA256 `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916`。旧 v0.2.1 wheel 不改，版本字段正确但内嵌预发布草案长描述属历史附件。 |
| Windows 便携版 | **0.2.2 已发布** | `EPRJ3-Doctor-Studio-Windows-x64.zip` **20,293,044 B**，SHA256 `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f`。从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` core0.2.2、build_tag `release-0.2.2`、head_commit `c27e1f0…`、working_tree_dirty=false、dirty_files=[]、inputs59、input_fingerprint `da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**NotSigned/timestamped=false**；构建生成1222文件SHA256，独立 `verify_build.py` 输入/manifest/package SHA/ZIP一致，含SHA扫描1223文件 provenance PASS。发布EXE实际API 8/8声明视图符合预期。 |
| 嘉立创 EDA 扩展 | **v0.3.2（v0.2.2 Release 复用同一历史资产）** | Release 附件 `eprj3-doctor_v0.3.2.eext` 69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；v0.2.0..v0.2.2 extensions 源码 diff 为空，复用 v0.2.0/v0.2.1 同包，不是新构建字节。历史洁净重建本地 ignored 字节 `4c6a8594…debd49bc`（JSZip 时间戳非确定性）非上传资产；真实 EDA 客户端 v0.3.2 未复验、扩展广场上架未宣称。旧 v0.3.1 未内嵌。 |
| 历史版本 | **v0.2.1（unsigned prerelease）** | 提交 `36d5e0d…`，tag 对象 `1b4d446…`，Release id `486652121`；5 个历史资产与旧树遗留风险见 §3。更早 v0.2.0 见 §4。 |
| Project REAL | 内部研究展示，冻结材料标为 v2.1 | 不可全量复现，正式最终 JSON 待产出，不是 v0.2.0/v0.2.1/v0.2.2 发布验收/发布资产。 |

- 组件身份独立：v0.2.2 是当前已发布 Python/Windows 产品；扩展复用 v0.3.2 同资产；Project REAL 不随发布号上升。
- 旧 `0.1.0` wheel/便携版、v0.3.1 扩展与旧 CC1 资产只属历史，不是当前修复版。旧 `competition-rc1` 正文已补注历史预发行/由 v0.2.0 替代声明，旧 tag/资产未撤。

## 2. 当前已发布 v0.2.2 资产（实际 GitHub Release 身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.2-py3-none-any.whl` | 293,145 | `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,293,044 | `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.2-source.zip` | 16,746,939 | `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54` |
| `SHA256SUMS.txt` | 391 | `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f` |

- source ZIP 为最终 tag 的 `git archive`；扩展为复用旧包。最终 provenance：wheel37、sdist115（内部未发布）、source ZIP1116、eext16、Win ZIP1223、解包目录1223 全 PASS violations0；脚本修复真实 setuptools sdist 目录成员误报（安全目录成员接受、link/special 仍拒绝，回归在最终 tag）。

## 3. 历史已发布 v0.2.1 资产（仅历史，不用于 v0.2.2）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- v0.2.1 历史验证：冻结提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0，离线 discovered 1001 / passed 999 / skipped 2，12 fixtures PASS、证据 ARCHIVED PASS（当时 244 项）；wheel 隔离安装/语义、Windows 洁净重建 0.2.1.0/0.2.1/NotSigned、内置 EXE 8/8 通过。仅属 v0.2.1。
- v0.2.1 托管 CI：tag 源首次未绿仅因两处测试跨平台假设（Linux rglob 选页顺序、MIT P1 上游图片悬空 BLOB `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 main `a4dee41` tests-only 维护 run `50098405085` 全 6 jobs 成功。tag/资产未改。
- v0.2.1 保留风险：旧 wheel 内嵌预发布草案长描述不改；旧树当时仍有旧 easyeda 派生 11 目录/265 文件等残余、旧 raw 仅撤回 google 1 份、旧 tags/附件/Git 历史/历史 rc3 PNG 未撤回、不称旧历史已清偿；详见 [v0.2.1 历史说明](../../release/V0.2.1_RELEASE_NOTES.md)。

## 4. 历史已发布 v0.2.0 资产与当前/历史边界

| v0.2.0 历史资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- v0.2.0 发布后先有文档回填，随后 CI/测试/打包维护**无运行时变化、含 CI/测试/打包维护**（不是仅 docs-only），不改已发布资产；再进入 v0.2.1、v0.2.2。v0.2.0 历史离线 867/865/2 skip；CC1 686/643 仅历史，不与 v0.2.1 的 1001/999/2 或 v0.2.2 的 1096/1091/5 混算。
- **当前 v0.2.2 验证与边界**：发布源干净树实际 full exit0：离线 1093/1088/pass、failed0/errors0/skip5，official-validator 3/3，合计 1096/1091/5；12 fixtures PASS、证据 238、provenance 1116/unresolved0；独立干净克隆 offline 1093/1086/skip7、official3/3、证据/provenance PASS；新专项92；Chrome 原13/13+diff8/8；发布源 GitHub Actions run `50111087730` 8/8 jobs 成功（回填提交 CI 由 lead 推送后核验，不在文档预称已绿）。
- **当前树许可/隐私**：台账/门禁 `--all-tree` `files_scanned=1116 unresolved=0 approved_roots=12 first_party_roots=5`；12 个 MIT roots（原 typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例，新字节/新 ID、各 NOTICE/SPDX/哈希，非旧 easyeda 改名）＋5 first-party（drc-cases 自创合成＋4 个原自有最小样例）；旧 292 旧文件/52 闭环副本不再当前树，旧 tags/附件/Git 历史/旧 easyeda 风险/历史 rc3 PNG 未撤回、不称旧历史清偿、非法律意见。当前树 7/7 隐私撤回、238 清单/27 archive 文件；旧 raw/旧附件不清除。模型全版本未重测、非官方认证；Project REAL 内部研究不可全量复现、正式最终 JSON 待产出；真实 EDA 客户端/干净 VM 最终验收、FIX40 等边界保留；**可选 BOM 归一未实施，继续保守拆行**。

#嘉立创EDA AI生态热身赛
