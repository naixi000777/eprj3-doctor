# EPRJ3 Doctor · 工程体检与验收 —— 嘉立创 EDA 专业版原生扩展

> 第三方开源工具（MIT），**不是嘉立创官方产品**。
> #嘉立创EDA AI生态热身赛 · 工具生态赛道

## 功能演示

![EPRJ3 Doctor 扩展功能演示动图](./images/demo-flow.gif)

### 1. 导入离线 Doctor JSON 报告，识别 E008 回归与告警
![导入离线报告识别回归](./images/demo-import-regression.png)

### 2. 点击问题项，一键缩放并选中 PCB 目标器件
![点击问题项定位器件 J1](./images/demo-locate-j1.png)

### 3. 坐标定位与状态回读确认
![坐标定位与状态回读](./images/demo-locate-coord.png)

## 核心能力与使用步骤

1. **工程体检（只读）**：在面板中点击「开始体检」，读取当前打开工程的器件与属性，执行确定性轻量检查（物料身份一致性、制造商型号空白、容值/阻值/感值量纲等）。
2. **导入离线报告**：点击「导入离线报告 (JSON)」，直接加载由 Python CLI（`eprj3-doctor check/test/regression -f json`）生成的 `eprj3-doctor.design-test-result/v1` 报告。
3. **画布一键定位**：点击报告或体检结果中的任意问题项，自动缩放至目标器件（如 `J1`）或坐标位置并绘制红圈指示标记，支持一键清除标记；所有操作均为纯视图操作，不修改工程设计。

## 当前发布与版本记录

- **扩展广场已正式上架（v0.4.1）**：前往 [嘉立创 EDA 扩展广场（EPRJ3 Doctor v0.4.1）](https://jlc-ext.com/item/naixi000777/eprj3-doctor) 或在专业版扩展管理器中直接搜索安装。
- **源码与 Release**：`package.json`、`extension.json`、`package-lock.json` 根版本均为 **0.4.1**，**当前配套主产品 `v1.1.1` 正式版**（随 `v1.1.1` GitHub Release 提供 `eprj3-doctor_v0.4.1.eext` 离线包，兼容 `eprj3-doctor.design-test-result/v1` 与 `eprj3-doctor.ext-bridge/v1`）；历史 GitHub Release 归档为 `lceda-v0.3.5`（附件 `eprj3-doctor_v0.3.5.eext` `77,150 B` / SHA-256 `81aefb976608dc3311806ea305ace025146218db2080dd8e92f31768e4cb3804`）。v0.4.1 升级 Monochrome Precision 双主题面板（浅色 Porcelain / 深色 Obsidian，840px 单行顶栏，浅色 `--info-fg` 对比度提至 WCAG AA `#075985`）；v0.4.0 新增「直连本地引擎」面板（`eprj3-doctor bridge --demo` / `eprj3-doctor bridge <工程目录>`，仅限 `127.0.0.1`/`localhost` 只读令牌鉴权，支持一键同步 13 规则体检、声明式回归与双视图切换；仍保留免权限「导入离线报告 (JSON)」路径）。v0.3.5 新增「导入离线报告 (JSON)」+ 画布双路径定位桥接与 V4.1.123 缩放视野校准；v0.3.6 补充扩展广场演示动图与实机截图；v0.3.7 将 `images/banner.jpg` 调整为纯浅色背景以适配扩展广场标题显示（运行时功能与 v0.3.5 一致）。实机证据与附件哈希见[扩展 v0.3.5 证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.5/README.md)。
- **历史 v0.3.4 附件**：随主产品 v0.4.0 重打包（保留 v0.3.3 运行时），证据见[扩展 v0.3.4 证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.4/README.md)。
- **v0.3.3 历史附件**：发行入口 [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（Release id `486935481`，annotated tag 对象 `8d21e9e9…` → 发布源 `a3ae0494…`）。附件 `eprj3-doctor_v0.3.3.eext`：70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`，保持原字节。
- **v0.3.2 历史附件**：`eprj3-doctor_v0.3.2.eext`（69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）保持原字节，不含 v0.3.3 的 M9/C10 修复。

## 可复核验证

| 检查对象 | 已验证内容 | 证据 |
|---|---|---|
| v0.3.5 已发布附件 `81ae…3804` | 构建 exit 0、回归 **27/27**、菜单 **26/26**、Chrome iframe **21/21**（含真实 `design-test-result/v1` 与损坏 JSON）、变异 **4/4**、关键 lint 0 errors；真实 EDA V4.1.123 导入启用、读取离线 JSON 报告、`J1` 选中回读、`E004` 坐标缩放与清除标记核验 | [v0.3.5 实机证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.5/README.md) |
| v0.3.4 重建附件 `d64c…8f1886` | 重跑构建、27 项回归、TS/Python 核心 **33/33**、菜单 **26/26**、Chrome iframe **18/18**、变异 **4/4**、关键 lint exit 0（实机限定冒烟沿用 v0.3.3 原包） | [v0.3.4 重建证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.4/README.md) |
| v0.3.3 已发布附件 `f72d…` | 公开重下载哈希一致；TS/Python 核心 **33/33**、回归 **27/27**、菜单 **26/26**、Chrome iframe **18/18**、变异 **4/4**、关键 lint exit 0；真实 EDA V4.1.123 完成安装/启用/原生工程检查与 C1 定位回读 | [v0.3.3 发布证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.3/README.md) |
| v0.3.2 冻结附件 `f0fa…` | 菜单 26/26、Chrome iframe 18/18、继承回归 22/22、变异 4/4；相对当前 Python 核心为 **31/33**（M9、C10 不一致属于该旧二进制） | [v0.3.2 已发布包证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.2/README.md) |

**v0.3.3 引入并由后续版本保留的两处修复：**
- **M9**：制造商型号仅按当前 Python 语义做首尾空白 `trim` 后精确比较；全空白仍为缺失，内部空白、大小写和任意型号仍不模糊匹配。
- **C10**：电气量词 ohms/ohm、farads/farad、henries/henry 先赋物理量纲再剥离；同时忽略电气表达式的空白，大小写规则保持与当前 Python 一致。因此 `"10 henries"` 与 `"10H"` 都为电感 10H 并判 equal。

## v0.3.2 相对 v0.3.1 的历史改动

统一菜单/iframe 报告交接、缺采购身份不显示绿色通过、空选中/换板失败不冒充成功、多板读取就绪与 UUID/位号回读、覆盖仅轻量子集、内嵌 Apache-2.0 原文及声明。详见[根 CHANGELOG](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/CHANGELOG.md)。

## 安装、构建与测试

- **从嘉立创 EDA 扩展广场一键安装（推荐）**：访问 [扩展广场详情页](https://jlc-ext.com/item/naixi000777/eprj3-doctor) 或在专业版扩展管理器中搜索安装 `v0.4.1`。
- **从发布附件安装**：从主 Release [`v1.1.1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v1.1.1) 下载 `eprj3-doctor_v0.4.1.eext`（1,257,439 B，SHA-256 `7dd56d0ddc6c543b3056aaa49236631f9ad508dac2a6ea48de1ab4b95a48ac61`）；历史归档见 Release [`lceda-v0.3.5`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.5)（`eprj3-doctor_v0.3.5.eext`，77,150 B，SHA-256 见 [v0.3.5 实机证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.5/README.md)）。客户端路径：`高级(A) → 扩展管理器(E) → 导入`，选择下载的 `.eext`。
- **从源码构建**：在 `extensions/lceda` 中执行 `npm ci`、`npm run build`，生成 `build/dist/eprj3-doctor_v0.4.1.eext`（要求 Node.js ≥ 20.17；重建 ZIP 时间戳会影响整体哈希，公开附件身份以 Release 实际下载物为准）。
- **自动测试：**

```powershell
node tests\run_regression.mjs          # 27/27（保留 v0.3.3 语义守卫）
node tests\run_fix_regression.mjs      # 26/26
node tests\browser_fix_regression.mjs  # 21/21，需本机 Chrome
node tests\mutation_check.mjs          # 4/4
python tests\compare.py                # 33/33，exit 0
```

历史 v0.3.1 真实客户端材料见[历史证据索引](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/final/extension/evidence/INDEX.md)，仅作历史参考。

## 适用范围与验证边界

- **轻量只读检查层**：扩展在编辑器内提供位号缺失/板内重复、封装信息、BOM C 号缺失、三种冻结快照电阻的采购身份提示、导入离线 Doctor JSON 报告及画布视图定位。它不修改设计；完整规则、E007/E008、18 种声明式断言与基线信任锚由 Python 核心提供，不替代官方 DRC、仿真或打样认证。
- **验证范围**：实机验证基于本机 Windows 嘉立创 EDA 专业版 V4.1.123；自动菜单、Chrome iframe 和变异回归使用受控适配器，不代表全版本/多板矩阵或代码签名认证。扩展 `v0.4.1` 已正式上架 [嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)。详见 [COMPATIBILITY.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/COMPATIBILITY.md)、[KNOWN_LIMITATIONS.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/KNOWN_LIMITATIONS.md)。

自研扩展 MIT；模板许可及第三方来源见 [THIRD_PARTY_NOTICES.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/THIRD_PARTY_NOTICES.md)（包内同名字段随归档提供）与包内 `LICENSES/Apache-2.0.txt`。
