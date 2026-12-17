# 工具选择指南：三个入口，按场景选择

#嘉立创EDA AI生态热身赛

> EPRJ3 Doctor Studio 提供三种体验入口：Windows 工作台与 Python CLI/MCP 使用完整确定性核心（离线解析 `.eprj3` → 声明式设计测试 → 语义 Diff → 基线信任校验）；EDA 原生扩展在编辑器内执行 TypeScript 轻量检查子集。本页帮你 30 秒选对入口。
> **状态：** **v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`；两 EXE 实测 `NotSigned`，签名非目标），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.1 公开发行说明](../../RELEASE_NOTES.md)。本页操作说明保留 CC1 历史口径，不是 v0.2.1 完整新指南。历史 **v0.2.0** 已作为 unsigned Pre-release 发布（提交 `caa6932…`、annotated tag `v0.2.0`、Release id486568183，资产/哈希见状态页历史资产与 [Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0)）；当时 Windows ZIP 洁净重建、两 EXE 版本资源0.2.0.0/0.2.0 但 NotSigned；扩展 v0.3.2 已发布并在 v0.2.1 Release 复用同一资产（附件 digest `f0fa…1c38`；历史本地重建字节 `4c6a…d49bc` 非上传资产），真实 EDA 客户端未复验。旧 `competition-rc1` 附件只属历史，Release 正文已加替代/缺陷声明且旧 tag/附件未动。仍未做独立干净 Windows VM 最终验收、v0.2.0/v0.2.1 模型与 REAL 最终验收、FIX40 视频简介未改，历史旗舰 PNG 未清偿；v0.2.1 已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但仍存 11 个旧 easyeda 派生 fixture 目录、265 个文件且无 NOTICE，残余许可风险发布后未清偿，不称全部/独立验收完成。v0.2.1 不沿用旧兼容声明。

## 一张表选入口

| 维度 | Windows x64 便携版 | 嘉立创 EDA 原生扩展 | Python CLI / MCP / CI |
|---|---|---|---|
| 适合谁 | 不想装 Python 的硬件工程师、评委快速体验 | 正在用嘉立创 EDA 专业版画板的人 | AI Agent 开发者、CI/CD、脚本自动化 |
| 安装成本 | 下载 → 解压 → 双击（免安装） | 客户端「扩展管理器 → 导入 .eext」 | wheel 离线安装，或源码 `pip install .`（需要构建依赖） |
| 运行位置 | 独立桌面窗口（WebView2，自动回退 Edge/浏览器） | EDA 客户端内（面板 + 原生画布定位） | 终端 / 浏览器 Studio / MCP 宿主 |
| 数据来源 | 磁盘 `.eprj3` 工程（原始只读） | 客户端当前打开的工程（官方扩展 API 读取） | 磁盘 `.eprj3` 工程 |
| 设计测试（18 断言） | ✔ 完整内核 | ✘ 扩展侧为裁剪检查（见下） | ✔ 完整内核 |
| 双画布语义 Diff | ✔ | ✘（定位问题器件到原生画布） | ✔（Studio） |
| 运行是否需要联网 | 否 | 基础检查否（物料用包内冻结快照） | 否；**clone/源码构建依赖除外**，可选 AI 解读需要网络/服务 |
| 需要 EDA 客户端 | 否 | 是（专业版桌面客户端，实测 V4.1.123） | 否 |
| 发布状态 | CC1 已验收，随 [`competition-rc1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) Pre-release 提供；[下载](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip)、[构建说明](../windows/BUILD.md) | v0.3.1 功能冻结并已验收，随同一 Release 提供；[下载](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor_v0.3.1.eext)、[扩展文档](../extension/README.md) | CC1 源码已随 [`competition-rc1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) 公开，wheel 可离线安装；CLI/MCP/Studio 可从源码或 wheel 使用 |

## 按场景推荐

- **「我只想 3 分钟看看这东西能干嘛」** → 首选下载解压 [Windows 便携版](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip) 直接打开内置案例；也可按 README/QUICKSTART 在源码根先执行 `.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo`，再显式执行 `.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json`；不依赖全局 CLI。评委走[三分钟指南](../judges/JUDGES_3MIN.md)。
- **「我在嘉立创 EDA 里画板，想顺手查一下采购物料/位号」** → 原生扩展：高级 → EPRJ3 Doctor → 检查当前 PCB / 物料一致性；点问题直接定位器件（只读，不改工程）。
- **「AI 帮我改完板，我要独立验收」** → CLI `test` / `regression` + 基线；或 MCP `run_design_tests` / `compare_designs` 接进 Agent 工作流。
- **「我要把验收挂进 CI，每次改板自动跑」** → CLI 退出码 + `--expect-sha256` 独立锚定基线；见[快速开始 §5](../quickstart/QUICKSTART.md)。
- **「我要看修改前后到底差在哪」** → Studio 双画布 + 差异叠加（CLI `studio --compare`，或便携版「比较两个版本」）。

## 能力边界差异（重要，不夸大）

- **扩展 ≠ 完整内核**：扩展 v0.3.1 在客户端内运行裁剪检查（PCB 位号 / 封装非空 / BOM C 号 / 物料身份），**不覆盖** E001 原理图悬空、E006 铜边间距、W001 丝印压焊盘、W003 板框、E005 跨文档位号一致；面板显式披露「4 项已运行 / 5 项未覆盖」。完整 18 断言设计测试与语义 Diff 在 CLI/便携版内核。
- **扩展物料权威范围**：仅冻结快照内 3 条贴片电阻（C23186 / C23189 / C25804）；其余 C 号「待核实」，不猜测电气参数。**一致 ≠ 已核实**。
- **便携版与扩展的完整端到端联动尚未提供**：正式扩展 v0.3.1 未内置伴随服务联动，`companion/` 仅为独立原型（14/14 为原型自测），不代表已有正式联动能力。
- **三个入口都不替代投板前完整官方 DRC**；都不保证完整电气正确性；都只支持已验证的专业版 V3 文件夹工程。

## 如何获取

| 入口 | 当前获取方式 |
|---|---|
| CLI / Studio / MCP | 推荐下载 [`competition-rc1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) 的 wheel 离线安装，或用公开源码 `pip install .`；三案例脚本来自公开源码 ZIP |
| Windows 便携版 | 直接下载 [Windows x64 ZIP](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip) 解压运行；开发者可按 [Windows 构建文档](../windows/BUILD.md) 本地构建 |
| EDA 扩展 | 下载 [eprj3-doctor_v0.3.1.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor_v0.3.1.eext) 后在客户端导入；也可按 [扩展文档](../extension/README.md) 从源码构建 |

> 所有校验值以 [Release 附件页](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)及 `SHA256SUMS.txt` 为准。扩展广场是否上架以平台实际页面为准。
