# 工具选择指南：三个入口，同一内核

#嘉立创EDA AI生态热身赛

> EPRJ3 Doctor Studio 提供三种体验入口，共用同一套确定性验收内核（离线解析 `.eprj3` → 声明式设计测试 → 语义 Diff → 基线信任校验）。本页帮你 30 秒选对入口。
> 版本状态：第二轮发行整改候选 `competition-candidate-1`（独立技术总监建议公开预发行标签 `competition-rc1`，YG 未最终决定）已通过独立技术验收，**尚未发布**；公开历史基线仍是 RC3。便携版与扩展在公开发行后从 GitHub Releases 获取，当前提供从源码构建/安装说明。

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
| 发布状态 | 候选包已构建并通过独立验收（74 项本机回归 0 失败），**尚未发布**；[本地构建](../windows/BUILD.md) | v0.3.1 功能冻结，候选包已核验，**尚未发布**；[扩展文档](../extension/README.md) | **RC3 已公开**（[Release rc3](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3)）；当前候选可从源码使用 |

## 按场景推荐

- **「我只想 3 分钟看看这东西能干嘛」** → 便携版（发布后）或按 README/QUICKSTART 在源码根先执行 `.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo`，再显式执行 `.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json`；不依赖全局 CLI。评委走[三分钟指南](../judges/JUDGES_3MIN.md)。
- **「我在嘉立创 EDA 里画板，想顺手查一下采购物料/位号」** → 原生扩展：高级 → EPRJ3 Doctor → 检查当前 PCB / 物料一致性；点问题直接定位器件（只读，不改工程）。
- **「AI 帮我改完板，我要独立验收」** → CLI `test` / `regression` + 基线；或 MCP `run_design_tests` / `compare_designs` 接进 Agent 工作流。
- **「我要把验收挂进 CI，每次改板自动跑」** → CLI 退出码 + `--expect-sha256` 独立锚定基线；见[快速开始 §5](../quickstart/QUICKSTART.md)。
- **「我要看修改前后到底差在哪」** → Studio 双画布 + 差异叠加（CLI `studio --compare`，或便携版「比较两个版本」）。

## 能力边界差异（重要，不夸大）

- **扩展 ≠ 完整内核**：扩展 v0.3.1 在客户端内运行裁剪检查（PCB 位号 / 封装非空 / BOM C 号 / 物料身份），**不覆盖** E001 原理图悬空、E006 铜边间距、W001 丝印压焊盘、W003 板框、E005 跨文档位号一致；面板显式披露「4 项已运行 / 5 项未覆盖」。完整 18 断言设计测试与语义 Diff 在 CLI/便携版内核。
- **扩展物料权威范围**：仅冻结快照内 3 条贴片电阻（C23186 / C23189 / C25804）；其余 C 号「待核实」，不猜测电气参数。**一致 ≠ 已核实**。
- **便携版与扩展的完整端到端联动尚未发布**：扩展伴随服务目前仅为独立原型自测（14/14），不代表与便携版已正式联动。
- **三个入口都不替代投板前完整官方 DRC**；都不保证完整电气正确性；都只支持已验证的专业版 V3 文件夹工程。

## 发布前如何获取

| 入口 | 当前获取方式 |
|---|---|
| CLI / Studio / MCP | `git clone` + `pip install .`；或 [RC3 Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3) 源码 |
| Windows 便携版 | 本地构建：`packaging/windows/build.ps1`（隔离 venv，固定依赖版本）；产物 onedir + ZIP + SHA256SUMS。详见 [Windows 构建文档](../windows/BUILD.md) |
| EDA 扩展 | 本地构建：`extensions/lceda/` 下 `npm install && npm run build`（Node ≥ 20.17.0）→ `build/dist/eprj3-doctor_v0.3.1.eext` → 客户端导入。详见 [扩展文档](../extension/README.md) |

> 正式 Release 附件与下载链接由维护者发布后补充；发布前本页不提供任何虚构下载地址。
