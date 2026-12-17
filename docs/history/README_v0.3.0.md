> **历史快照（v0.3.0 发布回填时点）：** 以下保留当时的主 README 原文与旧版本发布记录、哈希、provenance/隐私说明，仅作历史追溯；现行产品说明与验收入口见仓库根目录。仅调整了相对链接前缀以保持可访问。

# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试。EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供确定性硬件工程验收、设计约束回归和只读体检：把设计要求写成声明式测试，对 `.eprj3` 工程独立计算 PASS / FAIL / INCONCLUSIVE，不靠模型自述。

> 参赛赛事：嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道（[赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)）。
> 自有代码许可证：[MIT](../../LICENSE)。环境：Python 3.10+（核心运行时零第三方依赖）。上游仓库：[naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor)。
> **现行发布：v0.3.0 原生兼容修复已作为 unsigned prerelease 公开发行**（源码 `30d324e84332a707f0ce662615e3dc736aaf3d36`、tag `v0.3.0`、Release `486827534`）：真实板原生 POLYGON 焊盘与有限小数 zIndex 兼容，11 个 pinned 真实工程全 FULL/PARSE=0；详见 [v0.3.0 兼容修复发行说明](../release/V0.3.0_RELEASE_NOTES.md) 与 [发布与证据状态](../RELEASE_STATUS.md)。两 EXE 仍为 `NotSigned`、无受信时间戳，不称正式稳定版或独立验收完成。
>
> **以下为冻结的历史 v0.2.2 发布记录（已由 v0.3.0 替代）：** **v0.2.2 已作为 unsigned prerelease（未签名 GitHub Pre-release）公开发行**：最终发布源码提交 **`c27e1f0cbb15877b12d82a85b1dda69f6331e876`**，annotated tag `v0.2.2` 对象 **`ed3dfad021dda8a7a6e8f45088023c6ac42dde28`** 解引用该提交，[Release id 486751144](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2)（`prerelease=true`、`draft=false`）；正式说明见 [v0.2.2 公开发行说明](../RELEASE_NOTES.md)。**历史 v0.2.1 已发布**（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`），见 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)；历史 v0.2.0 见 [v0.2.0 历史发行说明](../release/V0.2.0_RELEASE_NOTES.md)。v0.2.2 两 EXE 实测 `NotSigned`/`timestamped=false`；签名不作为本轮目标/成果，不称已签名、正式稳定版或全部/独立验收完成。本页标「历史」的数字只适用于对应旧版本，不能与 v0.3.0 或 v0.2.2 混算。

## 当前版本状态

| 对象 | v0.2.2 历史发布事实（现行 v0.3.0 见上方发行说明） |
|---|---|
| 已发布 v0.2.2（unsigned prerelease） | 最终发布源码提交 **`c27e1f0cbb15877b12d82a85b1dda69f6331e876`** 已推送；annotated tag **`v0.2.2`** 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28` 解引用该提交并已推送；GitHub Release **id 486751144**，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>，标题 `EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)`，`prerelease=true`、`draft=false`，5 个实际资产。两 EXE 实测 `NotSigned`/`timestamped=false`。 |
| 产品版本、wheel 与长描述 | 静态版本 **0.2.2**；`pyproject.toml` `readme = "packaging/PYPI_README.md"` 稳定包装说明已根治新 wheel 内嵌发布状态。从 tag 洁净克隆 `python -m build` 实构，`verify_pypi_metadata.py` PASS（Name eprj3-doctor、Version 0.2.2、Requires-Python>=3.10、License MIT、text/markdown）；安装后 METADATA Description 稳定 **4768 chars**、无禁词。隔离 venv `--no-index --no-deps` 安装后导入 site-packages、`__version__`/METADATA/CLI 均 **0.2.2**；隔离安装上 N-01/pin/lowrisk **37 tests OK**。内部 sdist 未发布，provenance 扫 115 文件 PASS。旧 v0.2.1 wheel 不改，其内嵌长描述为构建时冻结预发布草案、版本字段 0.2.1 正确，属历史附件。 |
| 全量验证（发布源干净树） | 最终提交 `c27e1f0…` 干净树 `python -X utf8 scripts/verify.py --all` **exit 0**：离线 discovered **1093** / passed **1088** / failed **0** / errors **0** / inconclusive **0** / skipped **5**（无 EDA、两扩展本机产物需先构建、两符号链接环境）；**official-validator 3/3 passed**；合计 discovered **1096** / passed **1091** / failed/errors 0 / skipped **5**；**12 fixtures 全 PASS**；证据段 ARCHIVED PASS（清单 **238 项**）；provenance PASS（`files_scanned=1116`、unresolved=0）。live EDA/付费模型未跑。 |
| 独立干净克隆复验 | 同提交 `c27e1f0…` 独立本地新克隆 full exit0：离线 discovered 1093 / passed 1086 / failed 0 / errors 0 / skipped 7（另两扩展集成因无 `node_modules`/构建产物跳过），official-validator 3/3、证据/provenance PASS；与本地有预处理环境的 skipped 5 差异如实保留。 |
| 新增专项与前端/扩展回归 | v0.2.2 新增专项共 **92**：N-01 14、pin 9、lowrisk 14、privacy 17、provenance 27、packaging 11；离线总数比 v0.2.1 **+92**。真实 Chrome 原套件 13/13、v0.2.1 diff 8/8 通过；扩展源码未改，本地 `npm run verify` 通过：legacy 22/22、menu 26/26、Chrome 18/18、mutation 4/4、key lint 通过。 |
| Windows 已发布 ZIP（v0.2.2） | `EPRJ3-Doctor-Studio-Windows-x64.zip`，**20,293,044 B**，SHA256 `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f`。从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` core 0.2.2、build_tag `release-0.2.2`、head_commit `c27e1f0…`、working_tree_dirty=false、dirty_files=[]、inputs 59、input_fingerprint `da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**NotSigned/timestamped=false**；构建生成 1222 文件 SHA256，独立 `verify_build.py` 验证输入/manifest/package SHA/ZIP 一致；含 SHA 扫描 1223 文件 provenance PASS。实际启动发布 EXE `--no-window` API，health version `0.2.2 · release-0.2.2`、headless build head `c27e1f0…`，**8/8 声明视图符合预期**（详见发行说明）。 |
| 托管 GitHub Actions（发布源） | 对发布源提交 `c27e1f0…` 的实际 run **`50111087730` = completed/success**，全部 **8 个 jobs** 成功：extension-verification、provenance-release-verification、pypi-metadata-verification、release-verification（ubuntu 3.10/3.11/3.12、windows3.11 共4）、upstream-compatibility。本文档回填提交推送后会另起 CI，由 lead 最终核验；不预称回填提交已通过。 |
| 当前树许可 provenance | 台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁入 `verify.py --all`/CI，支持 `--all-tree --release-zips`。当前树实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`。12 个明确 MIT approved roots＝原 typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例（新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，非旧 easyeda 数据改名）；5 个 first-party roots＝drc-cases 自创合成＋4 个原本自有最小样例。旧 10 board-shaped fixtures 292 旧文件、4 docs 闭环副本 52 文件不再保留当前树。最终发行物扫描：wheel37、sdist115、source ZIP1116、eext16、Win ZIP1223、解包目录1223 全部 PASS violations0（含脚本修复真实 sdist 目录成员误报，仍拒绝 link/special；回归在最终 tag）。**旧 tags/附件/Git 历史/rc3 PNG 旧风险未撤回、不称旧历史清偿。** |
| 当前树证据隐私 | 7/7 脱敏前 raw 均 `privacy_withheld: true`、`original_bytes_available: false`、非空原因；当前 `evidence/checksums.sha256` **238 项**、`archive/**` **27 文件**（24 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication` 无 raw；7 份脱敏副本独立绑定原 `new_sha256`，原字节异名复现等负向门禁有效。旧 Git 历史/旧附件原件无法撤回，不称历史清除。 |
| 历史已发布 v0.2.1（unsigned prerelease） | 提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag `v0.2.1` 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>（`prerelease=true`、`draft=false`）。历史离线 1001/999/2 skip、12 fixtures PASS、证据 ARCHIVED PASS（当时 244 项）；wheel/Windows/EXE 8/8 通过，两 EXE 实测 NotSigned；更详细历史、tag 首跑测试跨平台问题与 `a4dee41` tests-only 后 run `50098405085` 成功见 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)。v0.2.1 旧树当时旧派生 11 目录/265 文件等风险未追改。 |
| 历史已发布 v0.2.0 / CC1 | v0.2.0：提交 `caa6932…`、tag 对象 `ccaf0dc…`、Release id `486568183`；历史离线 867/865/2 skip；见 [v0.2.0 历史发行说明](../release/V0.2.0_RELEASE_NOTES.md)。CC1：`competition-rc1` 解引用 `6e9be39…`，旧 Release id `485689953`/tag/附件未撤，仅回溯。 |

### 已发布 v0.2.2 资产（GitHub Release 实际身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| [eprj3_doctor-0.2.2-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.2/eprj3_doctor-0.2.2-py3-none-any.whl) | 293,145 | `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.2/EPRJ3-Doctor-Studio-Windows-x64.zip) | 20,293,044 | `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.2/eprj3-doctor_v0.3.2.eext) | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [eprj3-doctor-0.2.2-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.2/eprj3-doctor-0.2.2-source.zip) | 16,746,939 | `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.2/SHA256SUMS.txt) | 391 | `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f` |

- 扩展 `.eext` 复用 v0.2.0/v0.2.1 的同一已发布资产（extensions 源码 diff v0.2.0..v0.2.2 为空，不是新构建字节），真实 EDA 客户端 v0.3.2 复验未执行；source ZIP 为最终 tag 的 `git archive`。
- 历史 v0.2.1 资产（wheel 296,378 B `f9d02857…584c5`；Windows 20,326,801 B `815b4ba9…f5d4f`；扩展同 f0fa…；source 18,555,885 B `717fdb04…cf08c`；SHA256SUMS 395 B `31d22321…c46b`）与 v0.2.1 旧 wheel 内嵌草案长描述、当轮许可残余/隐私范围、旧 tags/附件/Git 历史等见 [v0.2.1 历史公开发行说明](../release/V0.2.1_RELEASE_NOTES.md)。历史 v0.2.0 资产仅追溯，不用于 v0.2.2。

### CC1 历史记录（不是当前验收）

- **历史验收表记录**：冻结 CC1 在 2026-12-17 的 Windows / Python 3.11.9 环境记录为 686 项（683 离线 + 3 官方格式集成）中 **685 通过、1 平台跳过、0 失败、0 错误**；643 项核心测试记录 642 通过、1 跳过。仅属历史快照的项目方记录，不与 v0.2.2 的 1096/1091/5 或 v0.2.1/v0.2.0 的实测混算。
- **历史发行身份与边界**：CC1 旧 Windows 包由历史 RC3 `0270307…` 的脏工作树构建、包内 `CANDIDATE.txt` 为旧字样、二进制未签名；旧包 SHA256 只证明冻结附件完整性，不证明由 `competition-rc1` 洁净重建或含后续修复。详见 [CC1 发行记录](../final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](../final/product/ACCEPTANCE_TABLE.md)与[版本关系](../final/product/VERSION_RELATIONS.md)。
- **旧附件保留（仅历史追溯）**：旧 v0.2.0/v0.2.1、CC1 Windows 包、旧 `0.1.0` wheel、v0.3.1 扩展、Project REAL V2.1 包等历史 tag/附件保留未撤；旧 v0.3.1 扩展未内嵌 Apache 全文；旧 easyeda 样例、旧派生、旧 raw 与历史 rc3 14 张 PNG 等旧风险未撤回，不称已清偿或从所有历史清除。

## 模型兼容性：加工后的诊断案例（未认证、v0.2.2 未重测）

- [CC1 诊断案例归档](../cc1-matrix/README.md)是作者在 CC1 发行**之后**补充的加工记录：4 份固定输入、渠道返回的七个模型 ID、28 份加工后的回答文本/标签。作者记录其中 27 份符合其事实判据、六个模型 ID 的归档判定为 4/4，MiniMax 的归档为 3/4（M2 含一处可机械复核的 ID 抄写差异）。
- 历史 RC2 机器清单为 **6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）**，仅旧版本清单锚；当前 `docs/ai-runs` 混入原位覆盖的 RC3 重跑并保留归档件，旧清单失配见 [证据对账](../../evidence/RECONCILIATION.md)。历史输出对旧冻结样本的真实验证使用 [冻结事实](../ai-runs-frozen-report-facts.json) 与 `scripts/validate_ai_runs.py`（只含派生位号/网络/token 事实，无工程字节/模型原文复制），不拿新派生样例重算冒充旧输出。
- 请求按作者记录经第三方中转/渠道；公开包没有原始 HTTP 请求/响应、完整回执、请求头或渠道签名，型号只是渠道返回名，上游身份未经独立认证。**这是作者加工后的给定报告诊断案例，不等同任何厂商官方认证，不称「七家官方实测全部通过」，也不说明任何版本已兼容；0.2.0、已发布 v0.2.1 与 v0.2.2 均未重测模型。**
- [矩阵脚本](../cc1-matrix/verify.py)只做归档哈希、字面报告/期望/标签一致性、可选静态核心重算和有界 ID 探针，输出明确区分 `SELF-REPORTED` 与未独立核验项；它不补原始回执。`docs/ai-runs` 等归档中的 `eprj3-example` 工程名/输出是历史原文，不表示旧样例仍随当前 v0.2.2 树分发。

## Project REAL：内部研究展示，不能全量复现

Project REAL 是作者在 3 块第三方开源板（GPS 记录器、STM32 小键盘、ESP32-S3 开发板）上做的有限隔离预实验，整理为 V2.1 展示材料。**它是内部研究展示，不是第三方可全量复现的原始证据包，也不是 CC1 新核心或 v0.2.2 的最终验收。**

- **仅内部研究数字（不是当前验收）**：冻结 RC3 首轮记录为 `65 PASS / 15 FAIL / 5 INCONCLUSIVE`、十次严格机器均 FAIL；内部新核心摘要 `75 PASS / 8 FAIL / 2 INCONCLUSIVE`、十次 `8 FAIL / 2 INCONCLUSIVE`，来自内部 summary，**正式最终 JSON 待产出**且当前 main 核心继续修改，不宣称最终独立验收/全量复现。
- **T03/T06 只按加工审计引文强度**：T06 较完整披露旧器件绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行只较弱披露旧 `DeviceName` 链接残留，未显式点名 Protel2 PARTTYPE 后果、完成声明仍 success。原始完成报告/workspaces 未公开，不写成同等充分披露，也不据此断言隐瞒。详见 [Project REAL 内部研究说明](../project-real/README.md)与[局限](../project-real/LIMITATIONS.md)。三个最小受控案例可独立复跑，与 REAL 十次实验分开；未打样/未上电验证。

## 安装与使用（v0.2.2 已发布）

Python 3.10+。核心运行时仅标准库；三案例与离线判定不需要 EDA 客户端、模型 API Key 或联网。`git clone` 需网络；源码 `pip install .` 需构建依赖 `setuptools>=68.0`（离线新 venv 缺它时会失败）。v0.2.2 已作为 unsigned prerelease 发布，主分支发布源为 `c27e1f0…`；源码安装得到当前开发树，已发布成品以下载 Release 资产为准。wheel 在隔离 venv 实测 `__version__`/METADATA/CLI 均 0.2.2；可下载本节上方实际资产并用 `pip install --no-index --no-deps .\eprj3_doctor-0.2.2-py3-none-any.whl`（先取得文件并核对 SHA256）。旧 v0.2.1/wheel 等属历史冻结附件，旧 v0.2.1 wheel 内嵌预发布草案长文本不改。

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
.\.venv\Scripts\python.exe -m unittest discover -s tests -v   # 以实际运行输出为准
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` 换为 `.venv/bin/python`、`.\.venv\Scripts\eprj3-doctor.exe` 换为 `.venv/bin/eprj3-doctor`。

## 产品能力与 v0.2.2 整改事实

- **声明式硬件设计测试**：器件存在/数量/标称值、属性、封装、位置、板框、网络、线宽/走线长度/过孔、删除、规则告警增量、跨文档、采购身份与物料快照等 18 种断言；当前新契约以 [docs/DESIGN_TEST_SPEC.md](../DESIGN_TEST_SPEC.md)为准。
- **五态判定**：PASS / FAIL / INCONCLUSIVE / ERROR / SKIP；INCONCLUSIVE 不当 PASS。**有限体检与离线 DFM 不替代投板前完整官方 DRC**，不保证完整电气正确性，不做完整电路仿真。
- **基线/修复验证（N-01，v0.2.2 已发布）**：有 baseline 的断言只以经完整性/外部绑定验证的存储 snapshot 为 before 真值，runtime `before_ir` 仅诊断；无 baseline 兼容路径声明外部锚时 runtime before 须匹配；采购身份仅 full 外部绑定成功可信，否则 INCONCLUSIVE/`baseline_full_anchor_required`。合法 ruleoff 保持 `config_changed`，真实基线篡改仍 ERROR。
- **引脚精度与语义投影（C-R09/P2）**：仅 definite/internal/NC/set contradiction 或 multiset mismatch 确认错接；完整互换+第三悬空等保持 INCONCLUSIVE。`fix_contract` 投影 v4 纳入逻辑 `board_uuid`/`raw_board_uuid`、非有限坐标 INCONCLUSIVE/ERROR、物料量纲矛盾 `snapshot_semantic_inconsistency`。**可选 BOM 归一未实施，继续保守拆行**，不宣称所有可选增强均已交付。
- **Studio / CLI / MCP**：本地工作台仅监听 `127.0.0.1`、同源边界与 HTML 报告；CLI/MCP 只读确定性。CC1 的 13 个 MCP 工具记录属历史，当前以实际工具枚举与测试为准。
- **EDA 扩展**：v0.3.1 为历史冻结轻量只读子集，旧包未内嵌 Apache。v0.3.2（69,382 B，SHA256 `f0fa7dc0…bb1c38`）已作为 v0.2.0/v0.2.1 附件提供，并在 v0.2.2 Release 复用同一 `.eext`（extensions 源码 diff v0.2.0..v0.2.2 为空，不是新构建字节）；包内嵌 Apache 原文，真实 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未宣称。

## 已知局限与开放事项

- 仅支持已验证的嘉立创 EDA 专业版 V3 文件夹 `.eprj3` 工程；云端、2.x、加密变体与全部格式不覆盖；器件外形为焊盘推导包围盒，曲线板框→INCONCLUSIVE，铺铜和完整引脚级网络语义覆盖有限。采购权威仅冻结快照内 3 条贴片电阻（C23186/C23189/C25804），其余待核实。
- **v0.2.2 unsigned prerelease 已发布但不称全部/独立验收完成**：两 EXE 实测 `NotSigned`/`timestamped=false`，不称已签名或正式稳定版。实际本地全量验证/隔离干净克隆/Windows 重建与 EXE API 8/8/wheel 隔离安装等见上；独立干净 Windows 10/11 虚拟机最终验收未做，真实 EDA 客户端 v0.3.2 未复验，模型全版本未重测，Project REAL 正式最终 JSON 待产出、不可全量复现；FIX40 视频简介未改；live EDA/付费模型调用未跑，有限 DFM 不替代完整官方 DRC/实物验证。
- **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，未更新为 v0.2.0/v0.2.1/v0.2.2；不把历史视频当作新版本签名/模型重测/全部验收证据。旧 CC1 `competition-rc1` Release id `485689953` 原 tag/附件未动，正文已加历史声明。

## 第三方来源、许可与证据隐私（当前树整改 vs 历史边界）

- 项目自有代码/脚本按 [MIT](../../LICENSE)。**当前 v0.2.2 发布树许可治理**以机器台账 [evidence/license_fixture_audit.json](../../evidence/license_fixture_audit.json)、[evidence/license_legacy_blocklist.json](../../evidence/license_legacy_blocklist.json) 与 `scripts/verify_provenance.py` 为准：当前树实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`；最终发行物 wheel37/sdist115/source ZIP1116/eext16/Win ZIP1223/解包目录1223 全部 PASS violations0。脚本修复真实 setuptools sdist 目录成员误报，接受安全目录成员、仍拒绝 link/special（回归在最终 tag）。
- **12 个 approved roots（明确 MIT）**：`typec-breath-led`（`linxi27667/agent-eda-flow @ fb441236815e7c0d1c26ed79307064250c25a8cc`，Copyright (c) 2026 Jeason Liu，完整 NOTICE）；`mit-example`（由 typec-breath-led 明确派生，仅 10 个位号可见丝印 y +100 mil，逐文件哈希与 MIT 全文见 [MIT fixture NOTICE](../../tests/fixtures/mit-example/NOTICE.md)）；以及 **10 个重新派生的新样例** `good-board`、`dfm-annular`、`dfm-clearance`、`dfm-testpoint`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net`、`multiboard-scope`，由 `scripts/build_synthetic_fixtures.py` 从 `mit-example` 原创性再派生，新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，**不是旧 easyeda 数据改名**。
- **5 个 first-party roots**：`drc-cases`（自创合成 12 场景）与 `client-native-minimal`、`nc-minimal`、`real-boundary-fragmented-outline`、`real-boundary-malformed-fields`（原本项目自有最小样例），按项目 MIT。
- **旧当前树残留已迁移**：v0.2.1 树中旧派生 11 目录/265 文件等许可残余不再保留在当前 v0.2.2 树；旧 10 board-shaped fixtures 292 旧文件由新派生替换，4 个 docs 闭环工程副本 52 文件已从当前树移除（`docs/closed-loop` 保留派生脚本/报告/hash，`docs/rc2-closed-loop` 由脚本临时重建）。**旧 v0.2.0/v0.2.1 已发布 tags/附件、Git 历史对象与历史 `rc3` 14 张旗舰 PNG 的旧风险未撤回、未改 tag、未重写历史；不称旧历史已清偿/已从所有归档清除，不构成法律意见。** 旧 v0.2.1 wheel 内嵌预发布草案长描述亦不改。
- **证据隐私**：详见 [evidence/README.md](../../evidence/README.md)与[对账记录](../../evidence/RECONCILIATION.md)。当前树 7/7 脱敏前 raw 已撤回（`privacy_withheld=true`、`original_bytes_available=false`、原因非空），`checksums.sha256` 238 项、archive 27 文件（24 RC3 前原件＋2 legacy＋`.gitattributes`）；旧 `old_sha256` 仅历史锚，7 份脱敏副本独立哈希且原字节异名复现等负向门禁有效。旧 Git 历史/旧附件原件无法撤回、未重写历史或下架旧 Release，不称已从所有历史/外部分发清除。
- **EDA 扩展 Apache 模板（历史资产事实）**：`easyeda-api-sdk 1.6.32`，清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`，精确 Apache 原文 SHA256 `4822eb00…622e4`；修改 `build/utils.ts`（2,907 B，`0af2c307…d43f`）与 `build/packaged.ts`（2,059 B，`23db5356…8f3ec`）并带声明；v0.3.2 包（69,382 B，SHA256 `f0fa…bb1c38`）内嵌原文，v0.2.2 复用同包。旧 v0.3.1 未内嵌；真实 EDA 客户端 v0.3.2 未复验；模板许可内嵌不等于其他许可/法务全部确认。
- **Project REAL P01/P03 等第三方设计源**：不分发原始/改版强互惠设计源，仅报告引用；历史 `rc3` PNG 14 张未清偿、旧 v0.3.1 未内嵌、原 easyeda 示例许可未由权利方确认，不写成已取得许可或法务放行。

## 真实开发记录与 provenance

- 仅按实际 Git 元数据整理：[开发 provenance](../DEVELOPMENT_PROVENANCE.md)的计数/标签表是 FIX-27 历史快照，不编造动机、不补造自然时间线、不重写历史。
- 公开提交历史：[naixi000777/eprj3-doctor commits](https://github.com/naixi000777/eprj3-doctor/commits/main)。标签：`rc1`→`rc2`（`3d07c35`）→`rc3`（`0270307`）→历史 `competition-rc1`（`6e9be39`）→历史已发布 `v0.2.0`（tag 对象 `ccaf0dc…` → `caa6932…`）→历史已发布 `v0.2.1`（tag 对象 `1b4d446…` → `36d5e0d…`）→已发布 `v0.2.2`（tag 对象 `ed3dfad…` → `c27e1f0cbb15877b12d82a85b1dda69f6331e876`）。v0.2.2 含运行时/测试/打包/合规修复并已发布；发布源 run `50111087730` 8/8 成功，文档回填提交的 CI 由 lead 推送后核验。
- 以后每个修复继续独立小提交并附需求→修改→测试→复核证据；v0.2.0/v0.2.1/v0.2.2 已发布资产/tag 保持固定，后续缺陷修复另起新版本，不修改历史或不实宣称全部/独立验收完成。

反馈请通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)；涉及真实工程请先脱敏或提供本地脱敏诊断包。

---

**让 AI 的每一次改板，都有可复核的验收依据。**

#嘉立创EDA AI生态热身赛
