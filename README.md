# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试：把设计要求写成可执行规格，对嘉立创 EDA 专业版工程做**离线、确定性的体检、声明式测试、基线与改版回归**。用 `PASS / FAIL / INCONCLUSIVE` 和可定位证据说话，不靠模型自述。

> 主产品 **Studio v0.3.1** · 原生扩展 **v0.3.3** · 自研代码 MIT 开源 · Python 3.10+；核心运行时零第三方依赖，核心检查无需模型 API Key。

**快速导航：** [30 秒安装](#30-秒安装) · [三个可运行案例](#三个可直接运行的案例) · [真实工程上的 Studio](#studio-v031真实工程上真的看得见点得中) · [当前版本与下载](#当前版本与下载) · [已知限制](#诚实边界) · [验收表](ACCEPTANCE.md) · [发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)

## 它解决什么问题

“已经修好了”“DRC 没报错”“AI 说没问题”都不是可复核的结论。EPRJ3 Doctor 把检查变成可重跑的证据链：

- **三种结论，不混用。** 通过是 `PASS`，发现确定问题是 `FAIL`，规则没跑、配置变了或信息不足是 `INCONCLUSIVE`——判不了不等于通过。
- **从问题追到对象。** 报告给规则、位号、网络、文件/行或坐标；Studio 把后端结果画到真实焊盘上，可选中、定位、检查，而不是只给一张分数卡。
- **不只验最终结果，还验“修复有没有偷偷删东西”。** 基线、设计断言与修复验收用于改版回归；假修复、无效目标、只清掉告警等问题有独立语义。
- **离线可复现。** CLI、Studio 与证据对普通 Python 环境可运行；真实客户端扩展是额外的只读入口，不是核心检查的依赖。

![EPRJ3 Doctor Studio v0.3.1 打开 RealPassKeyBand：画布 50 器件 / 219 焊盘 / 734 走线，右侧检查器显示选中 SW2:3 的真实 POLYGON 外接框](docs/assets/studio-v031-realpass.png)

*Studio v0.3.1 在真实 Chrome 中打开 RealPassKeyBand，未裁剪。选中 SW2:3 后可见原生 POLYGON 的 8 顶点线性轮廓和 1.300 mm × 1.050 mm 外接框；这是实际交互，不是效果图。*

## 30 秒安装

要求 Python 3.10+。在 PowerShell 中从源码安装并检查版本：

```powershell
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
# 实际输出：eprj3-doctor 0.3.1
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` / `eprj3-doctor.exe` 换成 `.venv/bin/python` / `.venv/bin/eprj3-doctor`。想离线安装，可下载[下方已发布的 v0.3.1 wheel](#当前版本与下载)，在全新 venv 中执行 `pip install --no-index --no-deps .\eprj3_doctor-0.3.1-py3-none-any.whl`。

## 三个可直接运行的案例

以下命令在克隆仓库根目录、完成上面的安装后直接执行。结果和退出码已用公开 **v0.3.1 CLI** 在本机重新实跑。

| 案例 | 一条命令 | 你会看到 | 退出码 |
|---|---|---|---:|
| 正常板：通过 | `eprj3-doctor check tests\fixtures\good-board\project --no-color` | 0 个问题；`覆盖率: FULL`；文档 50/50 | **0** |
| 坏板：重复位号 + 多余器件 | `eprj3-doctor check tests\fixtures\dup-refdes\project --no-color` | 3 个 error：`E002` 位号 R1 重复×2、`E005` PCB 元件 R2 在原理图无对应；`FULL` | **1** |
| 坏板：严格模式下 warning 阻断 | `eprj3-doctor check tests\fixtures\typec-breath-led --strict --no-color` | 0 error、9 warning，均为 `W001` 丝印压焊盘；`FULL` | **1**；不加 `--strict` 为 **0** |

<details>
<summary>展开：三个案例的实际输出要点</summary>

1. `good-board`：`总问题: 0 (error=0, warning=0, info=0)`，`覆盖率: FULL (unknown=0, skipped=0, warnings=0; 文档 50/50)`。
2. `dup-refdes`：`总问题: 3 (error=3, warning=0, info=0)`；两条 `[ERROR][E002] 原理图位号 'R1' 重复出现 2 次（页 P1）`，一条 `[ERROR][E005] PCB 元件 R2 在原理图中没有对应器件`。
3. `typec-breath-led --strict`：`总问题: 9 (error=0, warning=9, info=0)`，逐条给出 `[WARNING][W001] 丝印 'J1' 压到焊盘 J1:1` 等对象。同一工程不加 `--strict` 仍显示 9 条 warning，但退出码为 0；适合在 CI 中用严格模式把 warning 也作为门禁。

</details>

**为什么值得看：** 不是“正则扫几个关键词”。它区分真实错误、严格 CI 门禁、无法验证与信息不足；例如关掉规则或使用不匹配的基线时，应得到 `INCONCLUSIVE / config_changed`，而不是绿色通过。更多信任锚、假修复与修订回归能力见[验收表](ACCEPTANCE.md)与[发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

## Studio v0.3.1：真实工程上真的“看得见、点得中”

后端识别了不代表界面可用。旧版 v0.3.0 后端已解析出 RealPassKeyBand 的 219 个焊盘，Studio 却只显示 205：14 个 `source="standalone"` 独立焊盘被前端过滤；4 个原生 `POLYGON` 因 `width_mm/height_mm=null` 被画成约 1 px 的点，命中、外框和检查器均失真。

**v0.3.1 只修 Studio 前端消费链，不改已通过复测的后端解析与规则语义：**

- `buildScene` 按板/文档作用域保留 standalone，不把独立焊盘硬塞给某个器件；场景与器件外框纳入真实焊盘几何。
- 线性 `POLYGON` 按 IR 的全局 `polygon_points_mm` 绘制；CIRCLE-path、RECT、OVAL、ELLIPSE 使用同一套真实几何，`null` 不再退化为 0 尺寸。
- 多边形按真实轮廓命中，凹口空白不误中；检查器/提示显示几何与外接框，独立焊盘显示“独立焊盘（无器件归属）”。

![v0.3.1 放大后的 SW1/SW2 四个 L 形 POLYGON 焊盘，顶部与右侧有真实铜面，凹口不填铜；右侧检查器与悬停提示显示真实外接框](docs/assets/studio-v031-polygon-detail.png)

| RealPassKeyBand Studio 实测 | v0.3.0 | v0.3.1 |
|---|---:|---:|
| 后端 state / 工程树焊盘 | 219 / 219 | 219 / 219 |
| 画布 `#pane-before-sub` | 50 器件 · **205** 焊盘 · 734 走线 | 50 器件 · **219** 焊盘 · 734 走线 |
| 显示的 standalone 独立焊盘 | 0（被过滤） | **14** |
| 4 个 POLYGON（SW1:3、SW1:4、SW2:3、SW2:4） | 约 1 px 小点，bbox 退化 | 8 顶点 L 形，外接框约 1.300 × 1.050 mm；逐一点击选中，BAT+ standalone 也命中并显示正确归属 |

v0.3.1 真实工程门禁在**最终 wheel 隔离安装（Python API）、最终 wheel CLI、解压后的打包内 CLI**三条路径均为 **11/11 PASS、全部 `coverage=FULL`、`parse_error_records=0`**。Studio 在最终 wheel CLI 与打包 EXE 中均经真实 Chrome 验证：219 焊盘、invalid=0、14 standalone、4 POLYGON，没有页面脚本错误；打包 EXE 的 console error 与失败响应也为空。内部测试与逐项证据见[验收表](ACCEPTANCE.md)和[v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

## 当前版本与下载

> **主产品：EPRJ3 Doctor Studio v0.3.1 已作为 GitHub unsigned prerelease 发布。** 发布源码 `054d81464463d61e34c6f6137f83ca15762787b5`，annotated tag `v0.3.1` 对象 `c923aeae54c7f46369a682ec7fe10880239c2079`，GitHub Release 数字 ID `486897742`（`prerelease=true`、`draft=false`）。Windows 两 EXE 为未签名 `NotSigned`；这是**未签名预发行，不是正式稳定版、签名版或独立第三方认证**。旧 v0.3.0 及更早 tag、Release、附件与哈希保持冻结。

> **读表提示：** 下表是主产品 v0.3.1 Release 当时冻结的资产清单，其中 `.eext` 是当时随附、沿用的**旧扩展 v0.3.2**，只用于历史对账。**要安装扩展请看下方当前独立发行 v0.3.3；视频与本页首屏也统一以 v0.3.3 作为当前扩展版本。**

| v0.3.1 主产品 Release 当时冻结的资产（[GitHub Pre-release ID `486897742`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1)） | 用途 | 字节数 | SHA-256 |
|---|---|---:|---|
| [eprj3_doctor-0.3.1-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3_doctor-0.3.1-py3-none-any.whl) | Python 3.10+，任意平台 wheel（本次洁净构建） | 305,979 | `2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/EPRJ3-Doctor-Studio-Windows-x64.zip) | Windows x64 便携版（未签名，本次洁净构建） | 20,336,439 | `7b7150bc71a03ef7f16eb05b75328ca7609ce0caa48e0786159d419e8c6ef49a` |
| [eprj3-doctor-0.3.1-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor-0.3.1-source.zip) | 最终 annotated tag 的 `git archive` 源码包 | 17,299,013 | `a337d0547e2d6d53ea39e20af4fe857c009edf24d2be84623cb382bad025c1a4` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor_v0.3.2.eext) | **历史冻结的旧扩展**（v0.3.1 当时随附，仅对账用；不是当前扩展下载/安装入口） | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/SHA256SUMS.txt) | 前四项资产校验和 | 391 | `072d9c2e72280fd71c092c194d84660141997d424c4d3496843d773141f55f06` |

GitHub Release API 返回的字节数与 `sha256:` digest 已逐项和本地制品、`SHA256SUMS.txt` 以及重新下载的附件对账一致。`eprj3-doctor_v0.3.2.eext` 在 v0.3.0 Release 与 v0.3.1 中字节完全相同，只是为下载完整性复用；`extensions/` 在 v0.3.0..v0.3.1 无源码变化，不扩大为真实嘉立创 EDA 客户端复验或扩展上架。发布源 CI run `50134801752` 为 **completed/success，8/8 jobs 成功**；更早基线只加固 Chrome 测试启动器，不改产品运行时，完整发布记录与哈希集中在[版本状态页](docs/RELEASE_STATUS.md)和[v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

### 当前扩展发行：v0.3.3（点击这里安装，不是表格里的旧 v0.3.2）

最新已发布嘉立创 EDA 专业版扩展为 **v0.3.3**，是独立的 GitHub unsigned Pre-release [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（Release id `486935481`）；**主产品/Studio 仍为 v0.3.1**。实际附件 `eprj3-doctor_v0.3.3.eext` 为 **70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**。它修复了 M9/C10 两处判定差异，与当前 Python 核心 **33/33** 一致，并在真实嘉立创 EDA V4.1.123 中完成限定实机冒烟：导入并启用 v0.3.3，在已有原生工程上运行检查，面板显示12器件/0错误/0警告/12待核实与 `INCONCLUSIVE`，点击 C1 后面板、右侧属性与画布选中回读一致。

**当前扩展是这里的 v0.3.3**；上面主产品资产表里的 v0.3.2 只是 v0.3.1 Release 当时沿用并冻结的旧附件（修复前逻辑）。扩展是只读轻量检查层，不替代完整 Python 核心或官方 DRC。安装当前扩展、四张实机截图、公开重下载校验与逐项限制见[扩展说明](extensions/lceda/README.md)和[v0.3.3发布证据](extensions/lceda/docs/evidence-v0.3.3/README.md)。

## 当前验收与复现入口

- **当前验收表**：[ACCEPTANCE.md](ACCEPTANCE.md)。v0.3.1 的最终摘要：

| 检查 | v0.3.1 实际结果 |
|---|---|
| 完整 Python 离线回归 `scripts/verify.py --offline`（发布源 `054d814` 干净树，本地） | exit 0；discovered **1121** / passed **1115** / failed **0** / errors **0** / skipped **6**（未构建扩展、无本地扩展候选、符号链接环境等，SKIP 不计通过） |
| 隔离 wheel 兼容专项 | 244 tests：**242 passed / 0 failed / 0 errors / 2 skipped**；仅运行不依赖源码检出或外置校验器的适用专项，跳过项不计通过 |
| 真实 Chrome 回归（最终源码/启动器） | 新增几何/交互 **7/7**；既有 Studio **13/13**；v0.2.1 diff **8/8**，均 0 failed |
| RealPassKeyBand Studio 真实 Chrome | 最终 **wheel CLI** 与**解压后的打包 Studio EXE** 均为 **219** 焊盘、14 standalone、4 POLYGON（8 顶点，约 1.300 × 1.050 mm）；四个多边形与 BAT+ standalone 实际点击、检查器/提示全部正确 |
| 三案例（最终 wheel CLI 与打包 CLI） | `good-board` exit **0**；`dup-refdes` exit **1**（E002×2 + E005×1）；`typec-breath-led --strict` exit **1**（9×W001），非严格对照 exit **0**；均 FULL |
| Windows ZIP / 版本 / 签名 | `verify_build.py --zip` PASS：60 输入、1,222 包文件 SHA256 与 ZIP 一致；两 EXE `0.3.1.0` / `0.3.1` / **NotSigned / timestamped=false** |
| 发布源 GitHub Actions `CI` | run **`50134801752`**，commit `054d814…`，**completed/success，8/8 jobs 成功**（Ubuntu 3.10/3.11/3.12、Windows 3.11 的 release-verification，以及 extension、pypi-metadata、provenance-release、upstream-compatibility）；Windows 离线 1121 discovered / 1111 passed / 0 failed / 10 skipped，真实 Chrome 回归不在跳过清单中 |

- **复现入口**（仓库根目录；真实工程样本需自备，详见验收表）：

```powershell
# 完整 Python 离线回归（源码环境已按 pyproject.toml 安装）
.\.venv\Scripts\python.exe -X utf8 scripts\verify.py --offline

# 真实工程门禁；示例样本根目录可换为你自己的固定样本集
.\.venv\Scripts\python.exe -X utf8 scripts\verify_real_projects.py --samples-root D:\new\eprj3-doctor-real-samples

# 真实 Chrome 几何/交互与 Studio 回归
node tests\studio_geometry_chromium.mjs
node tests\studio_frontend_chromium.mjs
node tests\studio_v021_diff.mjs
```

- **演示视频（v0.3.1 占位，待维护者录制上传）**：当前没有 v0.3.1 成片，不用历史视频充当。录制后在此补公开链接，并带统一话题 `#嘉立创EDA AI生态热身赛`；建议主镜头：RealPassKeyBand 选中/放大四个多边形 → 三案例实际输出与退出码 → 异常分支与已知限制。社区传播、外部采用/盲测与真实用户反馈尚未开展。

## 诚实边界

- **已发布但仍是未签名预发行：** v0.3.1 已作为 unsigned prerelease 发布（源码 `054d814…`、tag 对象 `c923aea…`、Release `486897742`）；两 EXE 的 FileVersion 为 `0.3.1.0`、ProductVersion 为 `0.3.1`，Authenticode 均为 `NotSigned`、`timestamped=false`。发布源 CI run `50134801752` 已 **completed/success，8/8 jobs 成功**；这不是正式稳定版、签名版、独立第三方认证或全部验收完成。
- `coverage_status=FULL` 只表示输入记录被无损识别，**有限规则体检不等于完整官方 DRC/DFM、电气验证、仿真或打样签核**。曲线 `ARC/CARC/C` 多边形与未知新焊盘形状仍按 `UNSUPPORTED_NATIVE_VARIANT` fail-closed；规则、采购权威与引脚级网络覆盖有限，详见 [已知限制](docs/KNOWN_LIMITATIONS.md)。
- 主产品 v0.3.1 发布时未新验证扩展（`.eext` 仅复用同字节历史 v0.3.2 资产，非 v0.3.1 新构建或真实客户端验证）；其后独立的扩展 v0.3.3 已完成限定实机冒烟，见[发布证据](extensions/lceda/docs/evidence-v0.3.3/README.md)，不外推为全功能矩阵或主产品 v0.3.1 认证。本次未做独立干净 Windows 10/11 VM 端到端验收。模型兼容矩阵是作者加工后的历史诊断案例，不等同任何厂商官方认证，也不是当前重测——历史口径为 **6 家厂商、7 个模型、26 组运行（24 组共同基准 + 2 组额外模型补充）**。Project REAL 是内部研究展示、不可全量复现，正式最终 JSON 待产出。
- 旧版本 tag、Release 附件与 Git 历史保持不动；旧样例许可/隐私事项（如 v0.2.1 当时 11 个旧派生目录/265 个文件、历史 rc3 14 张 PNG 等）未撤回、不称已清偿。完整旧发布记录、哈希、provenance 与隐私说明已迁入 [历史归档](docs/history/README.md) 及 [证据入口](evidence/README.md)，不删除。
- 自动修复只属窄范围实验能力，不是“一键修好所有 PCB”；本项目的主线是可复核的确定性验收，不能把修复演示误解为全能自动改板。有限 DFM、真实板覆盖、采购权威与 Windows 签名/VM 限制见[已知限制](docs/KNOWN_LIMITATIONS.md)。

## 赛事话题与许可

本项目参加嘉立创「AI 驱动硬件开发工具生态热身赛」工具生态赛道：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem>。

**#嘉立创EDA AI生态热身赛**

自有代码采用 [MIT License](LICENSE)；第三方样例、扩展与商标遵循 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 及各自随附声明。更多版本、改动文件、真实板逐项证据与路径见 [ACCEPTANCE.md](ACCEPTANCE.md)、[v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)；历史版本见 [历史归档](docs/history/README.md)。

**让 AI 的每一次改板，都有可复核的验收依据。**
