# 评委三分钟体验指南

#嘉立创EDA AI生态热身赛

> 面向时间有限的评委：30 秒理解 → 3 分钟动手（或免安装看证据）→ 知道该核对什么。
> **当前状态（2026-12-17）：** `competition-candidate-1`（CC1）已通过独立技术验收，并作为 GitHub Pre-release **`competition-rc1`** 发布（产品提交 `6e9be39155794273e3c28d58944543b904e54903`）。正式主视频 V2.1 已在 [B 站](https://www.bilibili.com/video/BV1BFmozxEVS/) 公开；CC1 模型兼容性实测见[公开矩阵](../../cc1-matrix/README.md)（7 家参测、6 家完整通过）。历史 [Release rc3](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3) 仅为旧版基线。

## 30 秒理解

**AI 帮你改板，Doctor 帮你验板。** AI 改完电路板即使常规体检无新增告警，仍可能违反工程师原有设计约束（连接器挪位、换料不同步、删器件冒充修复）。EPRJ3 Doctor 把设计要求写成**声明式测试**（18 种断言），用**确定性算法**对真实 `.eprj3` 工程独立验收——**模型自述不是通过依据，核心无需大模型**。让 PCB 像软件一样拥有自动化测试。

## 3 分钟动手（有 Python 3.10+，无需 EDA / 无需 API Key）

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

> `git clone` 需要网络；`pip install .` 需要构建依赖 `setuptools>=68.0`，离线新 venv 缺少它时会失败。已有 wheel 时用 `.\.venv\Scripts\python.exe -m pip install --no-index --no-deps .\eprj3_doctor-0.1.0-py3-none-any.whl` 离线安装；**wheel 本身不含示例脚本，需解压公开源码 ZIP 取得 `scripts/`**。以下命令如未激活 venv，始终使用 `.\.venv\Scripts\eprj3-doctor.exe` / `.\.venv\Scripts\python.exe`（或 Linux/macOS 的 `.venv/bin/...`），不要依赖全局旧包。

浏览器打开 `http://127.0.0.1:8765` 后：

1. 点「运行测试」→ 整体 **FAIL**；
2. 点 **T001 失败** → 画布自动聚焦 J1：基线幽灵 + 位移箭头 + 红横幅「1.200mm / 允许 0.050mm / 达到允许值的 24 倍」；
3. 注意 **T002 `no_new_findings` PASS**——常规体检无新增错误，但设计约束被违反。**这就是核心论点。**
4. 命令行复核：`.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json` → 退出码 **1**。

加 30 秒看假修复拦截：`.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-deleted --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json` → 退出码 **1**（删 R4 被拦）。完整三案例（含 R1 采购三方冲突、基线篡改 ERROR 阻断）见[快速开始](../quickstart/QUICKSTART.md)。

## 免安装路径（无 Python / 时间更紧）

- **看真实 HTML 验收报告**：[`docs/rc3/evidence/design-test-report.html`](../../rc3/evidence/design-test-report.html)（CLI 导出单文件报告，浏览器直接打开）。
- **看真实工程研究离线交互报告**：[`docs/project-real/experiment-report.html`](../../project-real/experiment-report.html)（冻结 HTML，经 Edge headless 真实交互校验通过；十次运行五层证据分层呈现）。
- **看真实运行截图**（CDP 真实 Chrome，0 控制台错误）：[`docs/rc3/evidence/`](../../rc3/evidence/README.md)——主链路 / 三态 / 假修复 / 跨文档物料面板 / 大型工程性能数据。**四层工程布局截图因上游许可不明确已从第二轮公开候选移除。**
- **看真实工程研究**：[Project REAL 评委简明说明](../../project-real/README.md)——3 块真实开源板、10 次 AI 交付、官方客户端回读；最有力发现：BOM 全对但官方网表 PARTTYPE 仍旧型号。
- 便携版免安装双击体验：[从 competition-rc1 下载 Windows x64 ZIP](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip)，解压后直接运行内置三案例；构建方法见 [Windows 构建说明](../windows/BUILD.md)。

## 该核对什么（评分点 → 证据）

| 评分关注 | 去哪核对 |
|---|---|
| 真问题、真证据 | [Project REAL](../../project-real/README.md)：85 断言 65-15-5、十次严格均 FAIL、T03/T06 的修改 AI 均已主动披露旧绑定、官方回读确认；局部绑定修复不等于整份工程严格验收 PASS |
| 可复现 | `.\.venv\Scripts\python.exe scripts\verify.py --offline`（无 EDA/无 Key）；独立验收 686 项：685 通过 / 1 平台跳过 / 0 失败；净室 wheel 仓外安装与 CLI 通过 |
| 工具生态接入 | MCP 13 工具（Claude Code/DSH）；CLI 退出码接 CI；扩展在嘉立创 EDA 客户端内运行（V4.1.123 实测） |
| 诚实披露 | [已知局限](../../../README.md#已知局限)：不替代官方完整 DRC、采购权威仅 3 条电阻快照、模型矩阵只覆盖给定报告的诊断任务、工具自身误报逐项记录 |
| 连续开发 | 公开提交链 RC1→RC2→RC3→win1–5→扩展 v0.3.1→REAL→整合候选 |

## 不要混淆的口径

1. **1.2mm（便携版最小演示，24 倍）≠ 2.0mm（历史真实四层工程受控改版，40 倍）**——两套板卡/数据；四层工程布局截图已从第二轮公开候选中移除。
2. **CC1 正式模型矩阵**为 7 家参测、6 家四任务完整通过（DeepSeek、智谱、OpenAI、Google、Anthropic、Moonshot AI）；MiniMax 3/4，M2 对象 ID 错误保留为失败反例。它只说明固定报告解读任务的兼容性，不代表通用准确率或官方认证；历史 RC2（26 组）与 RC3（12 组）不计入 CC1，详见 [CC1 实测矩阵](../../cc1-matrix/README.md)。
3. **机器整体 FAIL ≠ 综合裁决**；AI 主动披露残留 ≠ 隐瞒；TD-007 人工反例单列，不计入六个自然 AI 实验。
4. **核心已合入且已通过独立验收**：643 项核心测试体系、v2 基线 `full_sha256` 外部信任锚；当前候选总体验收 686 项（685 通过 / 1 平台跳过 / 0 失败 / 0 错误）。REAL 新核心对照首轮 75P/8F/2I、十次 8FAIL+2INC，**仅 1 条真实采购漏报修复**，多数任务整体仍 FAIL/INCONCLUSIVE（正确结论优先，不追求全绿）。537 项是 RC3 历史结果，不冒充最终。
5. **v2 基线迁移未决是预期行为**：旧基线/旧规格采购锁定可能 INCONCLUSIVE（`baseline_migration_required`/`baseline_full_anchor_required`），需重建基线或补 `full_sha256`——不是 bug。

反馈与提问：[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)。完整入口见[根 README](../../../README.md)。
