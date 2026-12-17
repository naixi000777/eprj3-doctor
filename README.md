# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试：把设计要求写成可执行规格，对嘉立创 EDA 专业版 `.eprj3` 工程做**确定性体检、声明式测试、基线与改版回归**，用 PASS / FAIL / INCONCLUSIVE 和可定位证据说话，不靠模型自述。

[当前验收表](ACCEPTANCE.md) · [v0.3.1 补丁说明](docs/release/V0.3.1_RELEASE_NOTES.md) · [历史发布与合规归档](docs/history/README.md) · [赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)

> **当前版本：v0.3.1 Studio 原生焊盘补丁（未签名预发行候选）。** 本地修复、真实 Chrome 验证与完整回归已完成；**尚未推送、创建 tag/Release、上传 wheel/EXE 或对外发布**。下文 v0.3.1 下载链接是维护者确认发布后生效的规范地址；v0.3.0 及更早 tag、Release、附件保持不变。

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

Linux/macOS 将 `.\.venv\Scripts\python.exe` / `eprj3-doctor.exe` 换成 `.venv/bin/python` / `.venv/bin/eprj3-doctor`。

| v0.3.1 发布资产（待确认发布；上传后以下地址生效） | 地址 |
|---|---|
| [Release v0.3.1](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.3.1) | 说明、校验和与人工复核入口 |
| [eprj3_doctor-0.3.1-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3_doctor-0.3.1-py3-none-any.whl) | Python 3.10+，任意平台 wheel |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/EPRJ3-Doctor-Studio-Windows-x64.zip) | Windows x64 便携版（未签名 `unsigned prerelease`） |

本地阶段不预填未上传资产的字节数或 SHA256；最终发布以 Release 附件与 `SHA256SUMS.txt` 为准。

## 三个可直接运行的案例

以下命令在克隆仓库根目录、完成上面的安装后，于 PowerShell 直接执行；预期输出和退出码来自 v0.3.1 当前源码的实跑记录。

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

本轮在 v0.3.1 工作树复跑真实工程门禁：**11/11 PASS、全部 `coverage=FULL`、`parse_error_records=0`**，RealPassKeyBand 为 219 焊盘 / 12216 记录 / 175 error / 63 warning，后端计数与 v0.3.0 冻结预期一致。

![v0.3.1 放大后的 SW1/SW2 四个 L 形 POLYGON 焊盘，顶部与右侧有真实铜面，凹口不填铜；右侧检查器与悬停提示显示真实外接框](docs/assets/studio-v031-polygon-detail.png)

| RealPassKeyBand Studio 实测 | v0.3.0 | v0.3.1 |
|---|---:|---:|
| 后端 state / 工程树焊盘 | 219 / 219 | 219 / 219 |
| 画布 `#pane-before-sub` | 50 器件 · **205** 焊盘 · 734 走线 | 50 器件 · **219** 焊盘 · 734 走线 |
| 显示的 standalone 独立焊盘 | 0（被过滤） | **14** |
| 4 个 POLYGON（SW1:3、SW1:4、SW2:3、SW2:4） | 约 1 px 小点，bbox 退化 | 8 顶点 L 形轮廓，外接框约 1.300 × 1.050 mm，逐一点击选中并显示正确属性 |

**新增回归（少而准）：** `tests\studio_geometry_chromium.mjs` 用自包含的双板合成 fixture，在真实 Chrome/CDP 中断言场景计数、standalone 板作用域、线性/CIRCLE/凹口像素轮廓、bbox、命中/选中/悬停/检查器、缩放平移，以及零 `pageerror`/零控制台错误；`tests\test_fix_studio_frontend.py` 已将其纳入 Python 测试发现。真实 RealPassKeyBand 另用真实 Chrome 加验：4 个多边形逐一点击成功，无 JS `pageerror`，控制台仅保留 v0.3.0 已存在的单条静态资源 404 噪声（无新增错误）。截图与原始结果见 [验收表](ACCEPTANCE.md) 和 [v0.3.1 补丁说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

**诚实边界（集中保留）：**

- 本补丁是**本地预发行候选**：源码版本为 0.3.1，但尚未 commit/push、打 `v0.3.1` tag、创建 Release、上传 wheel/EXE 或运行该补丁的远端 CI；截图来自当前工作树的真实 Chrome，不是已发布资产或独立第三方认证。
- `coverage_status=FULL` 只表示输入记录被无损识别，**有限规则体检不等于完整官方 DRC/DFM、电气验证、仿真或打样签核**。曲线 `ARC/CARC/C` 多边形与未知新焊盘形状仍按 `UNSUPPORTED_NATIVE_VARIANT` fail-closed；规则、采购权威与引脚级网络覆盖有限，详见 [已知限制](docs/KNOWN_LIMITATIONS.md)。
- v0.3.1 未构建最终签名发行资产（沿用 `unsigned prerelease`、`NotSigned` 定位）；真实嘉立创 EDA 客户端扩展未复验；模型兼容矩阵是作者加工后的历史诊断案例，不等同任何厂商官方认证，也不是当前重测——历史口径为 6 家厂商、7 个模型、26 组运行（24 组共同基准 + 2 组额外模型补充）。Project REAL 是内部研究展示、不可全量复现，正式最终 JSON 待产出。
- 旧版本 tag、Release 附件与 Git 历史保持不动；旧样例许可/隐私事项（如 v0.2.1 当时 11 个旧派生目录/265 个文件、历史 rc3 14 张 PNG 等）未撤回、不称已清偿。完整旧发布记录、哈希、provenance 与隐私说明已迁入 [历史归档](docs/history/README.md) 及 [证据入口](evidence/README.md)，不删除。

## 视频、当前验收表与复现入口

- **演示视频（v0.3.1 占位，待维护者录制上传）**：当前没有 v0.3.1 视频，不用历史视频充当。录制后在此补链接，并带统一话题 `#嘉立创EDA AI生态热身赛`；建议主镜头：RealPassKeyBand 选中/放大四个多边形 → 断网/无 Key 复跑 → 异常分支与已知限制。
- **当前验收表**：[ACCEPTANCE.md](ACCEPTANCE.md)。本次 v0.3.1 本地结果摘要：

| 检查 | v0.3.1 实际结果 |
|---|---|
| 完整 Python 离线回归 `scripts/verify.py --offline` | discovered **1121** / passed **1114** / failed **0** / errors **0** / skipped **7**（环境/未构建扩展，不计通过） |
| 新增 POLYGON + standalone 真实 Chrome 回归 | **7/7** 通过，0 JS `pageerror` / 0 控制台错误 |
| 既有 Studio Chrome 回归 | 原套件 **13/13**、v0.2.1 diff **8/8** 通过 |
| RealPassKeyBand 真实 Chrome | state/工程树/画布 **219** 焊盘；14 standalone 恢复；4 个多边形均命中/选中；`pageerror=0`；仅 1 条既有静态 404 噪声 |

- **复现入口**（仓库根目录）：

```powershell
# 完整 Python 离线回归
.\.venv\Scripts\python.exe -X utf8 scripts\verify.py --offline

# 新增的真实 Chrome 几何/交互回归（自包含合成双板 fixture）
node tests\studio_geometry_chromium.mjs

# 原有 Studio 真实 Chrome 回归
node tests\studio_frontend_chromium.mjs
node tests\studio_v021_diff.mjs
```

更多版本、改动文件、真实板逐项证据与待办见 [ACCEPTANCE.md](ACCEPTANCE.md)、[v0.3.1 补丁说明](docs/release/V0.3.1_RELEASE_NOTES.md)；历史版本见 [历史归档](docs/history/README.md)。

## 赛事话题与许可

本项目参加嘉立创「AI 驱动硬件开发工具生态热身赛」工具生态赛道：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem>。

**#嘉立创EDA AI生态热身赛**

自有代码采用 [MIT License](LICENSE)；第三方样例、扩展与商标遵循 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 及各自随附声明。

**让 AI 的每一次改板，都有可复核的验收依据。**
