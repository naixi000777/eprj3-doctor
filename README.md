# EPRJ3 Doctor Studio

**AI 帮你改板，Doctor 帮你验板。**

把 PCB 验收变成可执行的确定性测试：对嘉立创 EDA 专业版工程做离线体检、声明式测试、基线与改版回归，用 `PASS / FAIL / INCONCLUSIVE`、规则、位号和坐标定位说话，不靠模型自述。

> 主产品 **Studio v0.3.1（未签名预发行）** · 独立原生扩展 **v0.3.3** · 自研代码 MIT · Python 3.10+ · 核心检查零第三方依赖、无需模型 API Key。

**快速入口：** [30 秒安装](#30-秒安装) · [三个可运行案例](#三个可直接运行的案例) · [Studio 截图](#studio-截图真实工程上真的看得见点得中) · [演示视频](#演示视频) · [赛事逐项对照](#立项目标--已实现功能--限制) · [模型兼容实测](docs/MODEL_COMPATIBILITY.md) · [验收表](ACCEPTANCE.md)

## 30 秒安装

要求 Python 3.10+。在 PowerShell 中从源码安装并检查版本：

```powershell
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --version
# 实际输出：eprj3-doctor 0.3.1
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` / `.eprj3-doctor.exe` 换成 `.venv/bin/python` / `.venv/bin/eprj3-doctor`。离线安装可使用[已发布的 v0.3.1 wheel](docs/RELEASE_STATUS.md)，在全新 venv 中执行 `pip install --no-index --no-deps .\eprj3_doctor-0.3.1-py3-none-any.whl`。

## 三个可直接运行的案例

在克隆仓库根目录、完成上面的安装后直接执行。以下退出码与输出已用公开 **v0.3.1 CLI** 实跑。

| 案例 | 一条命令 | 你会看到 | 退出码 |
|---|---|---|---:|
| 正常板：通过 | `eprj3-doctor check tests\fixtures\good-board\project --no-color` | 0 个问题；`覆盖率: FULL`；文档 50/50 | **0** |
| 坏板：重复位号 + 多余器件 | `eprj3-doctor check tests\fixtures\dup-refdes\project --no-color` | 3 个 error：`E002` 位号 R1 重复×2、`E005` PCB 元件 R2 在原理图无对应；`FULL` | **1** |
| 坏板：严格模式下 warning 阻断 | `eprj3-doctor check tests\fixtures\typec-breath-led --strict --no-color` | 0 error、9 warning，均为 `W001` 丝印压焊盘；`FULL` | **1**；不加 `--strict` 为 **0** |

<details>
<summary>展开：三个案例的实际输出要点</summary>

1. `good-board`：`总问题: 0 (error=0, warning=0, info=0)`，`覆盖率: FULL (unknown=0, skipped=0, warnings=0; 文档 50/50)`。
2. `dup-refdes`：`总问题: 3 (error=3, warning=0, info=0)`；两条 `[ERROR][E002] 原理图位号 'R1' 重复出现 2 次（页 P1）`，一条 `[ERROR][E005] PCB 元件 R2 在原理图中没有对应器件`。
3. `typec-breath-led --strict`：`总问题: 9 (error=0, warning=9, info=0)`，逐条给出 `[WARNING][W001] 丝印 'J1' 压到焊盘 J1:1` 等对象；同一工程不加 `--strict` 仍有 9 条 warning，但退出码为 **0**。

</details>

**为什么值得看：** 它区分真实错误、严格 CI 门禁和无法验证。例如关掉规则或使用不匹配的基线时，会得到 `INCONCLUSIVE / config_changed`，而不是绿色通过。声明式测试、基线与假修复回归见[验收表](ACCEPTANCE.md)与[发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)。

## Studio 截图：真实工程上真的“看得见、点得中”

![EPRJ3 Doctor Studio v0.3.1 打开 RealPassKeyBand：画布 50 器件 / 219 焊盘 / 734 走线，右侧检查器显示选中 SW2:3 的真实 POLYGON 外接框](docs/assets/studio-v031-realpass.png)

*Studio v0.3.1 在真实 Chrome 中打开 RealPassKeyBand，未裁剪。v0.3.1 修复旧版过滤独立焊盘、把原生 `POLYGON` 画成小点/退化外接框的问题：画布恢复 219 焊盘（含 14 个独立焊盘）；选中 SW2:3 可见 8 顶点线性多边形和 1.300 mm × 1.050 mm 外接框，BAT+ 独立焊盘可点中并显示无器件归属。*

这是几何显示、命中与检查器的修复，不是说该真实板被修好：Studio 对 RealPassKeyBand 的体检仍如实显示 175 个 error、63 个 warning 等原始结果。更多对照见[多边形放大截图](docs/assets/studio-v031-polygon-detail.png)与[验收记录](ACCEPTANCE.md)。

## 演示视频

**公开演示视频：[EPRJ3 Doctor 实机演示（Bilibili）](https://www.bilibili.com/video/BV1zvUbzQELu)** · 4 分 37.57 秒 · 1080p H.264/AAC · 中文字幕。

> **视频简介：** AI 改完 PCB 说“已修复”，这句话本身不是证据。EPRJ3 Doctor 把验收做成可重复的确定性检查，用 `PASS / FAIL / INCONCLUSIVE` 和规则、位号、坐标、文件定位说话。本片用公开的 Studio v0.3.1 实跑好板、坏板与 warning 严格门禁，在真实 Chrome 中演示 219 焊盘、原生多边形与独立焊盘定位；同时区分独立扩展 v0.3.3 的限定实机证据与主产品版本，不把扩展素材说成本次新录交互。核心检查离线、无需模型 API Key，不修改被检查工程；它不替代完整官方 DRC/DFM、电气验证或打样签核。`INCONCLUSIVE` 的触发条件与判别见验收表，未纳入本片录制范围。真实仓库与可重跑入口见文末。
>
> #嘉立创EDA AI生态热身赛

录制规格、内容与证据范围见[验收表 D 节](ACCEPTANCE.md#d-发布后仍未做--保留边界)。

## AI 深度：嵌入官方 easyeda-cli-skill 工作流

让 AI 负责生成与修改，让确定性程序守门：**`easyeda-cli-skill` 生成/更新工程 → 等待落盘 → Doctor 验收 → 门禁 PASS 后才导出 Gerber/BOM/贴片坐标**；接入信号、参考脚本与尚未实跑的部分见[官方 CLI 集成指南](docs/INTEGRATION_EASYEDA_CLI.md)。

## 立项目标 ↔ 已实现功能 ↔ 限制

| 立项目标（赛事口径） | 已实现；核验入口 | 限制 / 不宣称 |
|---|---|---|
| **能装、能跑、能看懂**：面向硬件开发者的确定性验收工具 | 公开 v0.3.1 未签名预发行；30 秒安装、三案例实际退出码；Studio 在真实 Chrome 的真实工程上可选中并定位对象；[验收表](ACCEPTANCE.md) | 两 EXE 未签名；没有正式稳定版、独立干净 Windows VM 验收或第三方认证。 |
| **验收不是模型自说自话**：规则、声明式测试、基线与修订回归 | 确定性 JSON/文本报告与源码定位；`PASS / FAIL / INCONCLUSIVE` 不混用；`regression` 在规则被关闭时判 `config_changed`；[已知限制](docs/KNOWN_LIMITATIONS.md) | `FULL` 只表示输入无损识别；有限规则不是完整官方 DRC/DFM、电气或仿真验证，不能替代打样签核。 |
| **AI 深度与可验证集成**：模型参与诊断，工具负责判定 | 可选 `--ai-report` 接 OpenAI 兼容接口；v0.3.1 本轮 **7 家厂商、7 个模型、28 次真实调用核心通过**，含逐次脱敏日志、过程台账、28 份原始回复、接口实际返回的 8 份推理原文与质量备注，见[模型兼容实测](docs/MODEL_COMPATIBILITY.md)；其他模型并不因此自动保证兼容 | 模型质量备注须一并阅读；推理记录仅含接口返回的字段，不补写隐藏思维过程。与官方 CLI 的生成→验收入口见[集成指南](docs/INTEGRATION_EASYEDA_CLI.md)，该指南未提交上游，端到端制造导出未取得实跑回执，属参考方案。 |
| **贴进嘉立创 EDA 的真实工作台**：只读检查与证据联动 | 独立扩展 v0.3.3 修复 M9/C10，与当前 Python 核心 33/33 语义一致；本机 V4.1.123 完成导入启用、单工程检查和一次 C1 定位回读，见[实机证据](extensions/lceda/docs/evidence-v0.3.3/README.md) | 单机、单版本、单工程限定冒烟；轻量只读子集，不是全功能矩阵、扩展广场上架或完整核心替代。 |
| **可信修复与可复现交付**：不靠删除换绿、不藏失败 | 假修复/无效目标/非授权范围有独立语义；安全动作副本输出或备份；公开 wheel、ZIP、源码和扩展附件带校验和；可复现实跑与脱敏归档见[证据入口](evidence/README.md) | 自动修复仅为窄范围实验能力；Project REAL 属内部研究、不可全量复现，正式最终 JSON 待产出；外部采用和社区传播尚未开展。 |

## 诚实边界

- **成熟度：** v0.3.1 是未签名预发行，不是正式稳定版、签名版或独立第三方认证；扩展 v0.3.3 的实机验证仅限已披露的冒烟范围。
- **验证范围：** `FULL` 不等于电气正确或可制造；有限规则不替代完整官方 DRC/DFM、电气验证、仿真或打样签核，自动修复只属窄范围实验能力。
- **实测与来源：** 模型兼容只引用[本轮 v0.3.1 实测](docs/MODEL_COMPATIBILITY.md)及其质量备注；Project REAL 是内部研究、不可全量复现，正式最终 JSON 待产出。
- **历史不称清零：** 旧 tag、Release 与附件保持冻结；旧样例许可/隐私事项（如 v0.2.1 当时 11 个旧派生目录、265 个文件）未撤回、不称已清偿，见[历史归档](docs/history/README.md)。

完整限制清单、第三方工程和隐私边界见[已知限制](docs/KNOWN_LIMITATIONS.md)；精确哈希、CI run、已做/未做逐项台账见[验收表](ACCEPTANCE.md)与[版本状态页](docs/RELEASE_STATUS.md)。

## 赛事话题与许可

本项目参加嘉立创「AI 驱动硬件开发工具生态热身赛」工具生态赛道：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem>。

**#嘉立创EDA AI生态热身赛**

自有代码采用 [MIT License](LICENSE)；第三方样例、扩展与商标遵循 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 及各自随附声明。历史版本见[历史归档](docs/history/README.md)。

**让 AI 的每一次改板，都有可复核的验收依据。**
