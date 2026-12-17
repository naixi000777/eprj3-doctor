# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试。EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供确定性硬件工程验收、设计约束回归和只读体检：把设计要求写成声明式测试，对 `.eprj3` 工程独立计算 PASS / FAIL / INCONCLUSIVE，不靠模型自述。

> 参赛赛事：嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道（[赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)）。
> 自有代码许可证：[MIT](LICENSE)。环境：Python 3.10+（核心运行时零第三方依赖）。上游仓库：[naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor)。
> **现行状态唯一入口：[发布与证据状态](docs/RELEASE_STATUS.md)。** **当前源码是 v0.2.2 代码/合规整改候选（unsigned prerelease 草案，尚未发布）**：静态版本 0.2.2，尚无 `v0.2.2` tag、Release、已上传资产、最终 SHA256 或最终托管 CI/全量结果，最终发布事实待 lead 冻结/构建后回填；草案见 [v0.2.2 整改与候选说明](docs/RELEASE_NOTES.md)。**最近一次已发布版本是历史 v0.2.1（unsigned prerelease）**：提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`，实际资产/历史验证/遗留风险见 [v0.2.1 历史公开发行说明](docs/release/V0.2.1_RELEASE_NOTES.md)。更早 v0.2.0 见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)。v0.2.2 目标为 unsigned prerelease，签名不在目标内；不称已签名、已发布或全部/独立验收完成。本页标「历史」的数字只适用于对应旧版本，不能套给 v0.2.2。

## 当前版本状态

| 对象 | 真实状态（v0.2.2 整改候选阶段） |
|---|---|
| 当前整改候选 v0.2.2（尚未发布） | 源码静态版本 **0.2.2**；整改范围含 N-01 基线真值/外部锚（`test_v022_baseline_trust` 14 项）、C-R09 引脚确认精度（`test_v022_pin_classification` 9 项）、P2 投影 v4/logical+raw board_uuid/非有限坐标/量纲矛盾、稳定 wheel 长描述、当前树许可 provenance 与 7/7 隐私撤回；BOM/launcher 等低风险收尾与最终全量/构建/发布资产/CI 尚待 lead 收尾回填，不预称通过。 |
| 包元数据 / wheel 根治 | `pyproject.toml` 的 `readme` 指向稳定 `packaging/PYPI_README.md`（无“尚未发布/待验证”等时间性状态），目标是 v0.2.2 wheel 长描述不再嵌根 README 状态；旧 v0.2.1 wheel 不改，其内嵌长描述为构建时冻结的预发布草案，版本字段正确但文本属历史。v0.2.2 实际 METADATA/CLI/隔离安装待构建实测。 |
| 当前树许可 provenance | 机器台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁入 `verify.py --all`/CI，支持 `--all-tree --release-zips`。当前树本地实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`。12 个 MIT roots＝typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例（新字节/新 ID/每目录 NOTICE+SPDX/哈希，非旧 easyeda 改名）；5 个 first-party＝drc-cases 自创合成＋4 个原本自有最小样例。旧 10 个 board-shaped fixtures 292 个旧文件不再保留当前树；4 个 docs 闭环工程副本 52 文件已从当前树移除，保留派生脚本/报告/hash。v0.2.2 发布 ZIP 的 `--release-zips` 复扫待最终构建。**旧 tags/附件/Git 历史/rc3 PNG 旧风险未撤回、不称历史已清除。** |
| 当前树证据隐私 | 7/7 脱敏前 raw 均 `privacy_withheld: true`、`original_bytes_available: false`、非空原因；当前 `evidence/checksums.sha256` **238 项**、`archive/**` **27 文件**（24 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication` 无 raw；7 份脱敏副本独立绑定原 `new_sha256`，原字节异名复现等负向门禁有效。旧 Git 历史/旧附件原件无法撤回，不称历史清除。 |
| 历史已发布 v0.2.1（unsigned prerelease） | 已发生事实：提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag `v0.2.1` 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>（`prerelease=true`、`draft=false`）。历史验证：离线 1001/999/2 skip、12 fixtures PASS、证据 ARCHIVED PASS（当时 244 项）；wheel 隔离安装/语义、Windows 洁净重建 0.2.1.0/0.2.1/NotSigned/1230 清单/内置 EXE 8/8 通过。两 EXE 当时实测 NotSigned。 |
| 历史 v0.2.1 托管 CI 与遗留 | tag 源 `36d5e0d…` 首次 GitHub Actions 未绿仅因测试跨平台假设（Linux rglob 选页顺序、MIT P1 图片悬空 BLOB `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 `a4dee41` 仅改两个测试文件、不触运行时/附件，run `50098405085` 全部 6 jobs 成功。v0.2.1 旧树仍有旧 easyeda 派生残余（当时 11 目录/265 文件等）、旧 raw 与旧 wheel 草案长描述等风险，不追改；见 [v0.2.1 历史公开说明](docs/release/V0.2.1_RELEASE_NOTES.md)。 |
| 历史 v0.2.0（unsigned prerelease） | 提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`；tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`；Release id `486568183`；历史离线 867/865/2 skip、fixtures/证据 PASS；当时两 EXE NotSigned。v0.2.0 发布后先有 `a006af0` 文档回填，随后 CI/测试/打包维护**无运行时变化、含 CI/测试/打包维护**（不是仅 docs-only）；这些数字仅属 v0.2.0。 |
| 历史 CC1 Pre-release | 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`。旧 Release id `485689953` 的原 tag/附件保留未撤，正文已 PATCH 加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文；仅历史追溯。 |

### 历史已发布 v0.2.1 资产（最近已发布版本，不是 v0.2.2 产物）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| [eprj3_doctor-0.2.1-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.1/eprj3_doctor-0.2.1-py3-none-any.whl) | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.1/EPRJ3-Doctor-Studio-Windows-x64.zip) | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.1/eprj3-doctor_v0.3.2.eext) | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [eprj3-doctor-0.2.1-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.1/eprj3-doctor-0.2.1-source.zip) | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.1/SHA256SUMS.txt) | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

> 上表是已发生的 v0.2.1 历史资产身份，不代表 v0.2.2 已发布或继承其哈希。v0.2.1 的冻结细节（含 wheel 内嵌预发布草案长描述、旧树许可残余、当轮隐私仅撤回 1 份等）见 [v0.2.1 历史公开发行说明](docs/release/V0.2.1_RELEASE_NOTES.md)；v0.2.0 资产见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)。

### 历史已发布 v0.2.0 资产（GitHub Release 实际身份，仅追溯）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| [eprj3_doctor-0.2.0-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3_doctor-0.2.0-py3-none-any.whl) | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/EPRJ3-Doctor-Studio-Windows-x64.zip) | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3-doctor_v0.3.2.eext) | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [eprj3-doctor-0.2.0-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3-doctor-0.2.0-source.zip) | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/SHA256SUMS.txt) | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

### CC1 历史记录（不是当前验收）

- **历史验收表记录**：冻结 CC1 在 2026-12-17 的 Windows / Python 3.11.9 环境记录为 686 项（683 离线 + 3 官方格式集成）中 **685 通过、1 平台跳过、0 失败、0 错误**；643 项核心测试记录 642 通过、1 跳过。仅属历史快照的项目方记录，不与 v0.2.2 或 v0.2.1/v0.2.0 的实测混算。
- **历史发行身份与边界**：CC1 旧 Windows 包由历史 RC3 `0270307…` 的脏工作树构建、包内 `CANDIDATE.txt` 为旧字样、二进制未签名；旧包的 SHA256 只证明冻结附件完整性，不证明由 `competition-rc1` 洁净重建或含后续修复。详见 [CC1 发行记录](docs/final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)与[版本关系](docs/final/product/VERSION_RELATIONS.md)。
- **旧附件保留（仅历史追溯）**：旧 v0.2.0/v0.2.1、CC1 Windows 包、旧 `0.1.0` wheel、v0.3.1 扩展、Project REAL V2.1 包等历史 tag/附件保留未撤；旧 v0.3.1 扩展未内嵌 Apache 全文；旧 easyeda 样例与旧派生风险没有被本次整改从旧历史中清除。**v0.2.2 尚未发布，没有新的下载资产；当前最新已发布仍为历史 v0.2.1，其冻结风险须一并知悉。**

## 模型兼容性：加工后的诊断案例（未认证、v0.2.2 未重测）

- [CC1 诊断案例归档](docs/cc1-matrix/README.md)是作者在 CC1 发行**之后**补充的加工记录：4 份固定输入、渠道返回的七个模型 ID、28 份加工后的回答文本/标签。作者记录其中 27 份符合其事实判据、六个模型 ID 的归档判定为 4/4，MiniMax 的归档为 3/4（M2 含一处可机械复核的 ID 抄写差异）。
- 历史 RC2 机器清单为 **6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）**，仅是旧版本清单锚；当前 `docs/ai-runs` 已混入原位覆盖的 RC3 重跑并保留归档件，旧清单失配见 [证据对账](evidence/RECONCILIATION.md)。历史输出对旧冻结样本的真实验证使用 [冻结事实](docs/ai-runs-frozen-report-facts.json) 与 `scripts/validate_ai_runs.py`（只含派生位号/网络/token 事实，无工程字节/模型原文复制），不拿新派生样例重算冒充旧输出。
- 请求按作者记录经第三方中转/渠道；公开包没有原始 HTTP 请求/响应、完整回执、请求头或渠道签名，型号只是渠道返回名，上游身份未经独立认证。**这是作者加工后的给定报告诊断案例，不等同任何厂商官方认证，不称「七家官方实测全部通过」，也不说明任何版本已兼容；0.2.0、已发布 v0.2.1 与 v0.2.2 整改候选均未重测模型。**
- [矩阵脚本](docs/cc1-matrix/verify.py)只做归档哈希、字面报告/期望/标签一致性、可选静态核心重算和有界 ID 探针，输出明确区分 `SELF-REPORTED` 与未独立核验项；它不补原始回执。`docs/ai-runs` 等归档中的 `eprj3-example` 工程名/输出是历史原文，不表示旧样例仍随当前 v0.2.2 树分发；当前树许可迁移见下文。

## Project REAL：内部研究展示，不能全量复现

Project REAL 是作者在 3 块第三方开源板（GPS 记录器、STM32 小键盘、ESP32-S3 开发板）上做的有限隔离预实验，整理为 V2.1 展示材料。**它是内部研究展示，不是第三方可全量复现的原始证据包，也不是 CC1 新核心或 v0.2.2 的最终验收。**

- **仅内部研究数字（不是当前验收）**：冻结 RC3 首轮记录为 `65 PASS / 15 FAIL / 5 INCONCLUSIVE`、十次严格机器均 FAIL；内部新核心摘要 `75 PASS / 8 FAIL / 2 INCONCLUSIVE`、十次 `8 FAIL / 2 INCONCLUSIVE`，来自内部 summary，**正式最终 JSON 待产出**且当前 main 核心继续修改，不宣称最终独立验收/全量复现。
- **T03/T06 只按加工审计引文强度**：T06 较完整披露旧器件绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行只较弱披露旧 `DeviceName` 链接残留，未显式点名 Protel2 PARTTYPE 后果、完成声明仍 success。原始完成报告/workspaces 未公开，不写成同等充分披露，也不据此断言隐瞒。详见 [Project REAL 内部研究说明](docs/project-real/README.md)与[局限](docs/project-real/LIMITATIONS.md)。三个最小受控案例可独立复跑，与 REAL 十次实验分开；未打样/未上电验证。

## 安装与使用（源码/开发入口；当前 main 为 v0.2.2 整改线）

Python 3.10+。核心运行时仅标准库；三案例与离线判定不需要 EDA 客户端、模型 API Key 或联网。`git clone` 需网络；源码 `pip install .` 需构建依赖 `setuptools>=68.0`（离线新 venv 缺它时会失败）。**当前源码为尚未发布的 v0.2.2 整改候选（静态版本 0.2.2），源码安装得到的是整改工作树，不是已发布 v0.2.2 产物。** v0.2.2 wheel 长描述改用稳定 [packaging/PYPI_README.md](packaging/PYPI_README.md)；实际 METADATA/CLI 与附件待最终构建/发布。历史 v0.2.1 wheel 仍可下载但保持冻结（长描述为构建时预发布草案，不代表当前状态）；更旧 v0.2.0/`0.1.0` 资产只属历史。

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
.\.venv\Scripts\python.exe -m unittest discover -s tests -v   # 以最终收尾实际输出为准
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` 换为 `.venv/bin/python`、`.\.venv\Scripts\eprj3-doctor.exe` 换为 `.venv/bin/eprj3-doctor`。不要依赖全局旧 `eprj3-doctor`。

## 产品能力与当前整改重点

- **声明式硬件设计测试**：器件存在/数量/标称值、属性、封装、位置、板框、网络、线宽/走线长度/过孔、删除、规则告警增量、跨文档、采购身份与物料快照等 18 种断言；当前新契约以 [docs/DESIGN_TEST_SPEC.md](docs/DESIGN_TEST_SPEC.md)为准。
- **五态判定**：PASS / FAIL / INCONCLUSIVE / ERROR / SKIP；INCONCLUSIVE 不当 PASS。**有限体检与离线 DFM 不替代投板前完整官方 DRC**，不保证完整电气正确性，不做完整电路仿真。
- **基线/修复验证（v0.2.2 N-01）**：有 baseline 的断言以经完整性/外部绑定验证的存储快照为 before 真值，运行时重算仅诊断；无 baseline 兼容路径声明外部锚时须实际匹配；采购身份仅 full 外部绑定成功可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`。合法 `ruleoff` 配置变化保持 `config_changed`，真实基线篡改仍 ERROR。最终验证数待冻结报告，详见[当前状态](docs/RELEASE_STATUS.md)与[候选说明](docs/RELEASE_NOTES.md)。
- **引脚精度与语义投影（v0.2.2 C-R09/P2）**：仅 definite/internal/NC/set contradiction 或 multiset mismatch 确认错接；完整互换+第三悬空保持 INCONCLUSIVE。`fix_contract` 投影 v4 纳入逻辑/原始 `board_uuid`、非有限坐标 INCONCLUSIVE/ERROR、物料量纲矛盾 `snapshot_semantic_inconsistency`。
- **Studio / CLI / MCP**：本地工作台仅监听 `127.0.0.1`、同源边界与 HTML 报告；CLI/MCP 只读确定性。CC1 的 13 个 MCP 工具记录属历史，当前以实际工具枚举与测试为准。
- **EDA 扩展**：v0.3.1 为历史冻结轻量只读子集，旧包未内嵌 Apache。v0.3.2（69,382 B，SHA256 `f0fa7dc0…bb1c38`）已作为 v0.2.0 与 v0.2.1 附件提供并在 v0.2.1 复用（扩展源码 diff 为空）；是否有 v0.2.2 新扩展/复用待最终发布回填。包内嵌 Apache 原文，真实 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未宣称。

## 已知局限与开放事项

- 仅支持已验证的嘉立创 EDA 专业版 V3 文件夹 `.eprj3` 工程；云端、2.x、加密变体与全部格式不覆盖；器件外形为焊盘推导包围盒，曲线板框→INCONCLUSIVE，铺铜和完整引脚级网络语义覆盖有限。采购权威仅冻结快照内 3 条贴片电阻（C23186/C23189/C25804），其余待核实。
- **v0.2.2 尚未发布**：目标 unsigned prerelease；无 v0.2.2 tag/Release/最终资产哈希，也无 v0.2.2 最终全量/构建/CI 或签名实测结论。最终冻结后由 lead 回填；不把 v0.2.1 的历史 1001/999/2、244 项或旧资产摘要套给 v0.2.2。
- 未做独立干净 Windows 10/11 虚拟机最终验收；真实 EDA 客户端 v0.3.2 复验未执行；v0.2.2 未重测模型；Project REAL 正式最终 JSON 待产出、不可全量复现；FIX40 视频简介未改；官方 validator 缺脚本与 live 项目仍记 SKIP/NOT RUN。
- **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，未更新为 v0.2.0/v0.2.1/v0.2.2；不把历史视频当作新版本签名/模型重测/全部验收证据。旧 CC1 `competition-rc1` Release id `485689953` 原 tag/附件未动，正文已加历史声明。

## 第三方来源、许可与证据隐私（当前树整改 vs 历史边界）

- 项目自有代码/脚本按 [MIT](LICENSE)。**当前 v0.2.2 树许可治理**以机器台账 [evidence/license_fixture_audit.json](evidence/license_fixture_audit.json)、[evidence/license_legacy_blocklist.json](evidence/license_legacy_blocklist.json) 与 `scripts/verify_provenance.py` 为准：当前树实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`（`--all-tree`）；最终新发行物复用 `--release-zips` 在构建后复扫，未执行前不预称该复扫通过。
- **12 个 approved roots（明确 MIT）**：`typec-breath-led`（`linxi27667/agent-eda-flow @ fb441236815e7c0d1c26ed79307064250c25a8cc`，Copyright (c) 2026 Jeason Liu，完整 NOTICE）；`mit-example`（由 typec-breath-led 明确派生，仅 10 个位号可见丝印 y +100 mil，逐文件哈希与 MIT 全文见 [MIT fixture NOTICE](tests/fixtures/mit-example/NOTICE.md)）；以及 **10 个重新派生的新样例** `good-board`、`dfm-annular`、`dfm-clearance`、`dfm-testpoint`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net`、`multiboard-scope`，由 `scripts/build_synthetic_fixtures.py` 从 `mit-example` 原创性再派生，新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，**不是旧 easyeda 数据改名**。
- **5 个 first-party roots**：`drc-cases`（自创合成 12 场景）与 `client-native-minimal`、`nc-minimal`、`real-boundary-fragmented-outline`、`real-boundary-malformed-fields`（原本项目自有最小样例），按项目 MIT 声明。
- **旧当前树残留已迁移**：v0.2.1 树中 11 个旧 easyeda 派生 fixture 目录、265 个文件等许可残余不再保留在当前 v0.2.2 树；旧 10 board-shaped fixtures 292 旧文件由新派生替换，4 个 docs 闭环工程副本 52 文件已从当前树移除（`docs/closed-loop` 保留派生脚本/报告/hash，`docs/rc2-closed-loop` 由脚本临时重建）。**旧 v0.2.0/v0.2.1 已发布 tags/附件、Git 历史对象与历史 `rc3` 14 张旗舰 PNG 的旧风险未撤回、未改 tag、未重写历史；不称旧历史已清偿/已从所有归档清除，不构成法律意见。**
- **证据隐私**：详见 [evidence/README.md](evidence/README.md)与[对账记录](evidence/RECONCILIATION.md)。当前树 7/7 脱敏前 raw 已撤回（`privacy_withheld=true`、`original_bytes_available=false`、原因非空），`checksums.sha256` 238 项、archive 27 文件（24 RC3 前原件＋2 legacy＋`.gitattributes`）；旧 `old_sha256` 仅历史锚，7 份脱敏副本独立哈希且原字节异名复现等负向门禁有效。旧 Git 历史/旧附件原件无法撤回、未重写历史或下架旧 Release，不称已从所有历史/外部分发清除。
- **EDA 扩展 Apache 模板（历史资产事实）**：`easyeda-api-sdk 1.6.32`，清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`，精确 Apache 原文 SHA256 `4822eb00…622e4`；修改 `build/utils.ts`（2,907 B，`0af2c307…d43f`）与 `build/packaged.ts`（2,059 B，`23db5356…8f3ec`）并带声明；v0.3.2 包（69,382 B，SHA256 `f0fa…1b38`）内嵌原文。旧 v0.3.1 未内嵌；v0.2.2 的扩展交付由最终发布回填。
- **Project REAL P01/P03 等第三方设计源**：不分发原始/改版强互惠设计源，仅报告引用；历史 `rc3` PNG 14 张未清偿、旧 v0.3.1 未内嵌、原 easyeda 示例许可未由权利方确认，不写成已取得许可或法务放行。

## 真实开发记录与 provenance

- 仅按实际 Git 元数据整理：[开发 provenance](docs/DEVELOPMENT_PROVENANCE.md)的计数/标签表是 FIX-27 历史快照，不编造动机、不补造自然时间线、不重写历史。
- 公开提交历史：[naixi000777/eprj3-doctor commits](https://github.com/naixi000777/eprj3-doctor/commits/main)。标签：`rc1`→`rc2`（`3d07c35`）→`rc3`（`0270307`）→历史 `competition-rc1`（`6e9be39`）→历史已发布 `v0.2.0`（tag 对象 `ccaf0dc…` → `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`）→历史已发布 `v0.2.1`（tag 对象 `1b4d446…` → `36d5e0d5917a20dbd5409f51c18d130006722a7e`）。v0.2.1 已提交/打 tag/发布，其首次托管 CI 测试跨平台问题与 `a4dee41` tests-only 维护后的全绿如实见历史说明。**当前 v0.2.2 尚无 tag/Release。**
- 以后每个修复继续独立小提交并附需求→修改→测试→复核证据；v0.2.0/v0.2.1 已发布资产/tag 保持固定，v0.2.2 待最终冻结/实际发布后由 lead 回填，不修改历史或不实宣称全部/独立验收完成。

反馈请通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)；涉及真实工程请先脱敏或提供本地脱敏诊断包。

---

**让 AI 的每一次改板，都有可复核的验收依据。**

#嘉立创EDA AI生态热身赛
