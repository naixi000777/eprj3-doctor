# 工具选择指南：三个入口，按场景选择

#嘉立创EDA AI生态热身赛

> EPRJ3 Doctor Studio 提供三种体验入口：Windows 工作台与 Python CLI/MCP 使用完整确定性核心（离线解析 `.eprj3` → 声明式设计测试 → 语义 Diff → 基线信任校验）；EDA 原生扩展在编辑器内执行 TypeScript 轻量检查子集。本页帮你 30 秒选对入口。
> **状态：** 当前源码为 **v0.2.2 代码/合规整改候选（unsigned prerelease 草案，尚未发布）**：静态版本 0.2.2，无 v0.2.2 tag/Release/最终资产/最终全量或 CI 结论，待 lead 收尾回填；见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.2 整改与候选说明](../../RELEASE_NOTES.md)。本页操作说明保留 CC1 历史口径，不是 v0.2.2 完整新指南。最近已发布为历史 **v0.2.1** unsigned prerelease（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id486652121；历史 1001/999/2 skip、Windows/wheel/EXE 8/8 与 tests-only `a4dee41` 后托管 CI 等仅属 v0.2.1，见 [v0.2.1 历史公开发行说明](../../release/V0.2.1_RELEASE_NOTES.md)）。旧 `competition-rc1` 附件只属历史，正文已加替代/缺陷声明且旧 tag/附件未动。v0.2.2 当前树许可台账/门禁 `--all-tree` 实测 1116 扫描/unresolved=0、12 MIT approved roots、5 first-party（旧 292 旧文件/52 闭环副本不再保留当前树）；隐私 7/7 撤回、238 清单/27 archive 文件；旧 v0.2.1 旧样例/raw/历史旗舰 PNG 等未撤回、不称旧历史清偿。模型全版本未重测、REAL 最终 JSON 待产出、真实客户端/干净 VM 等未完成、FIX40 未改；不称 v0.2.2 已发布或全部/独立验收完成。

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
