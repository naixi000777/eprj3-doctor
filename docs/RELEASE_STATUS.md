# 当前发布与证据状态（v0.4.2 已发布回填）

> **现行主产品：v0.4.2 unsigned prerelease（2026-12-19，Asia/Shanghai，已发布回填）。** 发布源 **`68bf78b03efa0c038abfa09317e288753e414e7b`**，annotated tag `v0.4.2` 对象 **`74dec5c59b7acfb8d6d3308552c07221fd3d4c78`**，[GitHub Release id **`489173026`**](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.4.2)，`prerelease=true`、`draft=false`。配套独立扩展 [`lceda-v0.3.5`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.5)（Release id **`489172991`**，tag 对象 **`331b42432fce3eaf1ba9ef7e2d036737bb099f38`**）。六附件 API digest 与本地一致：wheel **386,681 B / `2137dbe8…96dd`**、sdist **675,266 B / `38bfb407…3adf`**、Windows x64 ZIP **20,493,669 B / `4d88fc47…34c7`**、源码 ZIP **46,805,814 B / `8d3b0fd2…1024`**、`eprj3-doctor_v0.3.5.eext` **77,150 B / `81aefb97…3804`** 与 `SHA256SUMS.txt` 488 B。发布源 [CI run 50501023533](https://github.com/naixi000777/eprj3-doctor/actions/runs/50501023533) **completed/success 8/8**；本地离线 **1252 discovered / 1249 passed / 0 failed / 0 errors / 3 skipped，PASS**。详见 [v0.4.2 发行说明](release/V0.4.2_RELEASE_NOTES.md) 与 [扩展 v0.3.5 证据](../extensions/lceda/docs/evidence-v0.3.5/README.md)。

> **历史版本：v0.4.1 unsigned prerelease（2026-12-19，Asia/Shanghai，已发布回填）。** 发布源 **`195c3e71d78beb4da6fa97fec1ca13faeb3469a1`**，annotated tag `v0.4.1` 对象 **`76efe4e336bddc9730e24fae04ef35550a614cfd`**，[GitHub Release id **`488314676`**](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.4.1)，`prerelease=true`、`draft=false`。本版从含 E008 通孔/椭圆焊盘修补的源码重打：wheel **386,213 B / `1d7450fe50ec77550d5d13b1bc62ef39b4d340f0cc702d8f161c08879fb80917`**、sdist **677,947 B / `875e6974c08970d592a31dee012a36760639400d3e566c23e4c6af49289185c7`**、Windows x64 ZIP **20,492,558 B / `126f8c2d2f91ec99c1e9895b254e65b171898fa4a666b5c0e483eee390f2794d`**、源码 ZIP **45,644,513 B / `b68a27af67454d592d71c1ea20521f33d0891b2dd67a336b5508d7d19b97cd6f`**、复用扩展 `.eext` 72,325 B 与 `SHA256SUMS.txt` 483 B。发布源 [CI run 50361217101](https://github.com/naixi000777/eprj3-doctor/actions/runs/50361217101) **completed/success 8/8**；最终树离线 **1231 discovered / 1228 passed / 0 failed / 0 errors / 3 skipped，PASS**。新 venv 安装最终 wheel 实跑 0.4.1：`demo` internal exits 0/0/1/0/0；安装后的 CLI 对保存的 case3 30 工程只读回放每轮 E008 executed/20 完整建模/25 不可判定，报 **3 轮 9 断路并与 oracle 9/9**，守约 20 零新增。Windows 包洁净构建（62 输入，fingerprint `75aaff19…91fc`，两 EXE 0.4.1.0/0.4.1 NotSigned）并经 `verify_build.py --zip`，冻结 EXE 复测 GLM r04/r10 四网断开、Kimi r04 IO13 与守约样例零新增。完整资产表、wheel/EXE 实跑、许可与边界见 [v0.4.1 发行说明](release/V0.4.1_RELEASE_NOTES.md)；v0.4.0 及更早附件不改。

> **v0.4.0 发布后的主分支修补记录（该修补现已进入 v0.4.1 重打包）：** E008 已扩展到电镀圆形通孔与轴对齐 `ELLIPSE`/`OVAL` 焊盘，修补已公开的第二次落盘漏检。对保存的 case3 30 个交付只读回放，E008 由原批每轮 8 网/0 finding、44 个不可判定对象，变为每轮 20 网完整建模、25 个不可判定对象，独立报出 3 轮 9 条断路并与 oracle 9/9 吻合，20 个守约解零新增；原批 v0.4.0 回执与附件保持冻结；v0.4.1 的构建与发行回填见上。详见 [DFM_RULES.md](DFM_RULES.md) 与 [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)。

> **历史版本：v0.4.0 unsigned prerelease（2026-12-19，Asia/Shanghai，已发布回填）。** 发布源 **`6a7ed66c1b4e9942c1cacdbc57cf7ae04f9a7fd7`**，annotated tag `v0.4.0` 对象 **`2d46d7a53ddb5f00e7079966127d6fc7d6fe76f6`**，[GitHub Release id **`488214929`**](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.4.0)，`prerelease=true`、`draft=false`。本版将 E007 `net_connectivity` 与 E008 `physical_connectivity` 随 wheel（383,675 B，SHA-256 `2b7d94c0…5d9f0`）、sdist（671,578 B，`5e5c4bf0…6f20a`）、Windows x64 ZIP（20,483,613 B，`5fb92bf2…1fe0`）、源码 ZIP（45,613,539 B，`8900d875…45d79`）、重建扩展 `.eext`（72,325 B，`d64ce67c…f1886`）与 `SHA256SUMS.txt` 交付。发布源 [CI run 50344678556](https://github.com/naixi000777/eprj3-doctor/actions/runs/50344678556) **completed/success，8/8 jobs**；最终树本地离线 **1218 discovered / 1215 passed / 0 failed / 0 errors / 3 skipped，PASS**。最终 wheel 与 Windows 包均在隔离环境实跑 `0.4.0` 的 `demo` 与 E007/E008：好板 exit0/0 finding/FULL/E007 8/E008 6+2 POUR 不可判定；未布线 exit1/8 E007+9 W001。完整资产哈希、隔离安装、TS/Python 33/33、归档与签名状态见 [v0.4.0 发行说明](release/V0.4.0_RELEASE_NOTES.md)。E008 在第二批隐藏的两次 GLM 纯断路仍被放行，已公开边界。旧 v0.3.2 及更早附件不改。
>
> **扩展 v0.3.4 已单独发布（回填）：** [lceda-v0.3.4](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.4)，Release id **`488214951`**，annotated tag 对象 **`b1deb886c2a4001d772fcf0c21aaf3adefd15332`** → `6a7ed66…`。附件 `eprj3-doctor_v0.3.4.eext` **72,325 B，SHA-256 `d64ce67c33f044f480a6985153eda421dc5292d7bb31ef48eecf58a3108f1886`**，`SHA256SUMS.txt` 91 B；同一 eext 也随主 Release 发行。运行时保留 v0.3.3 的 M9/C10 修复，重打包后回归 **27/27**、TS/当前 Python 核心 **33/33**、真实 Chrome iframe **18/18**、变异 **4/4**、关键 lint exit0；菜单 **26/26** 在实际上传归档解包文件上复跑。真实 EDA V4.1.123 的限定客户端冒烟只对应 v0.3.3 原包，v0.3.4 未重新导入。完整证据见 [v0.3.4 重建证据](../extensions/lceda/docs/evidence-v0.3.4/README.md)。
>
> **以下为历史版本 v0.3.2 的已发布记录。** v0.3.2 unsigned prerelease 的发布源码为 **`0952fa1f71133428a9117dae6c088b9236b79d49`**，annotated tag `v0.3.2` 对象 **`9c3ce84512d279660afe434135fbc3a1fabb1559`**，GitHub Release id **`487905954`**：[`v0.3.2`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.2)。该版修复 E006 的 0.0005mm 半显示步长容差与短于 0.002mm 近零 LINE 未加载过滤；公开工程重跑 Doctor E006 候选由基线47降为0、官方正例0、参照误报率0/0 N/A、门禁一致率仍8/12=66.7%。wheel、sdist、Windows x64 ZIP 与源码 ZIP 的规格/哈希、复现与限制见 [v0.3.2 正式发行说明](release/V0.3.2_RELEASE_NOTES.md)。旧 tag、附件与历史数字不改。
>
> **以下为 v0.3.1 及更早版本的历史冻结记录，不再是当前版本口径。**

### 历史记录：v0.3.1 已发布回填


> **现行版本（2026-12-18，Asia/Shanghai）：v0.3.1 已作为 GitHub unsigned prerelease 发布。** 发布源码 **`054d81464463d61e34c6f6137f83ca15762787b5`** 已推送到 `main`；annotated tag **`v0.3.1`** 对象 **`c923aeae54c7f46369a682ec7fe10880239c2079`** 解引用到该提交。GitHub Release 数字 ID **`486897742`**：[`v0.3.1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1)（[API](https://api.github.com/repos/naixi000777/eprj3-doctor/releases/486897742)），标题 `EPRJ3 Doctor Studio 0.3.1 - Studio standalone pads and native POLYGON rendering (unsigned prerelease)`，**`prerelease=true`、`draft=false`、unsigned**，实际 5 个附件（4 个新构建/生成资产 + 1 个同字节复用的旧 `.eext`）。最终 wheel 隔离安装/真实 Chrome、Windows ZIP/两 EXE 版本与真实 Chrome、三路径 11/11 真实工程、`verify_build.py --zip`、provenance 与五个附件 API/重新下载对账全部通过；发布源 CI run **`50134801752`** 为 **completed/success，8/8 jobs 成功**。正式身份、精确字节数/SHA256、失败基线修复与完整限制见 [v0.3.1 正式发行说明](release/V0.3.1_RELEASE_NOTES.md)、[README](../README.md)、[ACCEPTANCE](../ACCEPTANCE.md)。两 EXE 实测 `NotSigned`/`timestamped=false`，不称正式稳定版、签名版或独立第三方认证；旧 v0.3.0 及更早 tag、附件与历史数字不改。

> **扩展补充（2026-12-18，版本化）：** **最新扩展 v0.3.3 已作为 GitHub unsigned Pre-release 发布**：[`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)，Release id `486935481`，annotated tag 对象 `8d21e9e92c7a4e312e843e0d675200fc43e1da83` → 发布源 `a3ae04943c97122b268563c25685d03ac39df86b`。实际附件`eprj3-doctor_v0.3.3.eext` **70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**；公开重新下载、预检归档、标签构建三者同哈希。发布源CI run `50141738398` **8/8 jobs success**；M9/C10修复后TS/当前Python **33/33**，回归27/27、公开下载物解包后菜单26/26、Chrome iframe18/18、变异4/4、关键lint exit0。**真实客户端限定复验**：本机嘉立创EDA专业版V4.1.123实际导入并显示V0.3.3/已启用，在已有原生工程`after-project`执行检查，面板显示12器件、0错误/0警告/12待核实、`INCONCLUSIVE`；点C1定位后选中数量1并回读位号一致。四张截图、原始回执、限制见[v0.3.3发布证据](../extensions/lceda/docs/evidence-v0.3.3/README.md)。该冒烟不等于全功能/多板/其他版本或独立第三方认证，也未用原生工程注入M9/C10边界输入；这两项由最终运行时自动对照与守卫验证。旧Release里的 **v0.3.2** `f0fa…bb1c38`保持冻结且仍31/33，v0.3.2自身未做真实客户端复验，[其历史证据](../extensions/lceda/docs/evidence-v0.3.2/README.md)不能用新版结果背书；未上传候选`e766…`已归为[发布前快照](../extensions/lceda/docs/evidence-v0.3.3-prepublication/README.md)。**扩展版本与主产品v0.3.1、历史v0.2.2不要混算，本次只发行编辑器扩展，不改主产品版本或旧附件；下文为既有主产品历史记录，旧扩展代理转述不再作为当前扩展结论。**
>
> **以下正文为原「v0.2.2 已发布回填」的历史冻结快照，不再是当前版本口径。** 它完整保留 v0.2.2（以及其内记录的 v0.2.1/v0.2.0/CC1）当时发布状态、资产与证据，不与 v0.3.1 混算；旧 tag、Release、附件与历史原文均不修改。v0.3.0 冻结说明见 [v0.3.0 兼容修复发行说明](release/V0.3.0_RELEASE_NOTES.md)。

> **当前状态：v0.2.2 修复候选已作为 unsigned prerelease（未签名 GitHub Pre-release）公开发行。** 最终发布源码提交 **`c27e1f0cbb15877b12d82a85b1dda69f6331e876`** 已推送到 `main`；annotated tag **`v0.2.2`** 对象 **`ed3dfad021dda8a7a6e8f45088023c6ac42dde28`** 解引用到该提交并已推送。GitHub Release **id `486751144`**：[`v0.2.2`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2)，标题 `EPRJ3 Doctor Studio 0.2.2 - baseline trust, pin precision and provenance cleanup (unsigned prerelease)`，`prerelease=true`、`draft=false`，实际 5 个资产。发布身份为 unsigned prerelease：Windows 两 EXE 实测 `NotSigned`、`timestamped=false`，不称已签名、正式稳定版或全部/独立验收完成。本文及发布后文档回填不改已发布源码、tag、附件或哈希。

## 1. 已发布身份与资产（v0.2.2 实际发布事实）

| 对象 | 发布身份 |
|---|---|
| 产品源码基线 / main 发布源 | `c27e1f0cbb15877b12d82a85b1dda69f6331e876`（已推送；含 N-01、C-R09、低风险语义/打包/许可/隐私整改与 sdist 目录成员 provenance 回归） |
| Tag `v0.2.2` | annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28` → 解引用 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`，已推送；旧 tag 不移动 |
| GitHub Release | [`v0.2.2`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2)，id `486751144`，`prerelease=true`、`draft=false`；实际发布标题见上 |
| 源码 / 包版本 | 静态 0.2.2（`pyproject.toml`、`src/eprj3_doctor/__init__.py`）；wheel 隔离 venv 安装后 `__version__`/METADATA/CLI 均 **0.2.2**；`pyproject.toml` `readme = "packaging/PYPI_README.md"` 稳定长描述根治已生效 |
| wheel 元数据实测 | 从 tag 洁净克隆 `python -m build` 实构；`verify_pypi_metadata.py` PASS（Name `eprj3-doctor`、Version `0.2.2`、Requires-Python `>=3.10`、License MIT、Description-Content-Type `text/markdown`）；安装后 METADATA Description 为稳定 **4768 chars**、无禁词；隔离 venv `--no-index --no-deps` 安装后导入 site-packages、`__version__`/METADATA/CLI 均 0.2.2；隔离安装上 N-01/pin/lowrisk **37 tests OK**。内部 sdist 未发布，provenance 扫 115 文件 PASS。 |
| Windows 包身份 | 从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` 记 core `0.2.2`、`build_tag=release-0.2.2`、`head_commit=c27e1f0…`、`working_tree_dirty=false`、`dirty_files=[]`、inputs 59、`input_fingerprint=da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**`NotSigned` / `timestamped=false`**；构建生成 1222 文件 SHA256，独立 `verify_build.py` 核验输入/manifest/package SHA/ZIP 一致；含 SHA 扫描 1223 文件 provenance PASS。包内 CANDIDATE 为 v0.2.2 unsigned prerelease 发布口径。 |
| 发布性质 | unsigned prerelease；签名不作为本轮目标/成果，两个主 EXE 无受信代码签名或可信时间戳，不称已签名或正式稳定版。旧 v0.2.1 wheel 不改，其版本字段 0.2.1 正确但内嵌长描述为构建时冻结的预发布草案，属历史附件。 |

| v0.2.2 Release 实际资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.2-py3-none-any.whl` | 293,145 | `00bc5d710da9f9ca094c60654274603d9bd4ed045d8da0892b4532f3cb3f0916` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,293,044 | `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.2-source.zip` | 16,746,939 | `9cc60e0837592250687aa1b95b3718ae5e06e634c26437c4013cc46380dd5e54` |
| `SHA256SUMS.txt` | 391 | `ec68b9f73586d181df4720d003fca91933b2b903b97fa2074c0807d8ca4b2a8f` |

- **扩展附件复用事实**：`eprj3-doctor_v0.3.2.eext` 复用 v0.2.0/v0.2.1 的同一已发布资产；扩展源码 `v0.2.0..v0.2.2` diff 为空，不是新构建字节，也不扩大为新的真实客户端验证。真实嘉立创 EDA 客户端 v0.3.2 复验仍未执行，扩展广场上架未由本仓库宣称。
- **源码 ZIP 来源**：`eprj3-doctor-0.2.2-source.zip` 为最终 tag 的 `git archive` 产物，不是旧候选快照。

## 2. v0.2.2 实际验证与门禁（发布源 `c27e1f0…`）

- **本地干净树全量**：在最终提交 `c27e1f0…` 干净工作树执行 `python -X utf8 scripts/verify.py --all`：**exit 0**；离线 discovered **1093** / passed **1088** / failed **0** / errors **0** / inconclusive **0** / skipped **5**（无 EDA、两个扩展本机产物需先构建、两符号链接环境）；official-validator **3/3 passed**；合计 discovered **1096** / passed **1091** / failed/errors **0** / skipped **5**；**12 个 fixtures 全 PASS**；证据段 `[ARCHIVED] Evidence integrity ... verified` PASS（当前清单 **238 项**）；provenance PASS（`files_scanned=1116`、unresolved=0）。官方 validator 集成在本次 3/3；live EDA/付费模型调用仍未运行。
- **独立干净克隆复验**：同提交 `c27e1f0…` 的独立本地新克隆全量 exit 0：离线 discovered 1093 / passed 1086 / failed 0 / errors 0 / skipped 7（另两扩展集成因干净克隆无 `node_modules`/构建产物跳过），official-validator 3/3、证据/provenance PASS。该结果与本地含预处理环境的 5 skipped 差异如实保留。
- **v0.2.2 新增专项共 92 项**：N-01 基线真值/外部锚 `test_v022_baseline_trust` **14**、C-R09 引脚精度 `test_v022_pin_classification` **9**、低风险 `test_v022_lowrisk` **14**、隐私 `test_v022_privacy` **17**、provenance `test_v022_provenance` **27**、打包元数据 `test_v022_packaging_metadata` **11**；v0.2.2 离线测试总数比 v0.2.1 **+92**。新专项最终以冻结提交实际运行全量/CI 为准，合计 92 已纳入发布验证。
- **前端与扩展回归**：真实 Chrome 原套件 **13/13**、v0.2.1 diff **8/8** 通过；扩展源码未改，本地 `npm run verify` 通过：legacy **22/22**、menu **26/26**、Chrome **18/18**、mutation **4/4**、key lint 通过。
- **v0.2.2 许可/provenance 最终扫描**：修复真实 setuptools sdist 目录成员误报后，脚本接受安全目录成员、仍拒绝 link/special（新增回归）；最终 tag `c27e1f0` 扫描结果：wheel **37**、sdist **115**、source ZIP **1116**、eext **16**、Win ZIP **1223**、解包目录 **1223** 全部 PASS、violations=0。当前树台账/门禁 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`；`verify_provenance.py --all-tree --release-zips` 已用于最终发行物复核并 PASS。
- **Windows 发布 EXE 实际启动 API 验证**：实际启动发布 EXE `--no-window` API，health 返回 version `0.2.2 · release-0.2.2`、headless build head `c27e1f0…`；**8/8 声明视图符合预期**：`material error` FAIL（7 项 pass6/fail1，exit1）、`material fixed` PASS（7/7，exit0）、`material compare` PASS（7/7，exit0）、`connector compare` FAIL（2 项 pass1/fail1，exit1）、`connector before` PASS（2/2，exit0）、`fakefix deleted` FAIL（3 项 pass2/fail1，exit1）、`ruleoff` INCONCLUSIVE（exit3：T001 PASS、T002 INCONCLUSIVE `config_changed`、T003 PASS）、`moved` FAIL（1 fail，exit1）；退出 API 进程 exit0。
- **托管 GitHub Actions（发布源实际成功）**：GitHub Actions run **`50111087730`** 对发布源提交 `c27e1f0…` 为 **completed/success**，全部 **8 个 jobs** 成功：`extension-verification`、`provenance-release-verification`、`pypi-metadata-verification`、`release-verification`（ubuntu 3.10/3.11/3.12、windows 3.11 共 4 个）、`upstream-compatibility`。**此次文档回填提交推送后会另起 CI，由 lead 最终核验；本文不预称回填提交的 CI 已绿**，只记录发布源 run `50111087730` 已 8/8 成功。
- **工程范围**：v0.2.2 修复 N-01 基线真值/外部锚（采购身份仅 full 外部绑定成功可信，否则 `INCONCLUSIVE`/`baseline_full_anchor_required`；合法 ruleoff 保持 `config_changed`）、C-R09 引脚确认精度、P2 投影 v4 纳入逻辑 `board_uuid`/`raw_board_uuid`、非有限坐标/`snapshot_semantic_inconsistency`，并完成许可 provenance、隐私 7/7 撤回、稳定 wheel 长描述；**可选 BOM 归一未实施，继续保持保守拆行**，不声称该低优先增强已实现。「低风险 14」专项含已实施的低风险语义/边界清理，不等于每个可选增强均已改动。

## 3. 当前树许可 provenance、历史 AI 输出与证据隐私

- **许可（当前 v0.2.2 发布树）**：机器台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py` 硬门禁接入 `verify.py --all` 与 CI，支持 `--all-tree --release-zips`。当前树实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`。12 个明确 MIT approved roots＝原 `typec-breath-led`、`mit-example`＋10 个由 `mit-example` 原创性再派生的新样例（good-board、dfm-annular、dfm-clearance、dfm-testpoint、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net、multiboard-scope；新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256，不是旧 easyeda 数据改名）；5 个 first-party roots＝`drc-cases` 自创合成 12 场景＋4 个原本项目自有最小样例（client-native-minimal、nc-minimal、real-boundary-fragmented-outline、real-boundary-malformed-fields）。旧 10 个 board-shaped fixtures 的 **292** 旧文件、4 个 docs 闭环工程副本 **52** 文件不再保留当前树；`docs/closed-loop` 保留派生脚本/报告/哈希，`docs/rc2-closed-loop` 由脚本临时重建。最终新发行物扫描见 §2 全 PASS。
- **历史 AI 归档**：`docs/ai-runs-frozen-report-facts.json` 仅保存派生位号/网络/token 事实（无工程字节/模型原文复制）；`scripts/validate_ai_runs.py` 对 4 个历史 fixture 用冻结事实，不拿新样例重算冒充旧输出；历史矩阵/案例非 v0.2.2 模型重测或官方认证。
- **证据隐私（当前树）**：v0.2.1 已撤回 google raw（当时 244 项）后，v0.2.2 再撤回另 6 份脱敏前 raw：**7/7** 脱敏条目全部 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`，旧摘要仅 legacy/账本历史锚。当前 `evidence/checksums.sha256` **238 项**，`evidence/archive/**` **27 文件**＝24 个 RC3 重跑前原件＋2 legacy＋`.gitattributes`，`archive/pre-publication/` 无 raw。7 份脱敏当前副本独立绑定原 `new_sha256`；`verify_evidence.py` 正负门禁含 raw 原路径/目录/symlink、改名复制/原字节异名复现失败、`--write` 门禁。细则见 [evidence/README.md](../evidence/README.md)与[对账记录](../evidence/RECONCILIATION.md)。
- **不许把当前树结果扩大为旧历史清偿**：v0.2.0/v0.2.1 已发布 tags、Release 附件、旧源码包/缓存与 Git 历史对象仍可能含旧 easyeda 样例/旧派生/旧 raw；历史 `rc3` 标签仍保有 14 张未明确许可的旗舰 PNG。未改旧 tag、未撤回旧 Release、未重写历史或平台下架，旧历史原件不能撤回/不清除，不称“旧历史已清偿/已从所有归档清除”；本页为工程事实披露，不是法律意见。v0.2.1 旧 wheel 内嵌预发布草案长描述不改，v0.2.1 发布树当时旧派生 11 目录/265 文件等风险亦保留于旧历史。

## 4. 保留的模型、Project REAL、签名与外部边界

- **模型兼容性**：公开 CC1 案例仍是作者经第三方渠道调用后整理的加工诊断记录（4 输入、渠道返回 7 个模型 ID、28 份回答；27 份符合作者判据、六模型 ID 4/4、MiniMax 3/4，M2 有机械可核 ID 抄写差异）；原始完整回执/签名未公开，型号为渠道返回名，**不等同任何厂商官方认证**。v0.2.0/v0.2.1 及 v0.2.2 均未重测模型；历史 RC2 机器清单旧冻结源码锚 `c287c768936e2ba87a3ec150c8842e5104a4fb48`，归档只作旧证据，详见 [CC1 案例归档](cc1-matrix/README.md)与[证据对账](../evidence/RECONCILIATION.md)。冻结事实文件仅用于旧归档事实校验，不是新模型实测。
- **Project REAL**：仍为内部研究展示，不可全量复现；冻结规格/基线、交付副本、原始 runs/workspaces、官方原始回执未公开，历史首轮 65/15/5、十次机器 FAIL 及作者内部新核心 75/8/2、十次 8 FAIL+2 INC 均非独立最终验收或 v0.2.2 发布验收；**正式最终 JSON 待产出**。T03/T06 只按加工审计引文强度（T06 较完整；T03 第 47 行仅较弱披露旧 DeviceName 残留、未点名 Protel2 PARTTYPE 后果、声明仍 success），不视为同等披露或据此断言隐瞒。
- **签名/外部验证**：v0.2.2 为 unsigned prerelease，两 EXE 实测 `NotSigned`/`timestamped=false`，不称已签名或正式稳定版。真实嘉立创 EDA 客户端 v0.3.2 复验未执行（扩展仅复用同包，不扩大为新验证）；独立干净 Windows 10/11 VM 最终端到端验收未做；扩展广场上架未由本仓库宣称；FIX40 视频简介未改。官方 validator 本次 3/3；live EDA/付费模型调用未执行，仍如实披露；有限 DFM 不替代官方完整 DRC/实物验证。

## 5. 历史已发布 v0.2.1（unsigned prerelease，仅历史；不用于 v0.2.2）

- **发布身份（已发生，不改）**：产品基线 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、GitHub Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>、`prerelease=true`、`draft=false`。两 EXE 当时实测 `NotSigned`。
- **v0.2.1 历史资产**：

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- **v0.2.1 历史验证**：冻结提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0，离线 discovered **1001** / passed **999** / skipped **2**，12 fixtures PASS、证据 ARCHIVED PASS（当时清单 244 项）；wheel/Windows 洁净重建（0.2.1.0/0.2.1/NotSigned）、内置 EXE 8/8、托管 CI 发布源首次问题及 `a4dee41` tests-only 后 run `50098405085` 全成功等细节见 [v0.2.1 历史公开发行说明](release/V0.2.1_RELEASE_NOTES.md)。**这些仅属 v0.2.1，不替代 v0.2.2 结果。**
- **v0.2.1 保留风险**：旧 wheel 冻结草案长描述不改；v0.2.1 旧树仍有当时旧派生 11 目录/265 文件等许可残余、仅撤回 google 1 份 raw（244 项）、旧 tags/附件/Git 历史/历史 rc3 PNG 未撤回、不称旧历史已清偿。

## 6. 历史已发布 v0.2.0/CC1（更早基线）

- **v0.2.0** 已作为 unsigned prerelease 发布：提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`、tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`、Release id `486568183`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>。历史资产 wheel 274,386 B `d9b77743…e3a5a6`、Windows ZIP 20,265,911 B `c6a18232…beef6`、扩展 69,382 B `f0fa7dc0…bb1c38`、source 18,495,900 B `c428b2c8…7420e`、SHA256SUMS 395 B `841a781d…3d3`；历史离线 867/865/2 skip，详情见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。v0.2.0 发布后先有 `a006af0` 文档回填，随后 CI/测试/打包维护**无运行时变化、含 CI/测试/打包维护**（不是仅 docs-only），再进入 v0.2.1；旧资产/tag 保持固定。
- **旧 `competition-rc1` Release `id=485689953`** 及旧 tag `competition-rc1`（解引用 `6e9be39155794273e3c28d58944543b904e54903`）保持历史原样（仅历史追溯），正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明。旧 `v0.3.1` 扩展未内嵌 Apache 全文；历史 `rc3` 旗舰 PNG 14 张未清偿。
- **核对入口**：`python scripts/verify_evidence.py` 当前 238 项、矩阵/reconciliation OK；`python scripts/verify_provenance.py --all-tree` 当前 `files_scanned=1116 unresolved=0 ... approved_roots=12 first_party_roots=5`、PASS；`python scripts/verify.py --all` 发布源 `c27e1f0…` 干净树实际 exit0（1096/1091/0 fail/0 error/5 skip，含 official 3/3）。文档回填提交的新 CI 由 lead 推送后核验，不在文档预称已绿。

#嘉立创EDA AI生态热身赛
