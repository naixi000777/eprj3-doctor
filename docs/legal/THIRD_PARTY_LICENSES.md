# 第三方许可、来源与再分发审计

> **范围与状态说明：** 本页审计对象为 CC1（`competition-candidate-1`）的候选源码与冻结产物。该候选已通过独立验收，并作为 GitHub Pre-release `competition-rc1` 公开发布；相关许可审计包与扩展许可伴随包已随 Release 提供。当前状态见根 [README](../../README.md)。

> 审计对象：`competition-candidate-1` 的源码树、公开文档/截图、四个冻结发行附件及 Project REAL 证据展示包（首轮审计时点为第二轮发行整改）。
> 审计日期：2026-12-17。依据：各上游仓库中的 LICENSE/NOTICE、固定 revision、本地冻结证据、Windows 包内 `THIRD_PARTY_NOTICES.txt` 与扩展包内容。  
> 本文件是工程性许可审计，不是法律意见。无法确认的事项逐项标出，不把不确定判断写成确定结论。

## 1. 结论摘要

| 类别 | 结论 | 需要保留的做法 |
|---|---|---|
| 项目自有代码与文档 | MIT，可公开 | 保留根 `LICENSE` 与版权声明 |
| `typec-breath-led` 演示 fixture | MIT，可再分发 | 保留 `tests/fixtures/typec-breath-led/NOTICE.md` 全文与版权 |
| easyeda 官方示例 fixture（`eprj3-example` 及其派生） | MIT（easyeda-format-skill 仓库），可再分发 | 补充本审计与 MIT 许可文本；建议后续在 fixture 内补 NOTICE |
| EDA 扩展模板 `easyeda-api-sdk` | Apache-2.0；上游仓库无 NOTICE 文件 | 保留 `LICENSE-easyeda-api-sdk-Apache-2.0.txt` 精确全文与修改声明；Release/扩展广场同时提供许可伴随包 |
| Windows 构建/宿主依赖 | 各自许可证，包内 `THIRD_PARTY_NOTICES.txt` 已附主要文本 | 保留包内声明；公开哈希与来源说明 |
| Python 标准库 / Tcl-Tk / tkdnd | 包内已含相关许可证文本 | 不删除 `_internal` 内许可文件 |
| P01 gps_tracker | 代码 Apache-2.0；硬件 CERN-OHL-S-2.0；文档 CC-BY-4.0 | 本项目**不分发改版设计源**；仅引用报告并署名 |
| P02 STM32-Little-Key | MIT | 若未来分发衍生件，保留版权与 MIT；当前只引用报告 |
| P03 esp32s3-usb-devboard | CERN-OHL-S-2.0 | 当前不分发改版设计源；若未来分发，触发完整对应源义务 |
| `prompt-badge-4layer` / 其他真实工程 | 上游未附许可证或未声明 | 仅保留来源、固定 revision 与获取方法；不打包原始/改版工程；**第二轮已移除 15 张旗舰布局截图** |
| 扩展 UI 截图/品牌 | 项目自有截图，含嘉立创 EDA 客户端界面与商标 | 仅用于说明兼容性；不表示官方背书，不单独主张第三方界面/商标权利 |

**公开阻断级待决事项**：

1. **Project REAL 的 P01/P03 改版设计源**当前采用保守策略，不随公开仓库或发行附件分发；若未来改变，必须同时准备 CERN-OHL-S-2.0 完整对应源、许可证、原作者署名、修改声明与获取方式。
2. **历史四层旗舰工程截图（第二轮已处置）**：`prompt-badge-4layer` 上游未附明确 LICENSE。已从第二轮公开候选移除 15 张布局截图（`docs/final/assets/studio-flagship-2mm.png`、`docs/rc3/evidence/flagship-*.png`、`m3-flagship-*.png`）并修正引用；历史冻结资料保持不动，不重写历史 Git 记录。
3. **扩展 Apache-2.0 模板的许可传递（第二轮已给出方案）**：上游 `easyeda-api-sdk` v1.6.32 的 LICENSE 为 Apache-2.0，审计时上游 `main` HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0` 的仓库中没有 NOTICE 文件；精确 LICENSE 已补入 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`。扩展 `.eext` 保持冻结，不修改；独立分发时见第 2.4 节的许可伴随包方案。

## 2. 逐项审计表

### 2.1 项目自有部分

| 字段 | 内容 |
|---|---|
| 来源 | 本项目仓库 `https://github.com/naixi000777/eprj3-doctor`，冻结候选源码快照 |
| 作者 | eprj3-doctor contributors（扩展 LICENSE 署名含 naixi000777） |
| 固定 revision | 候选 `competition-candidate-1`；公开历史基线 RC3 commit `027030790f47238a6ea4ee0c93398bfb267fe8b6` |
| 声明许可证 | MIT（`LICENSE`；扩展自有代码 MIT） |
| 使用方式 | 产品源码、测试、文档、原创截图、演示派生逻辑、Project REAL 报告与脚本 |
| 是否修改 | 本轮公开文档清理；产品运行时源码未修改 |
| 是否允许分发 | MIT 允许；保留版权与许可声明 |
| 需要保留的说明 | 根 `LICENSE`、扩展 `LICENSE`、第三方署名的 NOTICE |
| 源文件披露义务 | 无强互惠义务；按 MIT 提供源码与许可 |
| 署名 / NOTICE | 根 LICENSE 与扩展 LICENSE；第三方声明见本文件 |
| 无法确认事项 | 无版权主体的公司登记信息；`eprj3-doctor contributors` 为项目署名 |

### 2.2 `typec-breath-led` 演示 fixture

| 字段 | 内容 |
|---|---|
| 来源 | `https://github.com/linxi27667/agent-eda-flow`，子目录 `examples/case1-555-typec-breath-led/board_eprj3` |
| 作者 | Jeason Liu（linxi27667） |
| 固定 revision | `fb441236815e7c0d1c26ed79307064250c25a8cc` |
| 声明许可证 | MIT License，Copyright (c) 2026 Jeason Liu (linxi27667) |
| 使用方式 | `tests/fixtures/typec-breath-led/` 原始只读 fixture；演示/测试在临时目录或用户数据目录派生 A/B/C/D、before/after 变体 |
| 是否修改 | 原始 fixture 为适配测试做了最小化保留（NOTICE 记录语义不变）；派生变体由脚本运行时生成，不另行 vendored |
| 是否允许分发 | 是（MIT） |
| 需要保留的说明 | `tests/fixtures/typec-breath-led/NOTICE.md` 中的版权与 MIT 全文；Windows 包内 `samples/typec-breath-led/NOTICE.md` |
| 源文件披露义务 | MIT 无强互惠；需保留版权与许可 |
| 署名 / NOTICE | 保留 NOTICE.md；本审计再次列出来源与 revision |
| 无法确认事项 | 旧 NOTICE 中组织名 `easyeda/agent-eda-flow` 与实际远端 `linxi27667/agent-eda-flow` 不一致；以作者仓库与本地 Git remote 为准，建议后续在 NOTICE 中补充实际 URL |

### 2.3 easyeda 官方格式示例 fixture

| 字段 | 内容 |
|---|---|
| 来源 | easyeda-format-skill 仓库中的官方示例工程（`https://github.com/easyeda/easyeda-format-skill`），`eprj3-intro.md` 描述了 `.eprj3` 格式；本仓库 fixture 名为 `eprj3-example` |
| 作者 | EasyEDA（仓库 LICENSE 署名 Copyright (c) 2026 EasyEDA） |
| 固定 revision | 审计时本地仓库 HEAD `dd668f5ba5148365c89df0b45d5afc5e60ce8404`；**fixture 首次抓取时的精确 revision 未在旧记录中固定** |
| 声明许可证 | MIT（`easyeda-format-skill` LICENSE） |
| 使用方式 | `tests/fixtures/eprj3-example/` 及由它派生的 good-board、sch-pcb-mismatch、silk-over-pad、dfm/drc 等测试/演示 fixture；演示脚本在运行时复制/修改副本 |
| 是否修改 | 测试派生变体由项目脚本修改；原始官方示例的基础内容保留，部分为最小化用例 |
| 是否允许分发 | 依据上游 MIT，保留版权与许可即可；但精确上游 revision 未固定 |
| 需要保留的说明 | MIT 许可与 EasyEDA 版权；本审计 `docs/legal/licenses/MIT-easyeda-format-skill.txt`；建议后续给 fixture 补 NOTICE |
| 源文件披露义务 | MIT 无强互惠；保留版权与许可 |
| 署名 / NOTICE | 当前仓库 THIRD_PARTY_NOTICES.md 有来源说明但未附 MIT 全文；本审计补充完整许可文本 |
| 无法确认事项 | 原始 fixture 的具体上游 commit 与逐文件对应关系未记录；不能断言所有派生 fixture 的每个字节都来自该仓库。若严格审查，需重新从固定 revision 取得官方示例并比对 |

### 2.4 EDA 扩展模板与扩展自有代码

| 字段 | 内容 |
|---|---|
| 来源 | 模板：`https://github.com/easyeda/easyeda-api-sdk`，v1.6.32；扩展自有：本项目 `extensions/lceda` |
| 作者 | 模板 JLCEDA/EasyEDA；扩展 eprj3-doctor contributors / naixi000777 |
| 固定 revision | `.sdk-manifest.json` 记录 template version `1.6.32`、生成时间 2026-12-08；审计时上游 `main` HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`（2026-12-15）也是 1.6.32；生成时精确 commit 未记录 |
| 声明许可证 | 模板 Apache-2.0；扩展自有代码 MIT（扩展 LICENSE 有说明） |
| 使用方式 | `build/`、`config/` 模板框架；扩展自有 `src/`、`iframe/`、`scripts/`、`docs/`、`images/` 等 |
| 是否修改 | 扩展自有代码持续开发；12 个模板/构建文件中 11 个与上游 1.6.32 字节一致，`build/utils.ts` 增加 `fs.ensureDirSync(path.dirname(outputPath))` 与行内注释（fresh clone 构建修复），属于修改 |
| 是否允许分发 | Apache-2.0 / MIT 允许；需保留版权、许可、NOTICE（如有）与修改说明 |
| 需要保留的说明 | 上游精确 LICENSE 见 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`（Audit HEAD、11083 字节、SHA256 `4fc23796769bab80a753ecdd30515e48dc576c3837847be46b912dff351af716`）；扩展 LICENSE 的说明；模板版本/生成时间 |
| 源文件披露义务 | Apache-2.0 需向接收者提供许可证副本（§4(a)）；对修改文件加显著修改说明（§4(b)）；保留署名/版权（§4(c)）；如有 NOTICE 需传递（§4(d)）。上游浅克隆仓库经递归检查未发现 NOTICE 文件，当前没有 NOTICE 文本可传递；精确 commit 未在生成清单中记录，是审计不确定点 |
| 署名 / NOTICE | 扩展 LICENSE 已说明模板来源；审计时未发现上游 NOTICE 文件（`NOTICE`/`NOTICE.txt` 原文地址返回 404，浅克隆根目录只有 LICENSE）。不能据此断言所有历史版本都不存在 NOTICE |
| 无法确认事项 | 模板生成时的精确 commit；`.eext` 运行时包是否被视为包含模板衍生代码并因此需随包附 Apache 全文；`build/utils.ts` 的行内变更注释是否足以构成§4(b)的“显著通知”（保守做法是在后续版本的该文件头增加明确修改声明） |

#### 2.4.1 扩展独立附件与扩展广场单独分发的许可传递方案（不修改冻结 `.eext`）

1. **扩展源码分发**：`extensions/lceda/` 已包含扩展自有 MIT LICENSE（其中说明模板为 Apache-2.0、演示工程为 MIT）及上游模板 `build/`、`config/` 源文件；`docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 提供精确 Apache-2.0 文本；本审计记录上游 HEAD、无 NOTICE、12 文件中 11 个一致、`build/utils.ts` 的修改。公开发行时保持这些文件一起分发。
2. **GitHub Release 扩展独立附件**：`.eext` 继续作为冻结附件，SHA256 不变；在同一 Release 同时提供 `extension-license-companion-v0.3.1.zip`（或至少 `licenses-3rd-party.zip`），包含扩展 LICENSE、Apache-2.0 精确全文、上游 HEAD/无 NOTICE 说明、修改声明和本审计。接收者可在下载 `.eext` 的同一页面获得许可副本。
3. **扩展广场单独上传**：`.eext` 文件本身不改；在扩展广场的版本说明/开源许可/仓库链接字段中同时写：扩展自有代码 MIT、模板 Apache-2.0（JLCEDA/EasyEDA）、仓库 `docs/legal/` 许可页链接，并附 Apache-2.0 全文要点或仓库链接。若平台只允许上传 `.eext` 且列表描述无法承载完整许可文本，那么**严格满足 Apache-2.0 §4(a) 的推荐路径是后续版本重新打包，把 LICENSE/许可文本放入 `.eext` 并重新验收**；本轮不这样做，因为会改变已冻结扩展包。平台是否支持额外附件/完整描述需在实际上传前核对。
4. **运行时代码边界**：冻结 `.eext` 的 ZIP 内容只含运行文件（`dist/index.js`、`iframe/doctor.html`、`LICENSE`、README、images、locales、`.sdk-manifest.json` 等），不包含 `extensions/lceda/build/` 或 `config/` 模板源文件；`.sdk-manifest.json` 记录了 6 个模板框架文件的哈希。因此独立 `.eext` 中不存在可直接识别的 `build/`/`config/` 源文件，但为消除解释不确定性，仍按上述保守方案随分发提供完整许可。模板 `build/utils.ts` 的修改不影响已冻结 `.eext` 的运行内容；其修改声明义务在源码分发层面处理。

> 以上为工程合规建议，不是法律意见。若 YG 要求“扩展广场仅上传单个 `.eext` 即完成全部许可义务”，应在发布前让法务/平台确认，或准备并重新验收一个内嵌许可的新版本；本轮不擅自修改冻结 `.eext`。

补充：扩展 `package.json` 的开发依赖（如 `@jlceda/pro-api-types 0.4.30` Apache-2.0、`esbuild 0.24.2` MIT、`jszip 3.10.1` MIT/GPL-3.0-or-later 双许可、`typescript 5.9.3` Apache-2.0）只用于构建，不随源码树 vendor，仓库有 `package-lock.json` 固定解析版本。`node_modules` 不进入公开候选。

### 2.5 Windows 便携版依赖与运行时

| 组件 | 许可证（包内声明/审计） | 使用方式 | 义务与备注 |
|---|---|---|---|
| PyInstaller 6.22.3 | GPL-2.0-or-later + bootloader exception（包内全文） | 构建打包；bootloader 嵌入应用 | 保留 exception 文本；不把 PyInstaller 自身修改后闭源分发 |
| pyinstaller-hooks-contrib 2026.11 | Apache-2.0 / GPL-2.0 | 构建钩子 | 包内声明；不单独分发源码钩子 |
| pywebview 6.2.1 | BSD-3-Clause | WebView2 窗口宿主 | 保留版权/许可 |
| pythonnet 3.2.1 | MIT | EdgeChromium 后端互操作 | 保留许可 |
| clr_loader 0.3.1 / cffi 2.1.1 / pycparser 3.12 | MIT / MIT-0 / BSD-3-Clause | CLR 加载依赖 | 包内声明分别保留 |
| proxy_tools 0.1.0 / bottle 0.13.5 | MIT | pywebview 依赖 | bottle 的 HTTP 服务未启用 |
| altgraph 0.17.5 / pefile 2024.8.26 / pywin32-ctypes 0.2.3 / packaging 26.4 | MIT / MIT / BSD-3-Clause / Apache-2.0 OR BSD-2-Clause | PyInstaller 依赖 | 包内声明保留 |
| typing_extensions 4.16.0 | PSF-2.0 | pythonnet 依赖 | 包内声明保留 |
| pillow 13.0.0 | MIT-CMU | **仅构建期图标生成** | 不进入运行时 |
| tkinterdnd2 0.7.0 | MIT | 浏览器模式控制台拖放，含 tkdnd | 保留包内 licenses/许可 |
| Python 3.11.9 | PSF License Version 2 | 嵌入 `python311.dll` | 包内包含 PSF 许可文本 |
| Tcl/Tk 8.6 | Tcl/Tk License（BSD 风格） | Tk 浏览器模式 | `_internal/_tk_data/license.terms` 保留 |
| VCRUNTIME140.dll | Microsoft Visual C++ 可再分发运行库 | PyInstaller 打包 | 不修改 DLL；遵循 Microsoft 可再分发条款 |
| WebView2 Runtime | Microsoft 系统组件 | 宿主浏览器引擎 | 不随包分发，由 Windows 系统提供 |
| Node.js / npm | 仅扩展构建用 | 不随 Windows 包分发 | 用户自行安装 |

包内 `THIRD_PARTY_NOTICES.txt` 已包含上表主要 Python/构建依赖的全文，并说明核心引擎零第三方运行时依赖。许可证文本是否逐字覆盖每个二进制，以包内文件和上游发布物为准；本审计未重新分发这些依赖的源码。

### 2.6 EDA 扩展界面、品牌与图像

| 字段 | 内容 |
|---|---|
| 来源 | 扩展 `images/logo.png`、`images/banner.jpg` 为项目原创/项目构建资源；扩展验收截图包含嘉立创 EDA 专业版 V4.1.123 客户端界面 |
| 作者 | 图标/横幅：项目；客户端界面与品牌：嘉立创/EasyEDA |
| 固定 revision | 扩展 v0.3.1；客户端 V4.1.123 |
| 声明许可证 | 项目图标/横幅按项目 MIT；客户端界面/商标无开源许可证 |
| 使用方式 | README/安装文档说明兼容性与真实操作；不把客户端 UI 作为独立资产再分发 |
| 是否修改 | 截图裁剪/保存为验收图；不改客户端软件 |
| 是否允许分发 | 作为说明性截图保留，不主张第三方界面/商标权利；如用于商业再分发需另行确认 |
| 需要保留的说明 | 注明“非嘉立创官方产品”；不暗示官方背书 |
| 源文件披露义务 | 无 |
| 署名 / NOTICE | README 与安装指南声明第三方开源工具、非官方产品 |
| 无法确认事项 | 客户端 UI/品牌截图是否满足嘉立创商标与素材政策的“说明性使用”边界；如严格合规要求，可替换为纯文本 + 官方链接 |

### 2.7 Project REAL 三个真实工程

| 工程 | 作者 | 来源与固定 revision | 许可证 | 本候选使用方式 | 再分发判断与义务 |
|---|---|---|---|---|---|
| P01 gps_tracker | Enter-tainer | `https://github.com/Enter-tainer/gps_tracker` @ `ab73904df9de961bf2963dcf2d2b9489acdc19c8` | 代码 Apache-2.0；硬件 CERN-OHL-S-2.0；文档 CC-BY-4.0 | 只包含研究报告、统计、证据索引；**不包含原始或改版 `.eprj3` 工程文件** | 报告署名；不触发硬件强互惠。若分发改版硬件设计源，须提供 CERN-OHL-S-2.0 完整对应源、许可证、作者署名、修改声明 |
| P02 STM32-Little-Key | LongGuann | `https://github.com/LongGuann/STM32-Little-Key` @ `eecb407d47591a75d856db35274e533f29a9d026` | MIT，Copyright (c) 2025-2026 LongGuann | 同上，仅展示报告与证据 | MIT 允许分发衍生件但需保留版权/许可；当前不分发 |
| P03 esp32s3-usb-devboard | 11cookies11 | `https://github.com/11cookies11/esp32s3-usb-devboard` @ `9b6cda28db622729026245b0ae54e2d63ee63d5d` | CERN-OHL-S-2.0（Strongly Reciprocal） | 同上，仅展示报告与证据 | 当前不分发改版设计源；若分发，触发完整对应源义务。CERN-OHL-S-2.0 文本见 `docs/legal/licenses/` |

其他被研究/引用但未随仓库分发的工程：`RealPassKeyBand`（上游未声明许可证）、`STM32Ruler_Demo.eprj3`（上游未声明）、`prompt-badge-4layer`（上游未附 LICENSE，来源 easyeda/using-easyeda-cli-to-design-pcb-with-ai @ 84560a0）、agent-eda-flow 其他案例。这些工程不作为完整源码、设计源或可下载副本分发；公开材料只引用名称、URL、revision、统计与获取方法。**`prompt-badge-4layer` 的 15 张布局截图已从第二轮公开候选移除**，历史冻结资料保持原样，详见第 1 节。

## 3. 使用方式与分发范围分类

1. **软件开源仓库**：本仓库 MIT 源码；Eda 扩展自有代码 MIT + 模板 Apache-2.0；不包含真实第三方工程源码。
2. **产品自带演示 fixture**：`typec-breath-led`（MIT）、easyeda 官方示例及其测试派生（MIT，精确 revision 未全程固定）；运行时派生案例是受控构造，不是实物故障。
3. **Project REAL 研究展示**：原创报告 + 第三方工程引用/统计/截图；目前不含改版设计源。
4. **可复现测试数据包**：仓库内 MIT fixture 与合成边界用例可复跑；Project REAL 的十组实验专用规格、转换脚本和部分私有输入不在公开包中，不能宣称全部可复刻。
5. **需要额外确认的材料**：P01/P03 改版设计源；未声明许可的真实工程（仅引用、不分发）；扩展 SDK 上游 NOTICE 的历史范围；客户端 UI/品牌截图的说明性使用边界。第二轮旗舰布局截图已从公开候选移除。

## 4. 已随本目录提供的许可文本

- `docs/legal/licenses/MIT-agent-eda-flow.txt`
- `docs/legal/licenses/MIT-easyeda-format-skill.txt`
- `docs/legal/licenses/MIT-STM32-Little-Key.txt`
- `docs/legal/licenses/Apache-2.0.txt`
- `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`
- `docs/legal/licenses/Apache-2.0-gps_tracker-code.txt`
- `docs/legal/licenses/CERN-OHL-S-2.0.txt`
- `docs/legal/licenses/CERN-OHL-S-2.0-esp32s3-usb-devboard.txt`
- `docs/legal/licenses/CC-BY-4.0.txt`

Windows 包内已有 `LICENSE`、`THIRD_PARTY_NOTICES.txt`、`samples/NOTICE.md` 与 `samples/typec-breath-led/NOTICE.md`；扩展包内已有扩展 `LICENSE` 与 `.sdk-manifest.json`。

## 5. 保守建议与第二轮处置（需 YG 确认的不自动执行）

- **保持当前不分发 P01/P02/P03 原始或改版设计源的策略**；如比赛或展示需要公开设计源，先为 P01/P03 准备 CERN-OHL-S-2.0 完整对应源、许可证与修改声明，再决定是否发布。
- **未声明许可的旗舰工程截图**：第二轮已实际移除 `docs/final/assets/studio-flagship-2mm.png` 与 `docs/rc3/evidence/flagship-*.png`、`m3-flagship-*.png` 共 15 张，并修正引用；历史冻结资料未动，不重写 Git 历史。此事项在第二轮候选范围内已关闭，不再作为公开阻断。
- **扩展 Release 附件同时附 Apache-2.0 精确全文与许可伴随包**；不要在未重新验收的情况下修改冻结 `.eext`。扩展广场单独分发按 2.4.1 的说明执行；平台是否支持附带许可文件需上传前核对。
- **`easyeda-format-skill` fixture**：建议后续在 fixture 目录补 NOTICE 与固定 revision；当前不影响在 MIT 下保留与署名。
- **联系作者**：本轮不联系；如 YG 决定联系，单独授权。

#嘉立创EDA AI生态热身赛
