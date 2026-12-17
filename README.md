# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试。EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供确定性硬件工程验收、设计约束回归和只读体检：把设计要求写成声明式测试，对 `.eprj3` 工程独立计算 PASS / FAIL / INCONCLUSIVE，不靠模型自述。

> 参赛赛事：嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道（[赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)）。
> 自有代码许可证：[MIT](LICENSE)。环境：Python 3.10+（核心运行时零第三方依赖）。上游仓库：[naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor)。
> **现行状态唯一入口：[发布与证据状态](docs/RELEASE_STATUS.md)。** 记录时：源码已升 **0.2.0**、修复候选已集成，最终预提交 `python scripts/verify.py --all` 的离线结果记录 discovered 867 / passed 865 / 0 failed / 0 errors / 2 skipped（symlink），离线验证 PASS，证据段 PASS；官方 validator/live 项 SKIP/NOT RUN，见日志。Windows/扩展仅有本地构建候选，**尚未 commit/发布**。本页凡标「历史」的数字只适用于旧冻结版本。

## 当前版本状态

| 对象 | 真实状态（记录时） |
|---|---|
| 当前修复候选（本地工作树，Git HEAD 仍为 `2aa7131`） | **0.2.0 修复候选已集成并通过最终预提交离线/证据验证**：`python scripts/verify.py --all`（审核日志 `run/precommit-verify-all.log`）记录 867 discovered / 865 passed / 0 failed / 0 errors / 2 skipped（symlink 平台跳过），`Offline verification: PASS`；证据段 `[ARCHIVED] Evidence integrity — checksums + archive reconciliation + compat matrix coverage/rows verified`。改动仍在未提交工作树，尚未 commit/push；离线/归档证据结果不等同正式发布验收、真实验证或外部认证；官方 validator integration 与 live EDA/模型调用按日志为 SKIP/NOT RUN。 |
| 历史 CC1 Pre-release | 标签 `competition-rc1` 解引用到 `6e9be39155794273e3c28d58944543b904e54903`，Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`。**仅作历史预发行/缺陷追溯**，不是修复版，标签和附件未被本次修改、移动或撤回。 |
| 当前源码版本号 | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 实际均为 **`0.2.0`**；本地集成安装/CLI `--version` 记录为 `eprj3-doctor 0.2.0`。尚未提交为正式 tag/Release。 |
| Windows 本地候选 | 安全/打包代理报告：两个 EXE 已本地实构，FileVersion `0.2.0.0`、ProductVersion `0.2.0`，**Authenticode `NotSigned`（未签名）**；尚未上传为 Release 附件，正式 ZIP 哈希待 lead 发布后回填。 |
| EDA 扩展本地候选 | **v0.3.2** 已由 extension-fixes 在本地构建并自测、lead 确认版本：`extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；已内嵌 Apache 原文与声明，仍未附到 Release/扩展广场、真实 EDA 客户端 v0.3.2 复验未执行。旧 v0.3.1 不改称内嵌。 |
| 正式发布身份 | **尚未发布 0.2.0/0.3.2 新附件**；新 commit/tag/Release URL、官方归档 SHA256、正式 Release notes 待 lead 干净提交并实际上传后回填。旧 `0.1.0` wheel/旧扩展不是修复版；[发行计划与历史占位](docs/release/REPAIR_RELEASE_DRAFT.md)不当作已发布记录。 |

### CC1 历史记录（不是当前验收）

- **历史验收表记录**：冻结 CC1 在 2026-12-17 的 Windows / Python 3.11.9 环境记录为 686 项（683 离线 + 3 官方格式集成）中 **685 通过、1 平台跳过、0 失败、0 错误**；643 项核心测试记录 642 通过、1 跳过。它们是对应历史快照的项目方记录，仓库没有公开完整独立验收原件供第三方重做；本次整改未重跑、也未把该结果套到 `main`。
- **历史发行身份与已知边界**：CC1 曾作为 GitHub Pre-release 公开；旧 Windows 包由历史 RC3 `0270307…` 的脏工作树构建（`_internal/_build_info.json` 记 `working_tree_dirty=true`）、包内 `CANDIDATE.txt` 仍为验收前“待独立复验/尚未发布”旧字样，二进制未签名。旧包的 SHA256 只证明冻结附件完整性，不证明由 `competition-rc1` 洁净重建或已含后续修复。详细历史记录见 [CC1 发行记录](docs/final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md) 与[版本关系](docs/final/product/VERSION_RELATIONS.md)。
- **旧附件保留（仅历史追溯）**：本表沿用旧发布清单，未重新下载核验，不应优先用于新用户；目前尚无从 Release 下载的 0.2.0/0.3.2 修复附件。Windows 包、wheel、v0.3.1 扩展、Project REAL V2.1 包等历史文件名/哈希见上述发行记录。旧扩展包**未内嵌** Apache 全文；旧 easyeda 示例的许可解释已更正为待确认（见下）。

## 模型兼容性：加工后的诊断案例（未认证、最新修复版未重测）

- [CC1 诊断案例归档](docs/cc1-matrix/README.md)是作者在 CC1 发行**之后**补充的加工记录：4 份固定输入、渠道返回的七个模型 ID、28 份加工后的回答文本/标签。作者记录其中 27 份符合其事实判据、六个模型 ID 的归档判定为 4/4，MiniMax 的归档为 3/4（M2 含一处可机械复核的 ID 抄写差异）。
- 请求按作者记录经第三方中转/渠道；公开包没有原始 HTTP 请求/响应、完整回执、请求头或渠道签名，型号只是渠道返回名，上游身份未经独立认证。**这是作者加工后的给定报告诊断案例，不等同任何厂商官方认证，不称「七家官方实测全部通过」，也不说明 0.2.0 候选已兼容（0.2.0 未重测模型）。**
- [矩阵脚本](docs/cc1-matrix/verify.py)只做归档哈希、字面报告/期望/标签一致性、可选静态核心重算和有边界的 ID 探针，输出明确区分 `SELF-REPORTED` 与未独立核验项；它不补原始回执。历史 RC2 机器清单的 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）仅是旧版本清单锚，当前 `docs/ai-runs` 已混入原位覆盖的 RC3 重跑并保留归档件，旧清单失配解释见 [证据对账](evidence/RECONCILIATION.md)，不得当最新版认证。

## Project REAL：内部研究展示，不能全量复现

Project REAL 是作者在 3 块第三方开源板（GPS 记录器、STM32 小键盘、ESP32-S3 开发板）上做的有限隔离预实验，整理为 V2.1 展示材料。**它是内部研究展示，不是第三方可全量复现的原始证据包，也不是 CC1 新核心/当前 `main` 的最终验收。**

- **仅内部研究数字（作者加工结果，不是当前验收）**：3 板、6 条改版需求、10 次交付；冻结 RC3 首轮 85 条断言记为 `65 PASS / 15 FAIL / 5 INCONCLUSIVE`，十次严格机器整体均 FAIL；作者内部新核心复跑记录的首轮为 `75 PASS / 8 FAIL / 2 INCONCLUSIVE`、十次 `8 FAIL / 2 INCONCLUSIVE`。新核心列来自内部 `<R3_ACCEPTANCE>/summary.json`，**正式最终 JSON 尚未产出**，而且之后 `main` 核心又继续修改；不宣称已最终独立验收。冻结规格/基线、交付副本、原始 runs/workspaces、官方原始回执与最终 JSON 未全部公开，第三方不能重做十组实验或复核「10216 文件零改动」等内部结论。
- **T03/T06 只按可公开核对强度表述**：V2.1 ERRATA/RESULTS 称 T06 完成报告 35–38 行较完整披露旧器件绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行披露旧 `DeviceName` 链接残留，但未显式点名 Protel2 PARTTYPE 后果、完成声明仍标 success。公开包是加工审计文本，没有原始完成报告/workspaces 可供第三方逐字复核；不把两者写成同等充分的 PARTTYPE 披露，也不据此断言隐瞒或未发现。Doctor 独立定位跨来源风险、复核后 PARTTYPE 与 BOM 局部一致是作者研究记录，**不等于整份工程严格验收 PASS**。
- 其他作者审计结论（T02 DRC 新增、T05 Netlist Error、Doctor 自身误报、A/B 时间证据不足）详见 [Project REAL 内部研究说明](docs/project-real/README.md) 与 [局限](docs/project-real/LIMITATIONS.md)。不宣称让 AI 快两倍，不宣称实物验证；未打样、未上电。

## 可独立复现的最小案例（与内部研究分开）

真正开箱可复跑的是仓库内署名 fixture 的三个最小受控案例；它们检验 Doctor 的确定性能力，不是 Project REAL 十次实验的替代，也不是自然 AI 失败率统计：

| 案例 | 作用 | CC1 冻结记录 / 脚本入口 |
|---|---|---|
| R1 采购身份受控改版 | 原理图/PCB/BOM 与权威物料规格交叉核对；A/B/C/D/control 是人工受控构造 | CC1 记录 A/B/C FAIL、修正 D 7/7 PASS、control FAIL；见 [快速开始](docs/final/quickstart/QUICKSTART.md) 与 `scripts/rc3_crossdoc_experiment.py` |
| J1 连接器位移 | 确定性约束捕获常规体检看不到的位移，`no_new_findings` 不保证设计正确 | CC1 记录 1.200 mm > 0.050 mm 容差、T001 FAIL / T002 PASS；`scripts/rc3_demo_prepare.py --out ..\rc3-demo` |
| AI 假修复拦截 | 删器件、未授权移动、关规则、基线篡改不得冒充修复 | CC1 记录删 R4 FAIL；完整外部锚下基线篡改 ERROR 退出码 2 是单独受控测试，不在 Windows 内置三反例中；见快速开始 |

> 上表数字是冻结 CC1 历史记录；本次修复改动后需在新版本重新实际运行并更新验收，不把旧结果写成当前 `main` 已验证。旧四层工程截图因上游许可不明确未进入 CC1 当前候选，但历史归档风险未清偿，见下文。

## 安装与使用（源码/开发入口）

Python 3.10+。核心运行时仅标准库；三案例与离线判定不需要 EDA 客户端、模型 API Key 或联网。`git clone` 需网络；源码安装 `pip install .` 需构建依赖 `setuptools>=68.0`（离线新 venv 缺它时会失败）。当前未提交工作树源码版本为 0.2.0；本地离线套件通过，但 GitHub 上的旧 `0.1.0` wheel/便携包只属历史 CC1，不作为 0.2.0 修复版。0.2.0 正式发布用 wheel/归档名、哈希与下载 URL 待 lead 实际发布后更新。

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
.\.venv\Scripts\python.exe -m unittest discover -s tests -v   # 实际通过/跳过/失败数以本轮输出为准
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` 换为 `.venv/bin/python`、`.\.venv\Scripts\eprj3-doctor.exe` 换为 `.venv/bin/eprj3-doctor`。不要依赖全局旧 `eprj3-doctor`。

```powershell
# 以下命令是冻结版本的既有入口；修复开发线应先运行相关测试/复核输出再据此演示
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
.\.venv\Scripts\eprj3-doctor.exe check <工程目录> --format json
.\.venv\Scripts\eprj3-doctor.exe mcp
```

预期演示（旧冻结记录）：位移案例退出 1，T001 `position_unchanged` FAIL（1.200 mm / 允许 0.050 mm，24 倍），T002 `no_new_findings` PASS；更完整命令与退出码（0 PASS、1 FAIL、2 用法/规格错误、3 无 FAIL 但有 INCONCLUSIVE/ERROR）见[快速开始](docs/final/quickstart/QUICKSTART.md)（历史冻结操作说明，新契约以新权威规范/本轮实际测试为准）。Windows 便携版/旧 wheel 只属历史 CC1；0.2.0 修复候选已由安全/打包代理本地实构两个 EXE（版本资源 0.2.0.0/0.2.0，NotSigned），尚未发布为附件；源码新构建步骤见 [Windows 构建](docs/final/windows/BUILD.md)，正式发布 ZIP 哈希仍待 lead 回填。

## 产品能力（CC1 冻结设计基线）

- **声明式硬件设计测试**：设计覆盖器件、标称值、属性、封装、位置、板框、网络、线宽/长度/过孔、跨文档与采购/权威物料等 18 种断言（当前修复线的新契约以 [docs/DESIGN_TEST_SPEC.md](docs/DESIGN_TEST_SPEC.md) 或修复发布后的实际规范为准；[rc3 旧规范](docs/rc3/DESIGN_TEST_SPEC.md)已标为历史）。
- **五态判定**：PASS / FAIL / INCONCLUSIVE / ERROR / SKIP；INCONCLUSIVE 不当 PASS。**有限体检与离线 DFM 不替代投板前完整官方 DRC**，不保证完整电气正确性，不做完整电路仿真。
- **基线与修复验证**：设计意图是拦截删件、关规则、换配置、未授权移动和合法基线替换；旧版本及修复开发线的具体缺陷/修复状态见[当前状态](docs/RELEASE_STATUS.md)，不把计划修复当真实验收。
- **Studio / CLI / MCP**：本地工作台仅监听 `127.0.0.1`，双画布对照、失败定位、约束锁定与 HTML 报告导出；CLI/MCP 面向只读确定性与自动化。CC1 记录为 13 个只读 MCP 工具，当前修复线以实际工具枚举与新测试为准。
- **EDA 扩展**：`v0.3.1` 为历史冻结的 TypeScript 轻量只读子集，不包含完整 18 断言、完整信任锚与完整引擎。新候选 **v0.3.2** 已由扩展代理在本地重建并自测（版本/哈希/回归详见[当前状态](docs/RELEASE_STATUS.md)与[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)），修复合入、新包内嵌与自测是本地候选事实，**尚未发布、未在真实 EDA 客户端复验**；旧 v0.3.1 包未内嵌 Apache 全文，见下。

## 已知局限与开放事项

- 仅支持已验证的嘉立创 EDA 专业版 V3 文件夹 `.eprj3` 工程；云端、2.x、加密变体与全部格式不覆盖；器件外形为焊盘推导包围盒，曲线板框→INCONCLUSIVE，铺铜和完整引脚级网络语义覆盖有限。
- 采购权威仅冻结快照内 3 条贴片电阻（C23186/C23189/C25804），其余待核实；不猜测参数，物料判断不联网。
- CC1 冻结扩展是轻量检查子集；便携版/扩展无完整端到端联动。本地 0.2.0 Windows 候选实构已报告版本资源匹配，但仍未签名；干净 Windows 10/11 虚拟机最终验收、真实 EDA 客户端 v0.3.2 复验、正式发布与外部上传未完成；离线测试通过不代替这些项。
- 模型案例与 Project REAL 证据边界见上；不宣称当前版兼容、不宣称正式最终 JSON 已产出或 REAL 全量可复现。历史 RC2/RC3 结果只作对应旧版本记录，不混用。
- 本次审计暴露的修复项在主线工作树处理中；未形成新版本前，不把任何未验证修复宣称为已发布。安全/正确性/测试工件的实际状态由负责人完成后的提交与测试报告给出。

## 第三方来源与许可（整改后，仍未全部闭合）

- 项目自有代码/脚本按 [MIT](LICENSE)。**`typec-breath-led`** 来自作者仓库 [linxi27667/agent-eda-flow](https://github.com/linxi27667/agent-eda-flow)（MIT，Copyright (c) 2026 Jeason Liu / linxi27667，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）；[NOTICE](tests/fixtures/typec-breath-led/NOTICE.md) 已统一作者 URL、revision 与许可全文，旧 `easyeda/agent-eda-flow` 不作来源。
- **`eprj3-example` 及派生 fixture** 实际来自 `easyeda/easyeda-eprj3-format` @ `211ebee8cb269a7c7b05950e4f9f1d443b293859`，12/13 文件原样、一处 `DOCHEAD` 增加 `ticket` 并小写文件名。该上游 revision **无 LICENSE**；此前把它称 MIT 是误套 `easyeda-format-skill` 的文本，现更正为**许可待权利方确认**，已补 [fixture NOTICE](tests/fixtures/eprj3-example/NOTICE.md)。不称该第三方示例已核实 MIT/已清偿，也不把项目脚本 MIT 混同于其第三方文件。
- **EDA 扩展 Apache 模板**：`easyeda-api-sdk 1.6.32`，初始化清单精确锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；仓库有逐字节对应的 Apache 精确全文（SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）。相对上游最终修改 `build/utils.ts`（2,907 B，SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`）与 `build/packaged.ts`（2,059 B，SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`），均加文件头修改声明；早期「仅 utils 2,620 B」记录已被最终态更新。**旧 v0.3.1 `.eext` 未改、未内嵌全文**；**本地候选 v0.3.2 `.eext`**（69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）实测含根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/Apache-2.0.txt`（10,882 B、哈希与上游原文一致）。该候选**尚未发布或附到 Release/扩展广场、真实 EDA 客户端复验未执行**；扩展代理报告自测通过，不写成已发布/已客户端认证，见[来源事实与接口](docs/legal/THIRD_PARTY_PROVENANCE.md)。
- **历史旗舰 PNG 未清偿**：当前 `main` 与 `competition-rc1` 树无相关图，但 `rc3` 标签仍含 14 张 `prompt-badge-4layer` 布局截图、Git 历史保留；未重写历史、未撤回旧 Release，不称从所有归档清除。P01/P03 强互惠设计源不分发，只引用报告；如需进一步分发须先履行相应义务。逐项见[第三方声明](THIRD_PARTY_NOTICES.md)、[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)、[许可审计](docs/legal/THIRD_PARTY_LICENSES.md)。这是工程合规记录，不是法律意见。

## 真实开发记录与 provenance

- 仅按实际 Git 元数据整理：[开发 provenance](docs/DEVELOPMENT_PROVENANCE.md) 记录可达提交、作者/提交者时间相同、无已验证签名、同秒成组与缺失的原始会话证据；不编造动机、不补造自然时间线、不重写历史。
- 公开提交历史：[naixi000777/eprj3-doctor commits](https://github.com/naixi000777/eprj3-doctor/commits/main)。标签：`rc1`→`rc2`（解引用 `3d07c35`）→`rc3`（解引用 `0270307`）→历史 `competition-rc1`（解引用 `6e9be39`）。`competition-rc1` 之后到 `main` 已有功能修复而非只有文档/CI（如 `2aa7131` 修改源码与测试），故不能称 main 仍是已验收的 CC1。
- 以后每个修复应独立小提交并附需求→修改→测试→复核证据；本次没有创建提交/推送，未实际发布新附件。

反馈请通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)；涉及真实工程请先脱敏或提供本地脱敏诊断包。

---

**让 AI 的每一次改板，都有可复核的验收依据。**

#嘉立创EDA AI生态热身赛
