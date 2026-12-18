# EPRJ3 Doctor Studio v0.3.1 验收台账（unsigned prerelease 已发布）

> **当前结论（2026-12-18，Asia/Shanghai）：** v0.3.1 已作为 GitHub **unsigned prerelease** 发布：`prerelease=true`、`draft=false`，Release 数字 ID **`486897742`**，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1>；发布源码 **`054d81464463d61e34c6f6137f83ca15762787b5`**，annotated tag `v0.3.1` 对象 **`c923aeae54c7f46369a682ec7fe10880239c2079`**（类型 `tag`）→ 解引用上述源码提交。最终 wheel、Windows ZIP、源码 ZIP、复用 `.eext` 与 `SHA256SUMS.txt` 已上传，五个资产的本地字节数/SHA256、GitHub API 读回 digest/size 及重新下载字节全部一致。Studio 的 POLYGON / standalone 修复、最终安装包隔离实测、真实 Chrome、真实工程门禁与发布源 CI 均已核验；仍是未签名预发行，不是正式稳定版、签名版、独立第三方认证或全部验收完成。旧 v0.3.0（tag 对象 `aaef1cc02212af54f4bc0c891b501127c2f62a64`）及更早 tag/Release/附件保持不变；历史 v0.2.2 原文见 [历史快照](docs/history/ACCEPTANCE_v0.2.2.md)。

> **独立扩展发行补充：** 最新嘉立创EDA扩展 **v0.3.3** 已另发 [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（Release id `486935481`，附件 `f72d8b1b…cc3316`，70,781 B），修复M9/C10后TS/当前Python33/33、归档解包菜单26/26与Chrome18/18、回归27/27、变异4/4，并在本机真实EDA V4.1.123完成导入启用、已有原生工程单板检查、面板展示和一次C1定位回读的限定冒烟。该冒烟不外推全功能/多板/其他版本或独立第三方认证；旧v0.3.2附件未改且自身仍未实机复验。详见[v0.3.3发布证据](extensions/lceda/docs/evidence-v0.3.3/README.md)。本页A节其余内容是主产品/Studio v0.3.1的发布台账，不由此改写。

> **2026-12-18 晚增量（未另升版本，不修改已发布资产）：** A–C 节与 B 表继续记录 v0.3.1 冻结发行台账；新工作在其上追加证据与呈现。① 主打叙事改为**声明式设计测试 + 语义基线与改版回归**，规则是底层执行手段；[README](README.md) 与打包说明已重写，CLI/包元数据说明同步，但版本字符串仍 0.3.1，已发布 wheel/EXE 的字节和哈希不改，本轮实测均指明使用工作树源码。② [声明式样例](examples/declarative-acceptance/README.md) 随仓分发，`python scripts/demo_declarative.py` 真实重放初始 PASS 5/5→无关 R4 移动仍 PASS→破坏 1 PASS/4 FAIL→恢复 PASS，原始 stdout/stderr 与哈希在 `examples/declarative-acceptance/evidence/`；自动化测试逐字节复跑对账。③ **官方 CLI 真实闭环**取得回执：原始 EMC 公开 MIT 功能板 12×W001 / exit1→AI 经官方 API 清理后 0 finding/FULL/exit0→刻意回归 R1 丝印 1×W001/exit1→官方 API 修复后 0 finding/FULL/exit0→官方 getter 导出 Gerber ZIP/BOM XLSX/PnP XLSX 并校验内容。原始报告、invoke 回执、调用代码、归档文件在 [evidence/official-cli-loop](evidence/official-cli-loop/manifest.json)，方法在 [OFFICIAL_CLI_LOOP.md](docs/OFFICIAL_CLI_LOOP.md)。④ **公开工程官方 DRC 对照**：13 个独立公开仓库主样本中 12 个单 PCB、官方结果完整者进入指标；项目级门禁一致 8/12=66.7%（Wilson 95% CI 39.1–86.2）；对象级仅 E006 LINE↔LINE 与官方 Track↔Track 同口径，Doctor 47 个候选、官方 0 个正例，参照误报率 47/47=100%（CI 92.4–100），31 对在 ±0.001mm 边界带、16 对源于官方运行时不可见超短 LINE，未确认 Doctor 几何错报；召回分母 0 不可估计，不能称与官方高准确或等同。原始脱敏结果、人工裁决、限制、脚本与复算测试在 [benchmark](benchmarks/official-drc-vs-doctor/README.md) 与 [报告](docs/OFFICIAL_DRC_BENCHMARK.md)。⑤ README 当前主推为仓内**完整项目使用指南** `EPRJ3-Doctor-Usage-Guide.mp4`（271.728 秒 / 4 分 31.73 秒，1080p H.264/AAC，Fish Audio 普通话纯人声且无背景音乐，极简深蓝纯底、字幕无底框）；覆盖安装、工程体检、声明式随仓样例实跑、INCONCLUSIVE 处理、官方 CLI 受控回归与制造导出、Studio/EDA 入口，逐镜与证据来源见 [制作报告](docs/media/制作报告.md)。此前 B 站公开条目仍保留为历史发布记录；仓内新成片不写成已上传至 B 站。配音凭据只在合成进程运行时注入，仓内、成片与日志零持存。⑥ 社区文章与封面已入 [docs/community](docs/community/README.md)，外部发布/传播凭证以实际账号操作为准，下文 D 节同步更新。

> **本轮核验记录：** 集成树 `scripts/verify.py --offline` exit 0：discovered=1157 / passed=1150 / failed=0 / errors=0 / skipped=7；`verify_provenance.py --all-tree` 与 `verify_evidence.py`（239 个受管旧文件）通过。已发布提交 `f6c8074371eb9f8035163fbe1733851d1e387377` 的 GitHub Actions CI run `50285789273` 完成且 8/8 jobs success（含 Ubuntu 3.10/3.11/3.12、Windows 3.11、元数据、来源、扩展与上游兼容）；从公开仓库重新浅克隆后，新增声明式/官方CLI证据/DRC基准及文档测试 67 项通过、2 项环境跳过，使用指南 MP4 哈希与本地归档一致。CI 证明测试与发布门禁通过，不替代外部用户采用或人工审核。

## A. v0.3.1 最终验收台账

| 编号 | 项目 | 状态 | 实际证据 / 边界 |
|---|---|---|---|
| A1 | 产品版本、发布源与发布边界 | **PASS：0.3.1 已作为 unsigned prerelease 发布** | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 均为 **0.3.1**；wheel METADATA、隔离安装 CLI、打包 CLI 与两 EXE 版本资源一致。发布源 `054d814…` 已推 `main`；annotated tag `v0.3.1` 对象 `c923aea…` 解引用到同一提交；Release `486897742` flags 已由 API 读回确认。发布前基线 `9ed68944518e4b96944260d7d768fc63435b93d0` 的交付内容与独立复审保留；该提交的托管 Windows CI 曾失败（见 A9d），仅在最终发布源追加测试启动器可靠性修复与对应测试端口调整，不回退产品修复。 |
| A2 | P0 Studio 根因修复 | **已实现并随最终资产验证（纯前端）** | `canvas.js`：`buildScene` 按板/文档作用域纳入 `source="standalone"` 焊盘、不再依赖 `compById`；新增统一几何消费 `bbox_mm` / `polygon_points_mm` / `circle_mm`，`width_mm:null/height_mm:null` 不再退化为 0；线性多边形按全局 mm 顶点 + Y 翻转绘制，不重复套器件旋转；真实轮廓命中（含边界容差、凹口不误中）与 circle 半径命中；器件外框、场景边界、网格索引与高亮使用真实几何。`app.js`：检查器/悬停提示显示 POLYGON 几何与真实外接框，standalone 显示“独立焊盘（无器件归属）”且不提供“选中所属器件”；网络、diff、选中、悬浮与缩放平移消费同一几何。后端解析/规则/API 架构未改。 |
| A3 | 新增真实 Chrome 合成回归 | **PASS 7/7（最终源码；CI Windows 未跳过）** | `tests/studio_geometry_chromium.mjs`（Python 测试 `tests/test_fix_studio_frontend.py::ChromiumFrontendTests::test_real_chrome_polygon_and_standalone_regression`）。自包含双板 fixture：计数、standalone 按板筛选、bbox、真实像素轮廓（凹口不填铜、CIRCLE 圆填充）、实体/凹口/边界/bbox 角部命中、真实鼠标点击选中与检查器、standalone 悬停 tooltip、缩放平移、板卡切换，以及 **0 JS `pageerror` / 0 控制台错误**。最终本地日志 `D:\new\eprj3-doctor-v031-release\logs\local-geometry-launchfix.log`；发布源 Windows CI 未把真实 Chrome 测试列入 SKIP。 |
| A4 | RealPassKeyBand 最终 wheel 与打包 EXE 实测 | **PASS（两条最终交付路径，真实已安装 Chrome）** | 画布由 v0.3.0 的 **205** 恢复为 **219** 焊盘。**最终 wheel CLI** `eprj3-doctor studio RealPassKeyBand --no-browser`：`/api/health.tool_version=0.3.1`，state 219 焊盘、FULL；画布 `50 器件 · 219 焊盘 · 734 走线`，`invalid=0`，197 rect/4 polygon/18 ellipse，**14 standalone、4 POLYGON（8 顶点，bbox 约 1.300 × 1.050 mm）**；四个多边形均真实内部点命中、凹口空白不误中、逐一点击选中自身，tooltip 可见，检查器含“线性多边形 / 1.300 mm × 1.050 mm”；BAT+ standalone id `6505af31f5e7ca16` 实际点击命中并显示独立归属、`gotoButton=0`；`pageErrors=[]`，控制台仅 1 条既有 favicon 404 噪声。**解压后的 `EPRJ3 Doctor Studio.exe --no-window --view studio`**：`/launch/api/health` 报 `0.3.1 · release-0.3.1`、mode headless、项目 loaded；真实 Chrome 在 `/studio` 重现全部 219/14/4 计数与四次多边形点击、BAT+ 点击和检查器结论，`pageErrors=[]`、`consoleErrors=[]`、`failedResponses=[]`。两条路径运行中 HTTP 实际下发的 `canvas.js` 46,485 B（`bac45eb8…8fd8a`）与 `app.js` 116,190 B（`8f42f174…f84b`）均与 tag/wheel/打包输入清单字节一致，排除旧前端。原始结果：`D:\new\eprj3-doctor-v031-release\verify\studio\wheel-studio-evidence.json`、`exe-studio-evidence.json`、各自 `*-browser-probe.json` 与 `*-v031-realpass*.png`。 |
| A5 | 完整 Python 离线回归（最终发布源） | **PASS（本地最终树与托管 CI）** | 在发布源 `054d814…` 干净树本地运行 `python -X utf8 scripts/verify.py --offline`：exit 0，`discovered=1121 / passed=1115 / failed=0 / errors=0 / inconclusive=0 / skipped=6`；跳过为未构建扩展/无本地扩展候选/环境符号链接权限，**不计通过**。日志 `D:\new\eprj3-doctor-v031-release\logs\precommit-verify-offline.log`。发布源托管 CI Windows job 为 `1121 discovered / 1111 passed / 0 failed / 0 errors / 10 skipped` 且 Offline verification PASS；Ubuntu 3.10/3.11/3.12 及扩展/meta/provenance/upstream jobs 均成功（A9d）。冻结前独立复审的 1121/1114/0/7 仍保留于 `D:\new\eprj3-doctor-v0.3.1-独立复审.md`，不替代最终发布源结果。 |
| A6 | 既有 Studio 与原生焊盘回归 | **PASS** | 在最终发布源/启动器上本地真实 Chrome：新增几何 **7/7**、既有 Studio **13/13**、v0.2.1 多板 diff **8/8**，均 0 failed；日志 `D:\new\eprj3-doctor-v031-release\logs\local-*.log`。发布源 Windows CI run `50134801752` 的离线 10 条 SKIP 全部属于扩展未构建、无 EDA 客户端、真实样本/符号链接等环境项，`ChromiumFrontendTests` 与 `ChromiumV021DiffA11yTests` 均不在 SKIP 清单中；失败基线中实际启动失败的正是该套 Chrome 回归，修复后全套通过。 |
| A7 | 真实工程门禁不回退 | **PASS：三条最终交付路径各 11/11 FULL/PARSE=0** | 固定 11 个真实工程（输入树 pin 前后不变）：**① 最终 wheel 隔离安装的 Python API** 运行 `verify_real_projects.py` exit 0，11/11 passed、gate PASS；**② 最终 wheel CLI** `parse` + `check -f json` 11/11 对账通过；**③ 解压后打包内 `eprj3-doctor.exe` CLI** 同口径 11/11 对账通过。全部工程 `coverage=FULL`、`parse_error_records=0`、PARSE findings=0、unsupported/malformed=0；11 工程计数与冻结预期一致，RealPassKeyBand 219 焊盘/12216 记录/175 error/63 warning，prompt-badge-4layer 719、STM32Ruler 181、case1-555 26、KicadConv 12、emc-faulty 28、emc-fixed 30、io-rev-a 18、io-rev-b 20、signoff-before 28、signoff-after 28。证据：`verify\wheel-real-gate.json`、`verify\cli-gates-validation.json`、`verify\logs\wheel-cli-real-gate.log`、`exe-cli-real-gate.log` 及 `verify\wheel-cli-results\`、`exe-cli-results\`。 |
| A8 | 三个 README 案例实跑 | **PASS（实际退出码；wheel CLI 与打包 CLI 一致）** | ① `good-board`：`总问题: 0 (error=0, warning=0, info=0)`、FULL、**exit 0**；② `dup-refdes`：`总问题: 3 (error=3, warning=0, info=0)`（E002×2、E005×1）、FULL、**exit 1**；③ `typec-breath-led --strict`：`总问题: 9 (error=0, warning=9, info=0)`（9×W001）、FULL、**exit 1**；不加 `--strict` 对照 **exit 0**。两条最终 CLI 路径均一致。证据 `verify\wheel-readme-cases.json`、`exe-readme-cases.json`、`verify\logs\wheel-case*.txt`、`exe-case*.txt`。 |
| A9 | v0.3.1 发布资产、构建、来源与 CI | **PASS：已上传并读回一致；unsigned** | 精确五资产见下表 B；Release API `id=486897742`、`draft=false`、`prerelease=true`，body 与已发布说明一致。新 wheel/Windows ZIP/source ZIP/SHA256SUMS 从最终 tag 洁净构建/生成；`.eext` 是复用 v0.3.0 同一旧字节（非新构建）。五个附件经 API digest/size 与再次公开下载 SHA256 双重对账。发布源 CI run `50134801752` completed/success，8/8 jobs。具体子项见 A9a–A9e。 |
| A9a | wheel 隔离安装、元数据与适用专项 | **PASS** | 全新 venv `--no-index --no-deps` 安装最终 wheel，exit 0；import 指向 `D:\new\eprj3-doctor-v031-release\verify\wheel-venv\Lib\site-packages\eprj3_doctor\__init__.py`，`__version__=0.3.1`，CLI `eprj3-doctor 0.3.1`。`verify_pypi_metadata.py` PASS：Name `eprj3-doctor`、Version `0.3.1`、Requires-Python `>=3.10`、License `MIT`、Description-Content-Type `text/markdown`、Description 4,886 chars、`Requires-Dist` 为空；wheel 38 成员，zip test 通过。在不含源码包的镜像中用该 wheel 运行核心/兼容/文档适用专项：244 tests，**242 passed / 0 failed / 0 errors / 2 skipped**（跳过为无本地 ignored 扩展候选、无 git tags）；明确排除依赖外置 `validate-source.js` 或读取源码检出文件而不适用于纯 wheel 的用例。证据 `verify\wheel-inventory.json`、`verify\logs\wheel-install.log`、`wheel-targeted-tests-applicable.log`。 |
| A9b | Windows ZIP 洁净解压、重现构建与版本/签名 | **PASS（NotSigned）** | 最终 ZIP 重新解压到独立目录；`verify_build.py --package-dir … --source-root <洁净 tag 检出> --zip …` exit 0：**60 输入文件**、`input_fingerprint=46f6141df9d5e7b88f8ae89ae1762dbbe4161040c776cf1503b28e69ede776a4`、包内 1,222 文件 SHA256 与 ZIP 1,223 条目（含目录）全部一致，toolchain verified。`_internal/_build_info.json`：core_version `0.3.1`、build_tag `release-0.3.1`、head_commit `054d81464463d61e34c6f6137f83ca15762787b5`、working_tree_dirty=false、dirty_files=[]、CPython 3.11.9 x64/PyInstaller 6.22.3。两 EXE：`EPRJ3 Doctor Studio.exe` 7,008,869 B 与 `eprj3-doctor.exe` 2,492,725 B，均 **FileVersion `0.3.1.0`、ProductVersion `0.3.1`、ProductName `EPRJ3 Doctor Studio`、Authenticode `NotSigned`、timestamped=false、signer/timestamp null**。内置 CLI `--version` 为 `eprj3-doctor 0.3.1`；GUI EXE `--version`/launcher health 显示 `0.3.1 · release-0.3.1`。证据 `verify\logs\windows-build.log`、`windows-verify-build.log`、`verify\exe-identity.json`、`windows-out\build-summary.json`。 |
| A9c | 许可/来源与归档完整性 | **PASS** | `verify_provenance.py --root <洁净 tag 检出> --all-tree --release-zips <五类归档>` exit 0：树 `files_scanned=1127 unresolved=0 approved_roots=12 first_party_roots=5`；wheel 38、复用 eext 16、source ZIP 1,127、Windows ZIP 1,223 文件扫描全部 PASS，`RESULT: PASS violations=0`。source ZIP 为最终 annotated tag 的 `git archive`（1392 文件条目、单根 `eprj3-doctor-0.3.1/`、zip test 正常），关键源码/启动器/README 字节与 tag 检出相同。日志 `verify\logs\provenance-release.log`。 |
| A9d | 发布源托管 CI | **PASS：run `50134801752` completed/success，8/8 jobs** | commit `054d81464463d61e34c6f6137f83ca15762787b5`（push），<https://github.com/naixi000777/eprj3-doctor/actions/runs/50134801752>。成功 jobs：`release-verification (ubuntu-latest, 3.10/3.11/3.12)`、`release-verification (windows-latest, 3.11)`、`pypi-metadata-verification`、`provenance-release-verification`、`extension-verification`、`upstream-compatibility`。Windows offline `1121 discovered / 1111 passed / 0 failed / 0 errors / 10 skipped`、official-validator 3/3、fixtures/provenance PASS；10 SKIP 未计通过。**失败基线已真实定位：** 原 `9ed6894…` run `50133043564` 为 7 success + Windows job failure（`test_real_chrome_cdp_frontend_regressions` 自启动 Chrome 后调试端口 15 秒未就绪）；发布源 `054d814…` 的 `scripts/cdp.mjs` 改用 Chrome 自选空闲端口/`DevToolsActivePort`、后备浏览器与失败诊断，并将两套 Chrome 回归切到实际端口，随后上述 8/8 全成功。原始 JSON/日志：`D:\new\eprj3-doctor-v031-release\released\ci-release-source.json`、`ci-release-source-windows-evidence.txt`、`baseline\ci-50133043564-win.log`、`baseline\ci-50134801752-win.log`。 |
| A9e | 扩展 `.eext` 复用事实 | **PASS（仅同字节复用；非新构建/非新验证）** | `eprj3-doctor_v0.3.2.eext` 从 v0.3.0 Release 下载取回，69,382 B、SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`，与 v0.3.0 API digest 和本版上传后 API digest 一致。`git diff v0.3.0..v0.3.1 -- extensions` 为空；不称 v0.3.1 重建扩展或真实嘉立创 EDA 客户端新验证，扩展广场上架未宣称。 |
| A10 | 参赛文档回填、产品页结构与一致性 | **2026-12-18 晚再更新为声明式验收版** | 主 [README](README.md) 已从“体检”主打改为“声明式验收 + 基线回归”，以一条命令随仓样例、官方 CLI 真实回环、公开工程 DRC 对照（含不利数字）、完整项目使用指南与限制为首屏证据；旧版“30秒安装/三案例/Studio首屏”已被本轮页面取代，历史仍可从 Git 读取。A 节精确发行台账不删除。模型兼容入口 [v0.3.1 模型实测](docs/MODEL_COMPATIBILITY.md)、[集成指南](docs/INTEGRATION_EASYEDA_CLI.md)保留；本轮文档/测试/证据更新是发布源之后的独立工作，**不用旧发布 run `50134801752` 冒充其 CI**。 |
| A11 | 诚实边界（不随发布扩大） | **保留；新增数据不作营销外推** | `FULL` 仅指解析覆盖，不等于完整 DRC/电气正确性/可制造/实物签核；有限规则不替代官方全量 DRC。曲线 POLYGON 与未知 pad 形状 fail-closed，W004 带孔对象不可判定。两 EXE `NotSigned`、无受信时间戳，不称正式稳定版、签名版或独立第三方认证。模型兼容当前仅引用[本轮 v0.3.1 实测](docs/MODEL_COMPATIBILITY.md)，保留质量备注；仅有 token 计数或未返回推理正文的组不补造过程，旧 RC2/CC1 仅历史。Project REAL 仍为内部研究展示、不可全量复现、正式最终 JSON 待产出。公开 DRC 对照只支持其明确分层与同一谓词，不宣称准确率高、召回率或与官方等同；官方参照误报率偏高正是坚持声明式验收定位的原因。官方 CLI 闭环的第二次 R1 移动是**刻意受控回归**，EMC 为 MIT 公开示例、BOM 字段稀疏，不宣称量产可采购；实测限本机单版本/模式、非冷启动证明。独立干净 VM、外部盲测未做；社区文章已入库并不等于平台已过审，真实 star/issue 不能保证或伪造。旧样例许可/隐私（v0.2.1 当时 11 个旧派生目录/265 个文件、历史 rc3 14 张 PNG 等）未撤回、不称已清偿，见 [历史归档](docs/history/README.md) 与 [证据入口](evidence/README.md)。 |

## B. v0.3.1 Release 实际资产（本地重算 = API digest/size = 重新下载）

| v0.3.1 Release 实际资产 | 精确字节数 | SHA-256 | 来源 |
|---|---:|---|---|
| `eprj3_doctor-0.3.1-py3-none-any.whl` | 305,979 | `2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047` | 从最终 tag 洁净检出 `python -m build --wheel`；新构建 |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,336,439 | `7b7150bc71a03ef7f16eb05b75328ca7609ce0caa48e0786159d419e8c6ef49a` | 从最终 tag 洁净检出仓库 `build.ps1`；新构建 |
| `eprj3-doctor-0.3.1-source.zip` | 17,299,013 | `a337d0547e2d6d53ea39e20af4fe857c009edf24d2be84623cb382bad025c1a4` | 最终 annotated tag `git archive`；新生成 |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` | **复用 v0.3.0 旧已发布同字节附件；非本次重建、非新客户端验证** |
| `SHA256SUMS.txt` | 391 | `072d9c2e72280fd71c092c194d84660141997d424c4d3496843d773141f55f06` | 前四项本地 SHA256 清单；新生成 |

- GitHub Release：`id=486897742`；HTML URL <https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1>；API URL <https://api.github.com/repos/naixi000777/eprj3-doctor/releases/486897742>；`prerelease=true`、`draft=false`、`published_at=2026-12-17T19:17:30Z`（Asia/Shanghai 2026-12-18 03:17:30）。标题 `EPRJ3 Doctor Studio 0.3.1 - Studio standalone pads and native POLYGON rendering (unsigned prerelease)`。
- 五资产 Release asset id：wheel `897400940`、Windows ZIP `897400947`、source ZIP `897400943`、eext `897400948`、`SHA256SUMS.txt` `897400950`；API `state=uploaded`、`digest=sha256:<本地哈希>`、size 全等。重新公开下载到 `D:\new\eprj3-doctor-v031-release\released\downloads\` 后逐文件 SHA256/字节再次一致。

## C. 最终证据路径索引（本地发布工作区，不写入已发布 tag/附件）

- 发布身份/制品/读回：`D:\new\eprj3-doctor-v031-release\tag-identity.json`、`local-assets.json`、`dist\SHA256SUMS.txt`、`released\release.json`、`released\downloads\`、`windows-out\build-summary.json`。
- 构建日志/环境：`verify\logs\windows-build.log`、`wheel-build.log`、`wheel-install.log`、`verify\windows-clean\EPRJ3-Doctor-Studio-Windows-x64\`、`source\` 与 `source-wheel\`（均在最终 tag `v0.3.1` 的洁净检出上构建）。
- wheel：`verify\wheel-inventory.json`、`verify\wheel-readme-cases.json`、`verify\wheel-real-gate.json`、`verify\logs\wheel-targeted-tests-applicable.log`、`verify\logs\wheel-cli-real-gate.log`、`verify\wheel-cli-results\`。
- Windows/EXE：`verify\logs\windows-verify-build.log`、`verify\exe-identity.json`、`verify\exe-readme-cases.json`、`verify\logs\exe-cli-real-gate.log`、`verify\exe-cli-results\`、`verify\cli-gates-validation.json`。
- Studio 真实 Chrome：`verify\studio\wheel-studio-evidence.json`、`exe-studio-evidence.json`、`wheel-browser-probe.json`、`exe-browser-probe.json`、`wheel-v031-realpass*.png`、`exe-v031-realpass*.png`、`verify\logs\studio-*-orchestrator.log`、`studio-*-probe.std*.txt`。探测脚本：`tools\verify_studio.py`（只读真实工程，使用已安装 Chrome 与既有独立浏览器探针 `D:\new\eprj3-doctor-v031-independent\browser_probe.cjs`）。
- 来源/CI：`verify\logs\provenance-release.log`、`released\ci-release-source.json`、`released\ci-release-source-windows-evidence.txt`、`baseline\ci-50133043564-win.log`。冻结前独立复审原件：`D:\new\eprj3-doctor-v0.3.1-独立复审.md`、`D:\new\eprj3-doctor-v031-independent\`（只读保留，不被本次结果覆盖）。

## D. 发布后增量、外部状态与保留边界

1. **演示视频：** README 当前主推仓内完整项目使用指南 `docs/media/EPRJ3-Doctor-Usage-Guide.mp4`：**271.728 秒（4 分 31.73 秒）**，1920×1080 H.264 High/yuv420p/30fps、AAC-LC 48kHz 双声道、15,475,659 字节（修订版），SHA-256 `fa7de96a47b566e1312efafca92c2b6ffa75d824f47481c1647772e305640167`，全流解码退出码 0。声明式段以四条真实分阶段 CLI 终端实录呈现初始 test、仅移动 R4 的 benign 回归 PASS、破坏性回归 1 PASS/4 FAIL 的完整报告、恢复后回归 PASS，替代输出出齐后的长定格；全程实速、仅裁去启动空窗，原始日志/视频与退出码 0/0/1/0 逐项对账。旁白为 **Fish Audio** 普通话男声（用户指定声线，纯人声、无背景音乐，35 句请求均 HTTP 200），画面为深蓝纯底大留白极简排版，字幕纯白加柔和阴影、无底框/胶囊。内容按完整使用路线：安装与版本→工程体检/严格告警→声明式随仓样例实跑→INCONCLUSIVE 触发与恢复→官方 CLI 实际受控回归/制造导出→Studio/EDA 入口→仓库与收束。新录真实终端（INCONCLUSIVE 触发/恢复、声明式样例）及复用素材逐镜标注在 [制作报告](docs/media/制作报告.md)，与成片/SRT/封面哈希、纯人声与抽帧核验同处归档；配音密钥只在运行时注入，仓内与成片零持存。B 站此前公开条目保留为历史发布记录；仓内新成片尚未上传视频平台，不将仓库公开写成平台已发布。
2. **官方 CLI 闭环已取得实跑，不再是未做项：** `docs/OFFICIAL_CLI_LOOP.md`、`evidence/official-cli-loop/`、`scripts/reproduce_official_cli_loop.py` 与测试记录公开了 headless 就绪根因、AI 官方 API 改位号丝印、1→0→1→0 严格 Doctor、制造导出三类内容校验与独立重跑。边界保持：单机 Windows/客户端 4.1.123/HALF_OFFLINE、复用既有 bridge、冷启动未验证、保存非字节确定、受控回归为刻意注入；STM32Ruler 原始导出可行但未过严格门禁/许可未声明，不混算。**公开工程 DRC 对照**已入 [benchmark](benchmarks/official-drc-vs-doctor/README.md)：主样本门禁一致66.7%，E006 官方参照未同报47/47，其中31对边界、16对表示差异，无官方正例召回不可估；不称准确率高或替代官方 DRC。W004 与其他规则未按同谓词纳入误报率。
3. **签名、社区与产品边界：** 两 EXE 仍未签名（`NotSigned`/`timestamped=false`）；未做独立干净 Windows 10/11 VM 验收、扩展广场上架、官方认证或上游采用。社区文章正文、封面、分享短文与发布清单已在 [docs/community](docs/community/README.md) 随仓库公开；**OSHWHub 实际投稿审核、传播有礼凭证提交、新成片上传至视频平台、前10 star、真实用户 issue 属于外部账号/真实用户结果**，仓库存稿不冒充已发布，更不购买、交换或伪造。完整官方 DRC/电气/仿真/实物签核、曲线与未知焊盘精确支持、可选 BOM 归一、Project REAL 正式最终 JSON 等未扩围；旧 tags/Release/附件/Git 历史与许可/隐私边界未改写、未撤回。

## E. 复现入口

以下入口在仓库根目录执行，路径统一正斜杠，PowerShell 与 POSIX shell 均可读；`python` 指按 pyproject.toml 安装的环境，或显式换成虚拟环境解释器。

```text
# 60 秒自足样例：样例工程、规格、基线、证据全部在仓内；不依赖真实样本目录
python scripts/demo_declarative.py

# 本轮新证据的离线一致性/指标复算（不联网、不启动官方客户端）
python -m unittest -v tests.test_declarative_example tests.test_official_cli_loop_evidence tests.test_official_drc_benchmark

# 完整离线回归
python -X utf8 scripts/verify.py --offline

# 最终 tag 与旧发行台账（在含 tag 的干净检出）
git cat-file -t v0.3.1
git rev-parse v0.3.1
git rev-parse 'v0.3.1^{commit}'

# 真实 Chrome 可选回归（需 Node 与已安装 Chrome）
node tests/studio_geometry_chromium.mjs
node tests/studio_frontend_chromium.mjs
node tests/studio_v021_diff.mjs

# 既有真实工程清单的可选复测：第三方工程不随仓库分发，按脚本配置/manifest 准备后传根目录
python -X utf8 scripts/verify_real_projects.py --samples-root <REAL_PROJECTS_ROOT>

# 官方 CLI 闭环与公开工程 DRC 对照需固定公开工程和官方客户端；参数见 docs/OFFICIAL_CLI_LOOP.md 与 docs/OFFICIAL_DRC_BENCHMARK.md
python scripts/reproduce_official_cli_loop.py --client "<OFFICIAL_CLIENT_EXE>" --doctor-src "<REPO>/src" --run-root "<FRESH_EXTERNAL_WORK_DIR>"
python scripts/benchmark_official_drc.py --help
```

发布页仍保留历史 Windows ZIP 的构建/验签说明：在独立目录同时放置 ZIP 并解压出同名顶层目录，使用 `python packaging/windows/verify_build.py --package-dir <UNZIPPED_DIR> --source-root <clean-tag-checkout> --zip <RELEASE_ZIP>` 校验；这条只适用于 Windows 发布资产，不是体验声明式验收的前置条件。

现行验收结论以本页、[README](README.md)、[v0.3.1 正式发行说明](docs/release/V0.3.1_RELEASE_NOTES.md) 与 GitHub Release `486897742` 读回为准；历史冻结事实见 [历史归档](docs/history/README.md)。

#嘉立创EDA AI生态热身赛
