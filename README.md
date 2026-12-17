# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

[▶ 3 分 57 秒看真实操作](https://www.bilibili.com/video/BV1BFmozxEVS/) · [下载 Windows 便携版和源码](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) · [三分钟体验](docs/final/judges/JUDGES_3MIN.md)

从 [00:08 看 R1 采购冲突](https://www.bilibili.com/video/BV1BFmozxEVS/?t=8)，[01:02 看连接器位移](https://www.bilibili.com/video/BV1BFmozxEVS/?t=62)，或 [02:05 看真实键盘 BOM 与网表分歧](https://www.bilibili.com/video/BV1BFmozxEVS/?t=125)。

让 PCB 像软件一样拥有自动化测试。EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供**确定性硬件工程验收、设计约束回归和只读体检**：把工程师的设计要求写成声明式测试，对 `.eprj3` 工程独立计算 PASS / FAIL / INCONCLUSIVE，不靠模型自述。

#嘉立创EDA AI生态热身赛

> 参赛赛事：嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道（[赛事主页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)）。
> 许可证：[MIT](LICENSE) · 环境：Python 3.10+（核心零第三方依赖）· 仓库：[naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor)

## 当前版本状态

> **版本命名速查（`rc1` ≠ `competition-rc1`）：** RC1 = `0aef1b5`（tag `rc1`，历史基线）；RC2 = 候选 `c287c76`（历史版本，tag `rc2` 解引用到合并提交 `3d07c35`）；RC3 = `027030790f47238a6ea4ee0c93398bfb267fe8b6`（短写 `0270307`，tag `rc3`，历史基线）；**CC1 = `competition-candidate-1`**（当前参赛与交付版本，产品提交 `6e9be39155794273e3c28d58944543b904e54903`），以 **`competition-rc1`** 作为 GitHub Pre-release 标签。`competition-rc1` 是 CC1 的预发行标签，不是历史 RC1。

- **CC1（公开发行候选 `competition-candidate-1`）**：已通过独立技术验收（2026-12-17，基于冻结源码快照，实际执行 683 项离线测试 + 3 项官方格式集成测试 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**）。
- **CC1 已于 `competition-rc1` 预发行（Pre-release）**，对应提交 `6e9be39155794273e3c28d58944543b904e54903`。
- Windows 便携版、wheel、EDA 扩展与 Project REAL 资料包可从本页“下载”区的 Release 附件获取；下载后请核对[校验文件](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/SHA256SUMS.txt)。
- [Release rc3](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3) 及对应提交 `027030790f47238a6ea4ee0c93398bfb267fe8b6` 仅为历史基线；组件版本独立，见[版本关系](docs/final/product/VERSION_RELATIONS.md)。
- **[CC1 模型兼容性实测](docs/cc1-matrix/README.md)**：通过第三方渠道实测 7 家模型厂商，其中 6 家通过全部 4 项工程诊断任务。MiniMax 通过 3 项，详见[对象 ID 错误反例](docs/cc1-matrix/answers/minimax/M2.json)。
- 变更与修复清单见[发行说明](docs/RELEASE_NOTES.md)；许可与隐私审计见[法律与来源](docs/legal/THIRD_PARTY_LICENSES.md)。

## 下载（Pre-release 已发布）

CC1 当前以 **Pre-release** 形式提供，以下链接固定使用标签 `competition-rc1` 的 GitHub Release 附件地址；不依赖 `releases/latest/download/`（GitHub 的 latest 不包含 Pre-release）：

| 附件 | 下载 | SHA256 |
|---|---|---|
| Windows x64 便携版 | [EPRJ3-Doctor-Studio-Windows-x64.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip) | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| Python wheel | [eprj3_doctor-0.1.0-py3-none-any.whl](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3_doctor-0.1.0-py3-none-any.whl) | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f` |
| 嘉立创 EDA 扩展 | [eprj3-doctor_v0.3.1.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor_v0.3.1.eext) | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39` |
| Project REAL 证据包 | [Project-REAL-Evidence-v2.1.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/Project-REAL-Evidence-v2.1.zip) | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137` |
| CC1 公开源码 ZIP | [eprj3-doctor-competition-candidate-1-r3-public-source.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor-competition-candidate-1-r3-public-source.zip) | `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce` |
| 第三方许可审计包 | [licenses-3rd-party-r2.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/licenses-3rd-party-r2.zip) | `1716ab844731cd914c50e484d044df7d7ecbe07453e3415e0bb0ee2805659a6b` |
| 扩展独立许可伴随包 | [extension-license-companion-v0.3.1.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/extension-license-companion-v0.3.1.zip) | `1e0f55a23a48d1a5ca9b78f866e71e1634e240fcb268f5aae693cb545f5027ff` |
| 校验文件 | [SHA256SUMS.txt](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/SHA256SUMS.txt) | 见文件内容 |

## 10 秒理解：解决什么问题

AI 已经能改电路板，但「AI 说改好了」不等于真的改好了：

- 原理图改了，PCB 忘记同步；属性改了，底层器件库绑定没换；
- BOM 看着对，官方网表里的 PARTTYPE 还是旧型号；
- 常规体检没有新增错误，连接器却移动了 1.2 毫米，达到设计允许偏差的 24 倍，存在外壳装配风险；
- 更隐蔽的是「假修复」：删掉出错器件、关掉规则或篡改基线，让告警归零冒充修复。

EPRJ3 Doctor 把设计要求写成声明式测试，对真实工程做确定性验收；每次改板后重跑，像软件回归测试一样拦截非预期变化。

![EPRJ3 Doctor Studio 双画布对照：J1 连接器位移 1.200 mm 超出 0.050 mm 容差](docs/final/assets/candidate-dual-canvas.png)

*真实运行截图：左侧基线 / 右侧改版，J1 位移 1.200 mm > 容差 0.050 mm，`position_unchanged` FAIL；同时 `no_new_findings` PASS——**告警无新增 ≠ 设计正确**。*

## 30 秒看到真实证据

- **独立技术验收**：冻结源码快照 1281 文件；产品源码指纹 `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`、构建输入指纹 `a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`、验证样例指纹 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498` 均经独立复算一致。指纹按冻结快照/ZIP 原始字节计算；Git 检出按 `.gitattributes` 做 LF 规范化，详见[版本关系](docs/final/product/VERSION_RELATIONS.md)与[目标验收表](docs/final/product/ACCEPTANCE_TABLE.md)。
- **Project REAL 真实工程研究**：3 块真实开源板、6 条改版需求、10 次 AI 交付、首轮 85 条断言与官方客户端回读交叉核对。最有价值的发现：AI 改完电阻后原理图、PCB 属性、采购 BOM 均写成 4.7 kΩ，**但官方网表 PARTTYPE 仍是旧 1 kΩ 型号**；Doctor 独立定位该跨来源不一致风险。**T03 和 T06 的修改 AI 均已在原始报告主动披露旧绑定**；修复后回读一致只是局部绑定一致，**不等于整份工程严格验收 PASS**。详见 [Project REAL](docs/project-real/README.md)。
- **可复现案例**：连接器位移、R1 采购身份三方冲突、AI 假修复拦截，全部使用仓库内已署名的 MIT fixture 派生，不需要外部工程、EDA 客户端或模型 API。

## 60 秒找到你的入口

| 你是谁 | 入口 | 当前可用方式 |
|---|---|---|
| 普通用户 / 硬件工程师 | **Windows x64 便携版**：解压、双击、选择内置案例、理解问题、导出 HTML | SHA256 `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`；**已随 `competition-rc1` Pre-release 提供**；也可从源码构建，见 [Windows 构建说明](docs/final/windows/BUILD.md)。 |
| 嘉立创 EDA 专业版用户 | **原生扩展 v0.3.1**：客户端内只读检查当前 PCB / 物料一致性，点击问题定位器件 | 附件 SHA256 `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`；**已随 `competition-rc1` Pre-release 提供**；详见[安装指南](docs/final/extension/INSTALL_GUIDE.md)（含本地构建）。 |
| AI / 开发者 / CI | **Python CLI + MCP + Studio**：`pip install .`，13 个只读 MCP 工具，退出码接 CI | 当前即可从本源码使用，见下方 3 分钟体验。 |

> CC1 已作为 GitHub Pre-release 发布；扩展广场是否上架以发布说明为准。请始终用 SHA256 核对下载文件。

![Windows 便携版中文首页：打开工程、双版本比较、运行设计测试与三个内置案例](docs/final/assets/candidate-home.png)

![嘉立创 EDA 客户端内 EPRJ3 Doctor 扩展面板：R1 物料身份不一致与定位回读](docs/final/assets/ext-locate-r1.png)

## 3 分钟体验第一个案例

环境要求：Python 3.10+。**核心运行时零第三方依赖**；三案例和核心判定不需要 EDA 客户端、模型 API Key 或联网。**Git clone 需要网络**；源码安装 `pip install .` 需要构建依赖 `setuptools>=68.0`（离线新 venv 缺少它时会失败），而已下载的 wheel 可用 `pip install --no-index --no-deps <wheel>` 离线安装。按场景选择：

```powershell
# 方式 A：从源码体验三案例（Windows PowerShell；git clone 需要网络，pip install . 需要构建依赖 setuptools>=68.0）
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

```powershell
# 方式 B：已有 wheel 与公开源码附件时离线安装。wheel 本身不含 scripts；
# 需先解压 eprj3-doctor-competition-candidate-1-r3-public-source.zip 取得示例脚本。
# 假设 wheel 与源码 ZIP 已下载到当前目录。
Expand-Archive .\eprj3-doctor-competition-candidate-1-r3-public-source.zip -DestinationPath .
cd .\eprj3-doctor-competition-candidate-1
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps ..\eprj3_doctor-0.1.0-py3-none-any.whl
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

> Linux/macOS 将块内 `.\.venv\Scripts\python.exe` 换为 `.venv/bin/python`、`.\.venv\Scripts\eprj3-doctor.exe` 换为 `.venv/bin/eprj3-doctor`，并把 `..\` 改为 `../`。只安装 wheel 而不解压公开源码附件时，wheel 中没有仓库示例脚本；可改用 Windows 便携版内置案例，或用 venv 内显式路径 `.\.venv\Scripts\eprj3-doctor.exe check <你的工程>`（Linux/macOS 用 `.venv/bin/eprj3-doctor check <你的工程>`）。

`rc3_demo_prepare.py --out ..\rc3-demo` 只从仓库内署名的 MIT fixture 派生到仓库外独立目录（原始 fixture 只读）后退出；随后 `.\.venv\Scripts\eprj3-doctor.exe studio ...` 显式启动本地 Studio。浏览器打开 `http://127.0.0.1:8765` 后：

1. 点「运行测试」→ 整体 **FAIL**；
2. 点 **T001 失败** → 画布定位 J1，显示基线位置、位移箭头与容差（1.200 mm / 允许 0.050 mm，达到允许值的 24 倍）；
3. 注意 **T002 `no_new_findings` PASS**——常规体检没有新增错误，但设计约束被违反。

纯命令行路径（先验证设计测试，再显式启动 Studio）：

```powershell
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
# 预期：退出码 1；T001 position_unchanged FAIL（1.200 mm > 0.050 mm），T002 no_new_findings PASS

# 显式启动本地 Studio（Ctrl+C 或关闭窗口退出）
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json

# 无浏览器自动验证时可用独立端口（退出后该端口应释放）
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json --no-browser --port 13063
```

> 不要依赖全局 `eprj3-doctor` 命令：若未激活 venv，请始终写 `.\.venv\Scripts\eprj3-doctor.exe`（Windows）或 `.venv/bin/eprj3-doctor`（Linux/macOS）；也可用 `.\.venv\Scripts\python.exe -m eprj3_doctor.cli` 等价入口。 

## 三个可复现案例（命令与预期结果）

| 案例 | 运行 | 预期结果 |
|---|---|---|
| **① R1 采购身份三方冲突** | `.\.venv\Scripts\python.exe scripts\rc3_crossdoc_experiment.py` | A/B/C/D/control 是**人工受控改版**（不是自然 AI 失败实验）。A/B/C 均 FAIL（C 电气值 PASS 但采购规格 FAIL）；同步正确物料 `C25804 / 0603WAF1002T5E` 后 D **7/7 PASS**；control FAIL |
| **② 连接器位移** | `.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo` 后运行 `.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json` | 退出码 **1**；T001 `position_unchanged` FAIL（1.200 mm，容差 0.050 mm 的 24 倍）；T002 `no_new_findings` PASS |
| **③ 假修复拦截** | `.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-deleted --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json`；基线篡改反例见快速开始 | 删 R4 → 退出码 **1**（`no_new_findings` FAIL）；篡改基线 → **ERROR 退出码 2** 阻断 |

> 案例①的物料权威数据来自立创商城公开产品页 C23186 / C23189 / C25804，快照包含查询时间与内容哈希，判定过程不联网。
> 案例②的 1.2 mm 是最小演示数值；历史四层工程 `prompt-badge-4layer` 的 2.0 mm / 40 倍是另一套板卡与数据，两者不混用。**该四层工程的布局截图因上游许可不明确已从公开材料中移除。** 完整命令见[快速开始](docs/final/quickstart/QUICKSTART.md)，时间有限可看[评委三分钟指南](docs/final/judges/JUDGES_3MIN.md)。
>
> **假修复口径**：Windows 内置「AI 假修复」案例覆盖删除器件 → FAIL、关闭依赖规则 → INCONCLUSIVE、未经授权移动器件 → FAIL；**完整外部锚保护下的基线篡改 → ERROR 退出码 2 是单独的受控测试**（见快速开始 4.3），不在 Windows 内置三反例中。

![R1 跨文档对照面板：原理图、PCB、BOM 与权威物料规格](docs/final/assets/studio-crossdoc-panel.png)

## 安装与使用

### 安装方式与 venv 路径

| 方式 | 前提 | 离线可行性 | 命令要点 |
|---|---|---|---|
| 冻结 wheel | 已有 `eprj3_doctor-0.1.0-py3-none-any.whl` | **可用 `--no-index --no-deps` 离线安装** | wheel 本身不含示例脚本；需解压公开源码附件取得 `scripts/` |
| 源码安装 | `git clone` 与构建依赖 `setuptools>=68.0` | clone 需网络；离线新 venv 缺构建依赖时 `pip install --no-index .` 会失败 | 联网或准备本地 wheelhouse 后 `pip install .` |
| 运行核心/三案例 | 已安装 wheel 或源码可导入 | 不需要 EDA、API key 或网络 | `--offline` 测试与物料快照不联网 |

Windows PowerShell（源码安装；需要网络或含 `setuptools>=68.0` 的本地 wheelhouse）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
```

Windows PowerShell（已有 wheel，离线安装；wheel 本身不含仓库示例脚本）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps .\eprj3_doctor-0.1.0-py3-none-any.whl
.\.venv\Scripts\eprj3-doctor.exe --version
```

Linux/macOS 的等价路径为 `.venv/bin/python` 与 `.venv/bin/eprj3-doctor`：源码安装用 `.venv/bin/python -m pip install .`，离线 wheel 安装用 `.venv/bin/python -m pip install --no-index --no-deps ./eprj3_doctor-0.1.0-py3-none-any.whl`。

也可先激活 venv（Windows `.\.venv\Scripts\Activate.ps1`；Linux/macOS `source .venv/bin/activate`），但本页命令默认使用 venv 内 Python/CLI 的相对路径，避免误用到全局旧包。

常用命令（激活 venv 后；未激活则替换为上述 venv 内路径）：

```bash
eprj3-doctor check <工程目录>                 # 只读离线体检
eprj3-doctor baseline create <工程目录> -o baseline.json
eprj3-doctor spec init <工程目录> -o design-tests.json --designator J1 --lock position --baseline baseline.json
eprj3-doctor test <工程目录> --spec design-tests.json --baseline baseline.json
eprj3-doctor studio <工程目录> --compare <修改后> --spec design-tests.json --baseline baseline.json
eprj3-doctor mcp                             # stdio MCP 服务器，13 个只读工具
```

`test` / `regression` 退出码：0=PASS、1=FAIL、2=规格或用法错误、3=无 FAIL 但有 INCONCLUSIVE/ERROR。完整命令与 CI 接入见[快速开始](docs/final/quickstart/QUICKSTART.md)与 [MCP 说明](docs/MCP.md)。

### Windows 便携版

候选包为免安装 onedir + ZIP，双击 `EPRJ3 Doctor Studio.exe` 即用，内置采购物料、连接器偏移、AI 假修复三个案例。可从上方 Release 附件下载，或从源码构建：

```powershell
pwsh -File packaging\windows\build.ps1 -BuildTag competition-candidate-1
```

构建依赖与步骤见 [Windows 构建说明](docs/final/windows/BUILD.md)。未在一台无开发环境的新 Windows 上重新做干净验证；此前的本机 WebView2 DOM 回归 74 项 0 失败已通过独立验收，仍需如实看待这一环境边界。

> 冻结 ZIP 内的 `CANDIDATE.txt` 是验收前构建时生成的，仍保留“待独立技术复验、尚未公开发布”历史字样；这不影响功能或哈希。当前验收结论与发布状态以[目标验收表](docs/final/product/ACCEPTANCE_TABLE.md)和[发行候选说明](docs/final/release/RELEASE_CANDIDATE.md)为准。为保持冻结附件不变，没有修改该文本。
> **构建设置披露**：同一冻结 ZIP 内的 `_internal/_build_info.json` 记录该二进制从历史 RC3 基线 `0270307…` 的工作树构建，`working_tree_dirty=true`（14 个修改文件、2 个未跟踪路径），实际输入指纹为 `9aaaac…`。因此 Release 附件哈希只能证明发布物未被替换，不能据此声称二进制由 `competition-rc1` 标签洁净重建；后续发行应以洁净标签重建并更新包内元数据。

### 嘉立创 EDA 原生扩展

`eprj3-doctor_v0.3.1.eext` 已随 `competition-rc1` Pre-release 提供；本地构建在 `extensions/lceda` 执行 `npm install && npm run build`（Node ≥ 20.17.0）。客户端内通过「高级 → 扩展管理器 → 导入」安装，随后在已打开的 PCB 文档上运行检查。扩展是只读的 **TypeScript 轻量检查子集**，不包含完整 18 种断言与 v2 完整信任锚，不替代完整 Python 引擎与官方 DRC。详见[安装与使用](docs/final/extension/INSTALL_GUIDE.md)与[已知局限](docs/final/extension/KNOWN_LIMITATIONS.md)。

## 核心能力

- **声明式硬件设计测试**：18 种内置断言，覆盖器件存在、数量、标称值、属性、封装、位置、板框、焊盘网络、禁删、禁增问题、焊盘距离、网络线宽、走线长度、过孔增量、跨文档标称值一致、采购身份一致、权威物料规格与引脚网络一致。
- **五态判定与 CI 门禁**：PASS / FAIL / INCONCLUSIVE / ERROR / SKIP；聚合优先级 FAIL > ERROR > INCONCLUSIVE > PASS，INCONCLUSIVE 绝不当 PASS。
- **基线完整信任锚**：v2 基线包含 `full_semantic_sha256` 与外部独立绑定，拦截合法基线替换、删除内部摘要、重算内部摘要与降级 schema；旧基线/旧规格迁移未决时明确阻断。
- **工程语义 Diff 与假修复拦截**：稳定 finding ID；删器件、关规则、换配置、未授权移动一律 FAIL 或 INCONCLUSIVE。
- **Studio 本地可视化工作台**：仅监听 `127.0.0.1`，不上传工程；真实 PCB 画布、双画布同步对照、失败定位、约束锁定与单文件 HTML 报告导出。
- **离线体检规则**：悬空网络、位号、封装、丝印、线宽、BOM、跨文档位号、板框与有限范围 DFM 预检查。
- **MCP 13 工具**：只读接入 AI 宿主与自动化流程。
- **零第三方 Python 运行时依赖**：核心仅用标准库，Python 3.10+，离线运行。

## 架构与技术边界

Windows 工作台和 Python CLI/MCP 使用确定性核心；EDA 原生扩展在编辑器内执行 TypeScript 轻量检查子集。

**离线静态预检查不替代投板前完整官方 DRC 与制造商审查**；不保证完整电气正确性，不做完整电路仿真，仅支持已验证的嘉立创 EDA 专业版 V3 文件夹工程（`.eprj3`）。完整清单见本页[已知局限](#已知局限)；早期 RC3 的历史边界另见 [RC3 已知限制](docs/rc3/KNOWN_LIMITATIONS.md)。

## Project REAL：真实工程研究与诚实结论

在 3 块真实第三方开源板（GPS 记录器 / STM32 小键盘 / ESP32-S3 开发板）上提出 6 条真实改版需求，让 AI 以官方 CLI Skill 为主修改，再由冻结版 Doctor 独立验收并用官方客户端回读：

- 首轮 85 条断言：原核心 65 PASS / 15 FAIL / 5 INCONCLUSIVE；新核心复跑 75 PASS / 8 FAIL / 2 INCONCLUSIVE；十次整体验收均未通过。
- **T03 / T06**：T03 中 AI 改完电阻后，原理图、PCB BOM 均写 4.7 kΩ，官方 PCB 网表 PARTTYPE 仍为旧 1 kΩ 型号；T03 与 T06 的修改 AI 均已在原始报告主动披露旧库绑定。Doctor 独立定位跨来源一致性风险；修复后回读一致只是局部绑定一致，**不等于整份工程严格验收 PASS**。
- **T02** 机械目标完成但新增官方 DRC 违规；**T05** 新增电路完成但仍有官方 Netlist Error；**T04** 板关联丢失根因是原理图板归属丢失，不归因于 ID 重编号。
- Doctor 自身的误报与产品缺陷逐项记录；A/B 时间证据不足，不宣称「让 AI 快两倍」；文件级验证不等于实物电气验证，未打样、未上电。

完整数据、离线交互报告、复现方法与已知局限见 [Project REAL](docs/project-real/README.md)。第三方原始工程不随仓库分发，复现按来源 URL + 固定 revision 获取；许可证与再分发边界见[第三方许可审计](docs/legal/THIRD_PARTY_LICENSES.md)。

## 已知局限

- 离线 DFM 是有限几何范围预检查，不替代完整官方 DRC；需要官方 DRC 结论时必须真实调用客户端并存证。
- 仅支持已验证的专业版 V3 文件夹工程；云端工程、2.x 格式、加密变体与全部 EDA 格式不覆盖。
- 器件外形为焊盘推导包围盒，不是精确装配外形；曲线板框 → INCONCLUSIVE；铺铜与完整引脚级网表映射未覆盖。
- 采购权威判定首版仅覆盖冻结快照内 3 条贴片电阻（C23186 / C23189 / C25804）；其余「待核实」，不猜测电气参数。
- 扩展为 TypeScript 轻量检查子集，仅覆盖部分规则，不包含完整 18 种断言与 v2 完整信任锚；尚未提供 Windows 便携版与扩展的正式完整端到端联动（`companion/` 仅为原型）。
- [CC1 实测](docs/cc1-matrix/README.md)仅覆盖给定体检报告的诊断与建议。厂商依据渠道返回的模型名归类，输出上限因模型而异；结果不代表通用准确率或官方认证。
- 历史口径（与 `docs/compat-manifest.json` 一致）：RC2 历史基线共 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）；这些历史结果仅适用于当时版本，不计入当前版本。
- 干净 Windows 10/11 虚拟机端到端实测未完成；既有 74 项回归在本机 WebView2 环境运行。
- 项目没有承诺完整电路仿真，也没有把展示材料宣称为可复刻全部十组 Project REAL 实验的数据包；公开资料只包含可合法分发的报告、来源索引与获取方法。

## 第三方来源与许可

- 项目自有代码以 [MIT](LICENSE) 许可。
- 内置演示 fixture `typec-breath-led` 来自 [linxi27667/agent-eda-flow](https://github.com/linxi27667/agent-eda-flow)（MIT，Copyright (c) 2026 Jeason Liu / linxi27667，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`），许可全文见 `tests/fixtures/typec-breath-led/NOTICE.md`。固化的 NOTICE 中旧组织名为历史记录，实际远端以本处为准。
- 其余官方示例 fixture、Windows 构建期依赖、EDA 扩展模板与 Project REAL 第三方工程分别适用各自许可证或仅提供来源与获取方法。逐项审计、待作者/法务确认事项见[第三方许可审计](docs/legal/THIRD_PARTY_LICENSES.md)。
- 物料快照为立创商城公开产品页的事实性参数引用，标注来源 URL 与查询时间。
- 隐私与打包检查记录见[公开材料来源说明](docs/legal/PRIVACY_AND_PROVENANCE.md)。

## 真实开发记录

公开提交历史：[naixi000777/eprj3-doctor commits](https://github.com/naixi000777/eprj3-doctor/commits/main)。

- RC1（`0aef1b5`）→ RC2（`c287c76` / tag `3d07c35`）→ RC3（`027030790f47238a6ea4ee0c93398bfb267fe8b6`，tag `rc3`）→ Windows 便携版迭代 → EDA 扩展 v0.2.x–v0.3.1 → Project REAL 证据 → 统一参赛候选。
- 历史 RC3 首页原样保留在[固定 commit permalink](https://github.com/naixi000777/eprj3-doctor/blob/027030790f47238a6ea4ee0c93398bfb267fe8b6/README.md)。
- 本次公开发行没有重写 Git 历史、没有伪造提交。

反馈请通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues) 提交；涉及真实工程时请先脱敏，或提供本地生成的脱敏诊断包。

---

**让 AI 的每一次改板，都有可复核的验收依据。**

#嘉立创EDA AI生态热身赛
