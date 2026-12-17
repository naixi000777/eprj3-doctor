# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试：把设计要求写成可执行规格，对嘉立创 EDA 专业版 `.eprj3` 工程做**确定性体检、声明式测试、基线与改版回归**，用 PASS / FAIL / INCONCLUSIVE 和可定位证据说话，不靠模型自述。

[当前验收表](ACCEPTANCE.md) · [v0.3.1 正式发行说明](docs/release/V0.3.1_RELEASE_NOTES.md) · [历史发布与合规归档](docs/history/README.md) · [赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)

> **当前版本：v0.3.1 Studio 原生焊盘补丁已作为 GitHub unsigned prerelease 发布。** 发布源码 `054d81464463d61e34c6f6137f83ca15762787b5`，annotated tag `v0.3.1` 对象 `c923aeae54c7f46369a682ec7fe10880239c2079`，GitHub Release 数字 ID `486897742`（`prerelease=true`、`draft=false`）。Windows 两 EXE 为未签名 `NotSigned`；这是**未签名预发行，不是正式稳定版、签名版或独立第三方认证**。旧 v0.3.0 及更早 tag、Release、附件与哈希保持冻结。

> **扩展另有独立版本线（2026-12-18）：最新嘉立创EDA扩展 v0.3.3 已作为独立的 unsigned Pre-release [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3) 发布**（Release id `486935481`，附件`eprj3-doctor_v0.3.3.eext` 70,781 B / SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`）。本次只发行编辑器扩展，**主产品/Studio仍为v0.3.1**；扩展修复M9/C10后TS/当前Python33/33，并完成本机真实EDA V4.1.123的限定安装/检查/定位回读冒烟，范围、截图与原始证据见[v0.3.3发布证据](extensions/lceda/docs/evidence-v0.3.3/README.md)。下方v0.3.1资产表是主产品Release历史事实，其中冻结的旧v0.3.2扩展不含v0.3.3修复。

![EPRJ3 Doctor Studio v0.3.1 打开 RealPassKeyBand：画布 50 器件 / 219 焊盘 / 734 走线，右侧检查器显示选中 SW2:3 的真实 POLYGON 外接框](docs/assets/studio-v031-realpass.png)

*真实 Chrome 中的 v0.3.1 Studio（RealPassKeyBand，未裁剪）。选中 SW2:3 后可看到 `POLYGON`、8 顶点线性多边形和 1.300 mm × 1.050 mm 外接框；画布计数与后端/工程树的 219 一致。*

## 30 秒安装

要求 Python 3.10+；核心运行时零第三方依赖，体检、设计测试、基线与 Studio 都不需要 EDA 客户端、模型 API Key 或联网。

```powershell
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
# 期望输出：eprj3-doctor 0.3.1
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` / `eprj3-doctor.exe` 换成 `.venv/bin/python` / `.venv/bin/eprj3-doctor`。离线安装可下载下方最终 wheel，在全新 venv 中执行 `pip install --no-index --no-deps .\eprj3_doctor-0.3.1-py3-none-any.whl`。

| v0.3.1 已发布资产（[GitHub Pre-release ID `486897742`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1)） | 用途 | 字节数 | SHA-256 |
|---|---|---:|---|
| [eprj3_doctor-0.3.1-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3_doctor-0.3.1-py3-none-any.whl) | Python 3.10+，任意平台 wheel（本次洁净构建） | 305,979 | `2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/EPRJ3-Doctor-Studio-Windows-x64.zip) | Windows x64 便携版（未签名，本次洁净构建） | 20,336,439 | `7b7150bc71a03ef7f16eb05b75328ca7609ce0caa48e0786159d419e8c6ef49a` |
| [eprj3-doctor-0.3.1-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor-0.3.1-source.zip) | 最终 annotated tag 的 `git archive` 源码包 | 17,299,013 | `a337d0547e2d6d53ea39e20af4fe857c009edf24d2be84623cb382bad025c1a4` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor_v0.3.2.eext) | **复用旧已发布资产**的 EDA 扩展，非本次重建、非新客户端验证 | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/SHA256SUMS.txt) | 前四项资产校验和 | 391 | `072d9c2e72280fd71c092c194d84660141997d424c4d3496843d773141f55f06` |

GitHub Release API 返回的字节数与 `sha256:` digest 已逐项和本地制品、`SHA256SUMS.txt` 以及重新下载的附件对账一致。`eprj3-doctor_v0.3.2.eext` 在 v0.3.0 Release 与本次 v0.3.1 中字节完全相同，只是为下载完整性复用；`extensions/` 在 v0.3.0..v0.3.1 无源码变化，不扩大为真实嘉立创 EDA 客户端复验或扩展上架。

发布前说明：原始基线 `9ed68944518e4b96944260d7d768fc63435b93d0` 的托管 Windows CI 曾出现真实 Chrome 调试端口启动失败；最终发布源 `054d814…` 只加固 `scripts/cdp.mjs` 的测试启动可靠性并让两套浏览器回归使用 Chrome 自选端口，不改变产品前端或后端语义。发布源 CI run `50134801752` 为 **completed/success，8/8 jobs 成功**。

## 三个可直接运行的案例

以下命令在克隆仓库根目录、完成上面的安装后，于 PowerShell 直接执行；预期输出和退出码已在最终 v0.3.1 wheel 隔离安装与打包内 CLI 上分别实跑一致。

### 1. 正常板：0 findings，退出码 0

```powershell
eprj3-doctor check tests\fixtures\good-board\project --no-color
```

预期：`总问题: 0 (error=0, warning=0, info=0)`；`覆盖率: FULL`；退出码 **0**。

### 2. 位号重复与跨文档缺失：FAIL，退出码 1

```powershell
eprj3-doctor check tests\fixtures\dup-refdes\project --no-color
```

预期：`总问题: 3 (error=3, warning=0, info=0)`，包含 `E002` 两次与 `E005` 一次；`覆盖率: FULL`；退出码 **1**。

### 3. warning 在严格模式下阻断：退出码 1

```powershell
eprj3-doctor check tests\fixtures\typec-breath-led --strict --no-color
```

预期：`总问题: 9 (error=0, warning=9, info=0)`，9 条均为 `W001` 丝印压焊盘告警；`覆盖率: FULL`；退出码 **1**。同一工程不加 `--strict` 时退出码为 **0**，适合在 CI 中用严格模式把 warning 也作为门禁。

## 真实板验收故事：把“后端识别了”变成“Studio 真的看得到、点得中”

旧版 v0.3.0 的后端已恢复 RealPassKeyBand 的 219 个焊盘，但独立复测发现 Studio 只显示 205 个：14 个 `source="standalone"`、不属于任何器件的独立焊盘被前端过滤；4 个原生 `POLYGON` 焊盘因 `width_mm/height_mm=null` 被画成约 1 px 的点，命中、器件外框和检查器也失真。

**v0.3.1 只修 Studio 前端消费链，不改已通过复测的后端解析与规则语义：**

- `buildScene` 按板/文档作用域保留 standalone 焊盘，不把独立焊盘硬塞给某个器件；器件包围盒与场景适配范围也纳入真实焊盘几何。
- 统一焊盘几何：优先用 IR 的 `bbox_mm` 做裁剪/命中外框；线性 `POLYGON` 按全局 `polygon_points_mm` 绘制并做 Y 翻转，不重复应用器件旋转；`POLYGON CIRCLE` 用 `circle_mm`/`bbox_mm`；RECT/OVAL/ELLIPSE 保持原尺寸路径；`null` 不再退化成 0 尺寸。
- 多边形按真实轮廓命中（凹口空白不误中，边界保留屏幕容差），circle 按半径命中；检查器与悬停提示显示“几何/外接框”，standalone 显示“独立焊盘（无器件归属）”；网络高亮、差异定位、选中状态与器件外框均使用同一套几何。

v0.3.1 真实工程门禁在**最终 wheel 隔离安装（Python API）、最终 wheel CLI、解压后的打包内 CLI** 三条路径均为 **11/11 PASS、全部 `coverage=FULL`、`parse_error_records=0`**；RealPassKeyBand 为 219 焊盘 / 12216 记录 / 175 error / 63 warning，后端计数与 v0.3.0 冻结预期一致。

![v0.3.1 放大后的 SW1/SW2 四个 L 形 POLYGON 焊盘，顶部与右侧有真实铜面，凹口不填铜；右侧检查器与悬停提示显示真实外接框](docs/assets/studio-v031-polygon-detail.png)

| RealPassKeyBand Studio 实测 | v0.3.0 | v0.3.1 |
|---|---:|---:|
| 后端 state / 工程树焊盘 | 219 / 219 | 219 / 219 |
| 画布 `#pane-before-sub` | 50 器件 · **205** 焊盘 · 734 走线 | 50 器件 · **219** 焊盘 · 734 走线 |
| 显示的 standalone 独立焊盘 | 0（被过滤） | **14** |
| 4 个 POLYGON（SW1:3、SW1:4、SW2:3、SW2:4） | 约 1 px 小点，bbox 退化 | 8 顶点 L 形轮廓，外接框约 1.300 × 1.050 mm，逐一点击选中并显示正确属性 |

**新增回归（少而准）：** `tests\studio_geometry_chromium.mjs` 用自包含的双板合成 fixture，在真实 Chrome/CDP 中断言场景计数、standalone 板作用域、线性/CIRCLE/凹口像素轮廓、bbox、命中/选中/悬停/检查器、缩放平移，以及零 `pageerror`/零控制台错误；`tests\test_fix_studio_frontend.py` 已将其纳入 Python 测试发现。最终 wheel CLI 与解压后的打包 Studio EXE 还分别在真实已安装 Chrome 中打开 RealPassKeyBand：画布均显示 **219 焊盘、invalid=0、14 standalone、4 POLYGON**，四个多边形逐一点击均选中并显示正确轮廓/外接框，BAT+ 独立焊盘实际点击命中并显示“独立焊盘（无器件归属）”；打包 EXE 为 `pageErrors=[]`、`consoleErrors=[]`，wheel 仅有 1 条已知 favicon 404 噪声、`pageErrors=[]`。两次 HTTP 实测下发的 `canvas.js`（46,485 B）与 `app.js`（116,190 B）哈希均与最终 tag/wheel/打包输入清单一致。截图与证据见 [验收表](ACCEPTANCE.md) 和 [v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

**诚实边界（集中保留）：**

- **已发布但仍是未签名预发行：** v0.3.1 已作为 unsigned prerelease 发布（源码 `054d814…`、tag 对象 `c923aea…`、Release `486897742`）；两 EXE 的 FileVersion 为 `0.3.1.0`、ProductVersion 为 `0.3.1`，Authenticode 均为 `NotSigned`、`timestamped=false`。发布源 CI run `50134801752` 已 **completed/success，8/8 jobs 成功**；这不是正式稳定版、签名版、独立第三方认证或全部验收完成。
- `coverage_status=FULL` 只表示输入记录被无损识别，**有限规则体检不等于完整官方 DRC/DFM、电气验证、仿真或打样签核**。曲线 `ARC/CARC/C` 多边形与未知新焊盘形状仍按 `UNSUPPORTED_NATIVE_VARIANT` fail-closed；规则、采购权威与引脚级网络覆盖有限，详见 [已知限制](docs/KNOWN_LIMITATIONS.md)。
- 主产品v0.3.1发布时未新验证扩展（`.eext`仅复用同字节历史v0.3.2资产，非v0.3.1新构建或真实客户端验证）；其后独立的扩展v0.3.3已完成限定实机冒烟，见[发布证据](extensions/lceda/docs/evidence-v0.3.3/README.md)，不外推为全功能矩阵或主产品v0.3.1认证。本次未做独立干净 Windows 10/11 VM 端到端验收。模型兼容矩阵是作者加工后的历史诊断案例，不等同任何厂商官方认证，也不是当前重测——历史口径为 **6 家厂商、7 个模型、26 组运行（24 组共同基准 + 2 组额外模型补充）**。Project REAL 是内部研究展示、不可全量复现，正式最终 JSON 待产出。
- 旧版本 tag、Release 附件与 Git 历史保持不动；旧样例许可/隐私事项（如 v0.2.1 当时 11 个旧派生目录/265 个文件、历史 rc3 14 张 PNG 等）未撤回、不称已清偿。完整旧发布记录、哈希、provenance 与隐私说明已迁入 [历史归档](docs/history/README.md) 及 [证据入口](evidence/README.md)，不删除。

## 视频、当前验收表与复现入口

- **演示视频（v0.3.1 占位，待维护者录制上传）**：当前没有 v0.3.1 视频，不用历史视频充当。录制后在此补链接，并带统一话题 `#嘉立创EDA AI生态热身赛`；建议主镜头：RealPassKeyBand 选中/放大四个多边形 → 断网/无 Key 复跑 → 异常分支与已知限制。社区传播、外部采用/盲测与真实用户反馈尚未开展。
- **当前验收表**：[ACCEPTANCE.md](ACCEPTANCE.md)。本次 v0.3.1 最终验证摘要：

| 检查 | v0.3.1 实际结果 |
|---|---|
| 完整 Python 离线回归 `scripts/verify.py --offline`（发布源 `054d814` 干净树，本地） | exit 0；discovered **1121** / passed **1115** / failed **0** / errors **0** / skipped **6**（未构建扩展、无本地扩展候选、符号链接环境等，SKIP 不计通过） |
| 隔离 wheel 兼容专项 | 244 tests：**242 passed / 0 failed / 0 errors / 2 skipped**；仅运行不依赖源码检出或外置校验器的适用专项，跳过项不计通过 |
| 真实 Chrome 回归（最终源码/启动器） | 新增几何/交互 **7/7**；既有 Studio **13/13**；v0.2.1 diff **8/8**，均 0 failed |
| RealPassKeyBand Studio 真实 Chrome | 最终 **wheel CLI** 与**解压后的打包 Studio EXE** 均为 **219** 焊盘、14 standalone、4 POLYGON（8 顶点，约 1.300 × 1.050 mm）；四个多边形与 BAT+ standalone 实际点击、检查器/提示全部正确 |
| 三案例（最终 wheel CLI 与打包 CLI） | `good-board` exit **0**；`dup-refdes` exit **1**（E002×2 + E005×1）；`typec-breath-led --strict` exit **1**（9×W001），非严格对照 exit **0**；均 FULL |
| Windows ZIP / 版本 / 签名 | `verify_build.py --zip` PASS：60 输入、1,222 包文件 SHA256 与 ZIP 一致；两 EXE `0.3.1.0` / `0.3.1` / **NotSigned / timestamped=false** |
| 发布源 GitHub Actions `CI` | run **`50134801752`**，commit `054d814…`，**completed/success，8/8 jobs 成功**（Ubuntu 3.10/3.11/3.12、Windows 3.11 的 release-verification，以及 extension、pypi-metadata、provenance-release、upstream-compatibility）；Windows 离线 1121 discovered / 1111 passed / 0 failed / 10 skipped，真实 Chrome 回归不在跳过清单中 |

- **复现入口**（仓库根目录）：

```powershell
# 完整 Python 离线回归（源码环境已按 pyproject.toml 安装）
.\.venv\Scripts\python.exe -X utf8 scripts\verify.py --offline

# 真实工程门禁（固定 11 个真实样本目录自备；详见 ACCEPTANCE）
.\.venv\Scripts\python.exe -X utf8 scripts\verify_real_projects.py --samples-root D:\new\eprj3-doctor-real-samples

# 真实 Chrome 几何/交互回归（自包含合成双板 fixture）
node tests\studio_geometry_chromium.mjs

# 原有 Studio 真实 Chrome 回归
node tests\studio_frontend_chromium.mjs
node tests\studio_v021_diff.mjs
```

更多版本、改动文件、真实板逐项证据与路径见 [ACCEPTANCE.md](ACCEPTANCE.md)、[v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)；历史版本见 [历史归档](docs/history/README.md)。

## 赛事话题与许可

本项目参加嘉立创「AI 驱动硬件开发工具生态热身赛」工具生态赛道：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem>。

**#嘉立创EDA AI生态热身赛**

自有代码采用 [MIT License](LICENSE)；第三方样例、扩展与商标遵循 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 及各自随附声明。

**让 AI 的每一次改板，都有可复核的验收依据。**
