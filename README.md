# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

让 PCB 像软件一样拥有自动化测试。EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供确定性硬件工程验收、设计约束回归和只读体检：把设计要求写成声明式测试，对 `.eprj3` 工程独立计算 PASS / FAIL / INCONCLUSIVE，不靠模型自述。

> 参赛赛事：嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道（[赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)）。
> 自有代码许可证：[MIT](LICENSE)。环境：Python 3.10+（核心运行时零第三方依赖）。上游仓库：[naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor)。
> **现行状态唯一入口：[发布与证据状态](docs/RELEASE_STATUS.md)。** **v0.2.0 修复候选已作为 unsigned prerelease（未签名 GitHub Pre-release）公开发行**：产品提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419`，[Release id 486568183](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0)（prerelease=true、draft=false）。正式说明见 [v0.2.0 发行说明](docs/RELEASE_NOTES.md)；发布后 main 仅做文档回填。本页凡标「历史」的数字只适用于旧冻结版本。

## 当前版本状态

| 对象 | 真实状态（发布回填后） |
|---|---|
| 已发布 v0.2.0（unsigned prerelease） | 产品源码基线提交 **`caa6932ca177d81c5841bf4b7c7a1f3716039ee8`** 已推送到 main（此前 5 个修复提交已推送）；annotated tag **`v0.2.0`** 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用到该提交并已推送。GitHub Release **id 486568183**，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，Pre-release=`true`、draft=`false`；发布后 main 仅文档回填。 |
| 产品版本与验证 | `pyproject.toml`/`__init__.py`、隔离 venv wheel `__version__`/METADATA/CLI 均 **0.2.0**。最终预提交 `python scripts/verify.py --all` 离线 **867 discovered / 865 passed / 0 failed / 0 errors / 2 skipped（symlink）**，Offline PASS；fixtures 全 PASS，证据段 PASS（归档校验）；官方 validator 缺脚本 SKIP，live EDA/模型未跑。结果为实际本地验证，不等同全部验收/独立验收完成。 |
| Windows 已发布 ZIP | `EPRJ3-Doctor-Studio-Windows-x64.zip`，20,265,911 B，SHA256 `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6`。洁净 HEAD `caa6932…` 重建：`_build_info` `dirty=false`、`dirty_files=0`、core `0.2.0`、tag `release-0.2.0`、input_fingerprint `83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、ProductName `EPRJ3 Doctor Studio`、Company `eprj3-doctor contributors`，**两 EXE `NotSigned`（未签名）**；包内1230文件哈希/输入清单通过，ZIP仅含当前CANDIDATE不含PRE-INTEGRATION。 |
| EDA 扩展 v0.3.2 已发布 | Release 实际附件 `eprj3-doctor_v0.3.2.eext`，69,382 B，**发布附件 SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（GitHub API digest）。内嵌 `LICENSES/Apache-2.0.txt` 原文与第三方/修改声明。洁净 HEAD `caa6932` 重跑 `npm ci`/`npm run verify` exit0（legacy22/22、menu26/26、Chrome18/18、mutation4/4、lint exit0、根契约unittest6/6）；因 JSZip 写入当前时间戳，**本地 ignored 重建包（同69,382 B）SHA256 为 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`，不是已上传附件字节**。真实 EDA 客户端 v0.3.2 复验未执行。 |
| 历史 CC1 Pre-release | 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`。旧 Release id `485689953` 的原 tag/附件保留未撤，正文已 PATCH 加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文；仅历史追溯，不是修复版。 |
| 当前源码版本号 | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 实际均为 **`0.2.0`**，已随提交 `caa6932…` 发布；不是未提交候选身份。 |

### v0.2.0 已发布资产（GitHub Release API 实际身份）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| [eprj3_doctor-0.2.0-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3_doctor-0.2.0-py3-none-any.whl) | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/EPRJ3-Doctor-Studio-Windows-x64.zip) | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| [eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3-doctor_v0.3.2.eext) | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| [eprj3-doctor-0.2.0-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/eprj3-doctor-0.2.0-source.zip) | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/SHA256SUMS.txt) | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

### CC1 历史记录（不是当前验收）

- **历史验收表记录**：冻结 CC1 在 2026-12-17 的 Windows / Python 3.11.9 环境记录为 686 项（683 离线 + 3 官方格式集成）中 **685 通过、1 平台跳过、0 失败、0 错误**；643 项核心测试记录 642 通过、1 跳过。它们是对应历史快照的项目方记录，仓库没有公开完整独立验收原件供第三方重做；本次整改未重跑、也未把该结果套到 `main`。
- **历史发行身份与已知边界**：CC1 曾作为 GitHub Pre-release 公开；旧 Windows 包由历史 RC3 `0270307…` 的脏工作树构建（`_internal/_build_info.json` 记 `working_tree_dirty=true`）、包内 `CANDIDATE.txt` 仍为验收前“待独立复验/尚未发布”旧字样，二进制未签名。旧包的 SHA256 只证明冻结附件完整性，不证明由 `competition-rc1` 洁净重建或已含后续修复。详细历史记录见 [CC1 发行记录](docs/final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md) 与[版本关系](docs/final/product/VERSION_RELATIONS.md)。
- **旧附件保留（仅历史追溯）**：旧 Windows 包、旧 `0.1.0` wheel、v0.3.1 扩展、Project REAL V2.1 包等历史文件名/哈希见上述发行记录；旧 Release 正文已声明由 v0.2.0 替代，旧 tag/附件保留未撤。旧扩展包**未内嵌** Apache 全文；旧 easyeda 示例的许可解释已更正为待确认（见下）。新用户应选择上面的 v0.2.0 unsigned prerelease 资产并核对实际 SHA256。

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

> 上表逐案例数字是冻结 CC1 历史记录；v0.2.0 最终预提交的 fixtures 全 PASS、离线全量 867/865/2 skip，但本页不把旧交互演示数字改写成新实测细节。旧四层工程截图因上游许可不明确未进入 CC1 当前候选，但历史归档风险未清偿，见下文。

## 安装与使用（源码/开发入口）

Python 3.10+。核心运行时仅标准库；三案例与离线判定不需要 EDA 客户端、模型 API Key 或联网。`git clone` 需网络；源码安装 `pip install .` 需构建依赖 `setuptools>=68.0`（离线新 venv 缺它时会失败）。**v0.2.0 已作为 unsigned prerelease 发布**，Release 资产表见上；已发布 wheel 在隔离 venv 安装验证 `__version__`/METADATA/CLI 均 0.2.0。旧 `0.1.0` wheel/便携包只属历史 CC1，不作为修复版。以下源码安装会取得当前 main（发布后仅文档回填，产品基线 `caa6932…`）；已有 v0.2.0 wheel 时也可在该 venv 用 `pip install --no-index --no-deps .\eprj3_doctor-0.2.0-py3-none-any.whl`。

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

预期演示（旧冻结记录）：位移案例退出 1，T001 `position_unchanged` FAIL（1.200 mm / 允许 0.050 mm，24 倍），T002 `no_new_findings` PASS；更完整命令与退出码（0 PASS、1 FAIL、2 用法/规格错误、3 无 FAIL 但有 INCONCLUSIVE/ERROR）见[快速开始](docs/final/quickstart/QUICKSTART.md)（历史冻结操作说明，新契约以新权威规范/本轮实际测试为准）。Windows 旧 0.1.0 便携版只属历史 CC1；**v0.2.0 Windows ZIP 已于 Release 发布**（20,265,911 B，SHA256 `c6a18232…beef6`），洁净 HEAD重建的两个 EXE 版本资源0.2.0.0/0.2.0、仍 NotSigned；详见资产表、[当前状态](docs/RELEASE_STATUS.md)与 [Windows 构建](docs/final/windows/BUILD.md)。

## 产品能力（CC1 冻结设计基线）

- **声明式硬件设计测试**：设计覆盖器件、标称值、属性、封装、位置、板框、网络、线宽/长度/过孔、跨文档与采购/权威物料等 18 种断言（当前修复线的新契约以 [docs/DESIGN_TEST_SPEC.md](docs/DESIGN_TEST_SPEC.md) 或修复发布后的实际规范为准；[rc3 旧规范](docs/rc3/DESIGN_TEST_SPEC.md)已标为历史）。
- **五态判定**：PASS / FAIL / INCONCLUSIVE / ERROR / SKIP；INCONCLUSIVE 不当 PASS。**有限体检与离线 DFM 不替代投板前完整官方 DRC**，不保证完整电气正确性，不做完整电路仿真。
- **基线与修复验证**：设计意图是拦截删件、关规则、换配置、未授权移动和合法基线替换；旧版本及修复开发线的具体缺陷/修复状态见[当前状态](docs/RELEASE_STATUS.md)，不把计划修复当真实验收。
- **Studio / CLI / MCP**：本地工作台仅监听 `127.0.0.1`，双画布对照、失败定位、约束锁定与 HTML 报告导出；CLI/MCP 面向只读确定性与自动化。CC1 记录为 13 个只读 MCP 工具，当前修复线以实际工具枚举与新测试为准。
- **EDA 扩展**：`v0.3.1` 为历史冻结的 TypeScript 轻量只读子集，不含完整 18 断言/完整信任锚/完整引擎，旧包未内嵌 Apache 全文。**v0.3.2 已作为 v0.2.0 Release 附件发布**（69,382 B，发布 SHA256 `f0fa7dc0…bb1c38`），包内嵌原文与第三方/修改声明；洁净 HEAD 重建自测通过（本地 ignored 新字节因 ZIP 时间戳非确定性 SHA256 `4c6a8594…debd49bc`，不是上传资产）。回归报告与版本/哈希见[当前状态](docs/RELEASE_STATUS.md)；**真实 EDA 客户端 v0.3.2 复验尚未执行**，扩展广场上架未由本仓库宣称。

## 已知局限与开放事项

- 仅支持已验证的嘉立创 EDA 专业版 V3 文件夹 `.eprj3` 工程；云端、2.x、加密变体与全部格式不覆盖；器件外形为焊盘推导包围盒，曲线板框→INCONCLUSIVE，铺铜和完整引脚级网络语义覆盖有限。
- 采购权威仅冻结快照内 3 条贴片电阻（C23186/C23189/C25804），其余待核实；不猜测参数，物料判断不联网。
- CC1 冻结扩展是轻量检查子集；便携版/扩展无完整端到端联动。v0.2.0 已作为 **unsigned prerelease** 发布：Windows 两 EXE `NotSigned`，洁净 HEAD 重建/版本资源/包完整性通过，但未做独立干净 Windows 虚拟机最终验收；真实 EDA 客户端 v0.3.2 复验未执行；离线/归档与安装安全实测通过不代替这些项，也不称全部验收/独立验收完成。
- 模型案例与 Project REAL 证据边界见上；**0.2.0 未重测模型兼容性**，旧加工案例不是 0.2.0 兼容认证；Project REAL 正式最终 JSON 待产出、REAL 全量可复现不成立。历史 RC2/RC3 结果只作旧记录，不混用。
- **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，简介未更新为 v0.2.0；不把历史视频当作 v0.2.0 签名/模型重测/全部验收证据。旧 CC1 `competition-rc1` Release id `485689953` 的原 tag/附件未动，正文已 PATCH 加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文。

## 第三方来源与许可（整改后，仍未全部闭合）

- 项目自有代码/脚本按 [MIT](LICENSE)。**`typec-breath-led`** 来自作者仓库 [linxi27667/agent-eda-flow](https://github.com/linxi27667/agent-eda-flow)（MIT，Copyright (c) 2026 Jeason Liu / linxi27667，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）；[NOTICE](tests/fixtures/typec-breath-led/NOTICE.md) 已统一作者 URL、revision 与许可全文，旧 `easyeda/agent-eda-flow` 不作来源。
- **`eprj3-example` 及派生 fixture** 实际来自 `easyeda/easyeda-eprj3-format` @ `211ebee8cb269a7c7b05950e4f9f1d443b293859`，12/13 文件原样、一处 `DOCHEAD` 增加 `ticket` 并小写文件名。该上游 revision **无 LICENSE**；此前把它称 MIT 是误套 `easyeda-format-skill` 的文本，现更正为**许可待权利方确认**，已补 [fixture NOTICE](tests/fixtures/eprj3-example/NOTICE.md)。不称该第三方示例已核实 MIT/已清偿，也不把项目脚本 MIT 混同于其第三方文件。
- **EDA 扩展 Apache 模板**：`easyeda-api-sdk 1.6.32`，初始化清单精确锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；仓库有逐字节对应的 Apache 精确全文（SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）。相对上游最终修改 `build/utils.ts`（2,907 B，SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`）与 `build/packaged.ts`（2,059 B，SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`），均加文件头修改声明。**旧 v0.3.1 `.eext` 未内嵌全文、保持历史**；**已发布 v0.3.2 `.eext`**（69,382 B，GitHub API digest `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）含根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/Apache-2.0.txt`（10,882 B、上游原文字节一致）。洁净 HEAD 重建的本地 ignored 包 SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（JSZip时间戳致非确定性，非上传资产）；未做真实 EDA 客户端 v0.3.2 复验，见[当前状态](docs/RELEASE_STATUS.md)与[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)。
- **历史旗舰 PNG 未清偿**：当前 `main` 与 `competition-rc1` 树无相关图，但 `rc3` 标签仍含 14 张 `prompt-badge-4layer` 布局截图、Git 历史保留；未重写历史、未撤回旧 Release，不称从所有归档清除。P01/P03 强互惠设计源不分发，只引用报告；如需进一步分发须先履行相应义务。逐项见[第三方声明](THIRD_PARTY_NOTICES.md)、[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)、[许可审计](docs/legal/THIRD_PARTY_LICENSES.md)。这是工程合规记录，不是法律意见。

## 真实开发记录与 provenance

- 仅按实际 Git 元数据整理：[开发 provenance](docs/DEVELOPMENT_PROVENANCE.md) 记录可达提交、作者/提交者时间相同、无已验证签名、同秒成组与缺失的原始会话证据；不编造动机、不补造自然时间线、不重写历史。
- 公开提交历史：[naixi000777/eprj3-doctor commits](https://github.com/naixi000777/eprj3-doctor/commits/main)。标签：`rc1`→`rc2`（解引用 `3d07c35`）→`rc3`（解引用 `0270307`）→历史 `competition-rc1`（解引用 `6e9be39`）→已发布 `v0.2.0`（annotated object `ccaf0dc…` → `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`）。`competition-rc1` 之后到 `caa6932` 包含 5 个修复提交，非只有文档/CI；发布后本次回填仅 docs/README/ACCEPTANCE/tests，不改已发布源码/资产。
- 以后每个修复应继续独立小提交并附需求→修改→测试→复核证据；v0.2.0 已发布资产/tag 保持固定，后续问题另新版本，不修改历史或不实宣称全部验收完成。

反馈请通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)；涉及真实工程请先脱敏或提供本地脱敏诊断包。

---

**让 AI 的每一次改板，都有可复核的验收依据。**

#嘉立创EDA AI生态热身赛
