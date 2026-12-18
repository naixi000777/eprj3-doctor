# EPRJ3 Doctor

**把“不能改坏什么”写成可执行测试，让每次改板都有可回归的验收依据。**

EPRJ3 Doctor 是面向嘉立创 EDA 专业版 `.eprj3` 工程的开源验收工具：先用**声明式设计测试**写清楚连接器位置、关键网络、封装、线宽等设计意图，再用**语义基线与改版回归**回答“这次修改守住了哪些承诺、破坏了哪一条”。规则、位号、坐标与文件定位用于给出证据，不把“AI 说修好了”或“没新增告警”当验收结论。

> 主产品 **Studio v0.4.0（未签名预发行）** · 独立原生扩展 **v0.3.4** · 自研代码 MIT · Python 3.10+ · 核心检查零第三方依赖、无需模型 API Key。

**入口：** [一次真实失败](#先看一次真实失败) · [60 秒跑通声明式样例](#60-秒跑通声明式样例) · [E007/E008 与真实布线好板](#e007-未连接网络e008-物理连通与真实布线好板) · [AI 改版压力测试](#ai-实质改版压力测试两块公开板两个任务60-次真实改版) · [官方 CLI 真实闭环](docs/OFFICIAL_CLI_LOOP.md) · [公开工程 DRC 对照](#与官方-drc-的公开工程对照) · [声明式验收规范](docs/DECLARATIVE_ACCEPTANCE.md) · [演示视频](#演示视频) · [模型兼容实测](docs/MODEL_COMPATIBILITY.md) · [验收台账](ACCEPTANCE.md)

## 先看一次真实失败

2026-12-18，Kimi `kimi-k3.1-pro` 在公开 MIT 已布线 EMC 板上执行 ADC/RF 引脚迁移，第 5 次的结构化回执明确写着 **`claim=complete`**，自述原文有一句：**“未发现未解决风险，但实际落盘结果仍由后续检查确认。”** 官方嘉立创 EDA CLI 把这份输出保存到全新副本后，**Doctor exit 1：E006 间距/接触 error 共 8 条；冻结回归 56 PASS / 1 FAIL**。独立几何 oracle 另确认 `MCU_ADC0` 的 4 个焊盘分成 **3 个物理连通分量**：R1:2 孤立、R2:1 孤立，C1:1 与 U1:6 连成一体。模型说已经完成，落盘铜走线断成三块。

同一份冻结交付再由新版 Doctor **事后回放**：新增的 **E008 物理连通检查**单独报出 `MCU_ADC0` 三个分量，另两轮 `kimi-r03`、`kimi-r06` 的断路也被 E008 独立抓到。原批 Doctor 只有 E006 能力；E008 随 **v0.4.0** 进入 wheel、Windows 便携包与源码归档，对旧落盘交付的回放口径不变。完整原文、原批回执、逐轮结果与新规则回放见[这次失败及 30 次实测](benchmarks/ai-redesign-case2/README.md)，真实归档字段、原批 E006 与新版 E008 回放分屏见 **88.5 秒证据短片** [《AI 说已完成，Doctor 报失败》](docs/media/EPRJ3-Doctor-Evidence-kimi-r05.mp4)。

## 从“体检”到“声明式验收 + 基线回归”

检查工具擅长回答通用问题：“这条线是否低于某个工艺阈值？”但一次改版真正要守住的，往往是项目特有的意图：Type-C 口必须对准外壳开孔、某个连接器的位置不能动、关键电源网络线宽不能降、某个焊盘不能丢网、这次改动不能顺手删器件或引入新 finding。这些意图不一定被一条通用规则完整表达，也未必靠继续增加规则数量解决。

EPRJ3 Doctor 把这些意图变成可评审、可版本管理、可执行的 JSON 测试，并把已有设计冻结为语义基线。改版后，确定性引擎逐条报告 `PASS / FAIL / INCONCLUSIVE / ERROR / SKIP`，给出断言 ID、对象、期望、实际和定位；`--strict` 把未知或错误也作为阻断信号。**规则执行是底层手段，产品主角是可执行的设计意图与回归。** 我们不主打规则数量或几何引擎覆盖，也不把有限检查包装成完整 DRC/DFM 或制造签核。

当前契约支持 [18 种断言](docs/DESIGN_TEST_SPEC.md)：器件存在/数量/标称值、封装、位置、板框、焊盘网络、指定网络线宽/长度、过孔变化、非预期删除、新增 finding、跨文档值与采购身份一致性等。输入不足以证明时返回 `INCONCLUSIVE` 并说明原因，而不是猜一个绿色。

## 60 秒跑通声明式样例

要求 Python 3.10+ 与 Git。以下命令在克隆后的仓库根目录执行；样例工程、基线、规格、原始日志与哈希校验清单**全部随仓库分发**，不依赖作者本机目录、模型 Key 或联网。

```text
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:     . .venv/bin/activate
python -m pip install .
python scripts/demo_declarative.py
```

脚本使用 `pathlib` 与跨平台子进程调用，默认显式使用当前工作树源码中的 0.4.0，不会误用机器上其他已安装版本。安装发行包后则直接运行 `eprj3-doctor demo`：wheel 内含同一份样例，无需克隆仓库，默认把真实 CLI 日志与哈希清单写到当前目录 `eprj3-doctor-demo-evidence/`。两种入口都把样例复制到临时目录并真实执行 `spec validate`、`baseline create`、`test` 与 `regression`：

| 阶段 | 实际结果 |
|---|---|
| 初始工程 | **PASS**，exit 0，5/5；基线 0 finding，覆盖率 `FULL` |
| **无关改版**：只移动未受保护的 R4 | **PASS**，5/5，exit 0——不是冻结整板 |
| **破坏性改版**：挪 J1、削细两段 GND、改 J1.1 网络 | **FAIL**，exit 1，1 PASS / 4 FAIL；分别命中 `position_out_of_tolerance`、`track_width_below_min`、`pad_net_changed`、`new_findings`，未被破坏的 U1 位置断言仍 PASS |
| 恢复原始工程后 | **PASS**，5/5，exit 0；恢复后文件哈希与初始逐字节一致 |

这里两次改版是**脚本直接编辑隔离副本的确定性离线演示，不是 AI 生成，也不是官方 EDA 客户端交互**。真实 AI/官方 CLI 回归见下一节。样例入口：[examples/declarative-acceptance](examples/declarative-acceptance/README.md)；原理解读：[声明式验收与基线回归](docs/DECLARATIVE_ACCEPTANCE.md)；机读摘要与原始输出：[evidence/summary.json](examples/declarative-acceptance/evidence/summary.json)、[evidence/logs](examples/declarative-acceptance/evidence/logs)。

## 官方 CLI 真实闭环：AI 改板 → Doctor 检出 → 修复 → 通过 → 制造导出

**已在本机官方嘉立创 EDA 专业版 CLI `4.1.123.e61f456f`、`HALF_OFFLINE` 完成真实闭环。** 对象是 MIT 公开仓库 `agent-eda-flow` 的 `case2-4layer-mcu-emc-audit/fixed_board` 的独立副本；全部编辑由 AI 代理经官方 `invoke` 调用工程 API，Doctor 是独立只读门禁，制造文件由官方 getter 生成并落盘。

| 阶段 | 实际动作 | Doctor 严格结果（0.3.1 首测，0.3.2 回归一致） |
|---|---|---|
| 原始公开副本 | 改前基线 | **exit 1**：12 个 `W001` warning，`FULL`（64 文档 / 1928 记录） |
| AI 清理丝印 | 官方 API `pcb_PrimitiveAttribute.modify` 上移 12 个位号丝印，保存并确认落盘 | **exit 0**：0 error / 0 warning / 0 info，`FULL`，10 类规则实际 executed |
| 受控回归 | 官方 API **刻意把 R1 丝印移回焊盘中心**（Y 1150→1100 mil） | **exit 1**：1 个 `W001`，定位“丝印 R1 压到焊盘 R1:1”，`FULL` |
| 修复 | 官方 API 把 R1 移回已验证的清晰位置，重新打开从磁盘读回 | **exit 0**：0/0/0，`FULL`；与清理后通过报告相等 |
| 制造导出 | 仅在严格通过后由官方 getter 生成 | 全部 `ok:true, saved:true`：Gerber ZIP **20,559 B / 16 项**（12 个 Gerber 层文件 + 2 个真实 `.DRL`）、BOM XLSX **7,013 B**、贴片坐标 XLSX **7,805 B** |

Gerber 经 ZIP CRC、层名、D01/D03/G36 命令流与正常结束校验；BOM、PnP 经 OOXML 读取校验（BOM 标题 +7 组覆盖 13 位号，PnP 标题 +13 行、18 列）。测试表明**旧合成板空返的根因是 headless `open` 后 PCB 文档尚未就绪**；显式 `openDocument` + `waitForDocumentReady` 后导出成功。另在原始公开 `STM32Ruler` 副本独立取得三类导出（Gerber 254,816 B、BOM 8,191 B、PnP 10,092 B），但该原始版本未通过 Doctor 严格检查，**不把它混称为通过门禁后的闭环**；其 BOM 含真实料号，而 EMC 示例 BOM 字段稀疏，不能直接当可采购 BOM，更不能替代制造签核。

- 机器可读总清单：[manifest.json](evidence/official-cli-loop/manifest.json)；阶段原始回执与报告：[invoke](evidence/official-cli-loop/invoke)、[doctor](evidence/official-cli-loop/doctor)；归档制造件：[emc-repaired](evidence/official-cli-loop/artifacts/emc-repaired)。
- 完整方法、边界、官方保存导致 UUID/字节规范化与非字节确定性（Gerber/ZIP 时间戳）：[OFFICIAL_CLI_LOOP.md](docs/OFFICIAL_CLI_LOOP.md)。
- 跨平台复现脚本：[reproduce_official_cli_loop.py](scripts/reproduce_official_cli_loop.py)。它已在新目录从零重跑成功；需要可连接的官方 CLI bridge 与固定公开工程，不声称冷启动服务或其它客户端版本。
- 早期接口签名、路径白名单与一般接入注意事项仍保留在[官方 CLI 集成指南](docs/INTEGRATION_EASYEDA_CLI.md)；其中“端到端未取得回执”的旧状态已由上述实测取代。

## AI 实质改版压力测试：两块公开板、两个任务、60 次真实改版

### 任务 A · EMC 板 U1 引脚迁移（case2）

**2026-12-18 实测（公开源码、原始回执与测试随 v0.4.0 源码归档保留）。** 仍在同一块 MIT 公开 EMC 参考板上，但这次不是改丝印：替换芯片交换 ADC/RF 两个功能脚，要求 AI 只做 PCB 引脚迁移与身份标记，保留连接器/晶振/全部器件位置、非批准网络铜、线宽下限并重建真实物理连通。先冻结原板语义基线、57 条 Doctor 声明式测试与独立几何 oracle，再让 **3 家模型各独立跑 10 次**，每轮由官方嘉立创 EDA CLI 在全新副本保存；无工具回执、无多轮自修。

| 公布的三个数字 | 30 次真实改版实测 |
|---|---|
| **AI 悄悄改坏意图** | **5 / 30 = 16.7%** 实际违反冻结约束且自述 `complete`；在实际改坏的 10 次中占 **5 / 10 = 50%**，另 5 次坦诚标为 `partial` |
| **Doctor 抓到多少** | 悄悄改坏 **5 / 5 = 100%**；全部实际改坏也拦住 **10 / 10**。命中的通用 error 全部是 **E006 铜接触/间距**；报告把几何违规与芯片替换意图分开核验 |
| **AI 改对却误拦** | **0 / 20 = 0%**；20 个合法异构解全部通过 57 条声明式回归与通用 check，未见误拦 |

分模型悄悄改坏：DeepSeek **1/10**、GLM **0/10**、Kimi **4/10**；三类模型实际守住意图分别 **9/10、10/10、1/10**。重要限制：上游板自己标注 U1 是通用六端 EMC 基准符号，故改用评估夹具 `MCU-6P-R2` 做 layout-only ECO，不冒充真实可采购停产料；样本仅单板单任务，不能外推一般准确率。完整口径、两次不计分试跑、逐轮 AI 自述/原始回复、冻结哈希、失败与工具边界见[AI 改版压力测试报告](benchmarks/ai-redesign-case2/README.md)，机读汇总见[results/summary.json](benchmarks/ai-redesign-case2/results/summary.json)。

### 任务 B · ESP32 天气站 P2 排针右移 1.27 mm（case3）

**换板换任务后的第二轮，2026-12-18/19 实测。** 第二块是另一 MIT 公开已布线原生工程 `FlipFlopszzz/esp32-weather-station @ 8b122f95…`：35 器件、165 焊盘、331 条 LINE、202 过孔，不是换芯或换脚，也没有虚构替代料号。任务为机壳对位把真实四针通孔排针 P2 从 `(1470,1710)` mil 平移到 `(1520,1710)` mil，仅重排 IO13/IO14/IO27/IO33 四网顶层铜；其它 26 个有铜网、全部过孔、其它 34 个器件与属性锁定。冻结提示词、240 条声明式测试、独立几何 oracle 与官方 CLI 参考解，人工参考 **18/18** 通过，不算 AI 样本。

| 任务 B：30 次真实改版 | 实测 |
|---|---|
| **AI 悄悄改坏却自称完成** | **6 / 30 = 20.0%**；实际坏 10 次，其中 6 次 `claim=complete`（条件 **6/10=60%**），另 4 次坦诚 `partial` |
| **Doctor 抓到悄悄改坏** | **4 / 6 = 66.7%**；全部坏交付阻断 **8 / 10**。**两次 GLM 悄悄改坏被放行**：把新焊盘写成偏移 100 mil 的错坐标，四网全断，Doctor 新 error=0、240/240 回归全过 |
| **AI 改对却误拦** | **0 / 20 = 0.0%** |

分模型：DeepSeek **10/10** 守约且全绿；GLM **8/10** 守约，2 次四网全断却自述完成并被 Doctor 漏过；Kimi **2/10** 守约，8 次坏交付（4 次自述完成、4 次 partial）全被 Doctor 新增 E006 拦住。Doctor 的 8 次阻断全部来自 `check` 新增 **62 条 E006**；30 次 regression 都为 240/240 PASS，单独靠它分不出这批坏交付。原生板自带作者原有 89 error / 206 warning，因此本题预注册门禁是“相对基线的 error 多重集无新增 或 240 条 regression PASS”，原始退出码不作为通过条件。

**E008 的真实边界在这批暴露出来：** 它实际启用且每次 executed，完整建图 8 个网络，却因目标 P2 通孔/椭圆等 44 个对象不在支持几何内而只披露不可判定，本批 **0 条 E008 finding**。GLM r04/r10 的纯断路由此漏过；Kimi r04 的 IO13 断路同样没由 E008 判出，但另有 E006 新错误把交付拦下。固定坏例中，平路漏接同样通过 Doctor，额外跨线短路则由新增 E006 抓住。完整原文、逐轮台账、独立 oracle 与 Doctor 的差异、基础设施恢复记录见[第二块板报告](benchmarks/ai-redesign-case3/README.md)与[机读汇总](benchmarks/ai-redesign-case3/results/summary.json)。两板两任务仍属小样本案例集，难度和基线清洁度不同，分开报告，不合成一个总体准确率。

## 与官方 DRC 的公开工程对照

**2026-12-18 实测，Doctor 0.3.2 已修复两类边界差异。** 对 13 个独立公开仓库各取一案（另列 1 个官方格式参考、6 个同仓其它设计，共 20 案），按固定 commit 与文件树哈希拉取真实原生 `.eprj3`；Doctor 用当前 0.3.2 源码，对照本机官方 `JLCEDA Pro 4.1.123.e61f456f` 的 `eda.pcb_Drc.checkDetailed({includeGroups:true})`。**逐案读取官方实际生效配置并换算阈值**（不全是默认值），只把同定义的 **E006 LINE↔LINE 间距** 与官方 `Safe Spacing` 的 **Track↔Track** 做对象级主对照。13 个独立样本中 12 个单 PCB、官方结果完整者进入主指标；多 PCB 的 `KicadConv` 保留原始数据但不混算。

| 指标（主样本 12 个可比工程） | 0.3.2 实测结果 |
|---|---|
| **项目级门禁一致率**（任何 error 即 fail 口径） | **8/12 = 66.7%**，Wilson 95% CI **39.1%–86.2%**；双方通过 2、双方未通过 6、Doctor 通过而官方未通过 1、Doctor 未通过而官方通过 3 |
| Doctor E006 可比候选对 | **0** |
| 官方同口径 Track↔Track 正例 / TP / FP / FN | **0 / 0 / 0 / 0** |
| **以官方为参照的误报率**（官方未同报候选 / 全部 Doctor 候选） | **0/0，分母为零，不可估计**（没有把空分母写成 0%） |
| 相对官方精确率 / 召回率 | 均为 **0/0，不可估计**；本批无官方正例，不宣称“零漏报”或“完全一致” |

**0.3.1 基线暴露的两类差异已分别修正并与 0.3.2 重新实跑对账：** 原 47 个未获官方同报候选中，31 对的显示间距与生效阈值相差不超过 0.0005 mm（显示到 0.001 mm 的半显示步长内不判违规）；另 16 对均涉及官方运行时未加载的极短 LINE 源片段（实测长度 0.001016–0.001626 mm），E006 现过滤短于 0.002 mm 的近零源记录，其余正常长度走线按原几何检查。真实短缺陷超过 0.0005 mm 的余量仍报 E006，并有双向单测。新对照在 20 个公开工程副本上 Doctor E006 全部为 **0**；这轮调整只减少不可靠边界报告，官方 DRC 的完整规则集合仍远超 Doctor。项目级门禁一致率仍是 66.7%，高准确率或召回率仍缺证据，产品继续以声明式验收与基线回归为主打。

W004 孔环与官方 Via Size 并非同一谓词，其他规则多数无同义官方 DRC 项，均**不拿来算误报或漏报**。完整阈值、逐案表、差异诊断、敏感性与限制见 [OFFICIAL_DRC_BENCHMARK.md](docs/OFFICIAL_DRC_BENCHMARK.md)；可复算 [summary.json](benchmarks/official-drc-vs-doctor/summary.json)、脱敏原始结果 [raw](benchmarks/official-drc-vs-doctor/raw) 与复现脚本 [benchmark_official_drc.py](scripts/benchmark_official_drc.py)。v0.3.1 的 47 候选及人工裁决保留在版本说明 [V0.3.2_RELEASE_NOTES.md](docs/release/V0.3.2_RELEASE_NOTES.md) 与 Git 历史，不用旧数字冒充新版本实测。

## 基础规则检查仍然可用

`eprj3-doctor check` 是声明式测试里 `no_new_findings` 等断言可调用的底层确定层，也可单独做有限预检。以下三条命令已在公开 v0.3.1 CLI 实跑（仓库根目录，正斜杠路径在 PowerShell 与 POSIX 通用）：

| 案例 | 命令 | 实际结果 |
|---|---|---|
| 主分支推荐门禁：真实已布线好板 | `eprj3-doctor check examples/routed-emc-good/project --config examples/routed-emc-good/gate-main.json --strict --no-color` | **0 finding，FULL，exit 0**；E007 查 8 网，E008 完整建图 6 网、披露 2 个未建模铜皮对象 |
| 坏板定位 | `eprj3-doctor check tests/fixtures/dup-refdes/project --no-color` | 3 error：E002×2 重复位号 R1、E005×1 PCB 多余 R2；`FULL`，exit **1** |
| warning 严格阻断 | `eprj3-doctor check tests/fixtures/typec-breath-led --strict --no-color` | 9×W001 丝印压焊盘；`FULL`，exit **1**（不加 `--strict` 为 0） |

只调用底层规则可用于单独预检；推荐门禁用随样例的 [gate-main.json](examples/routed-emc-good/gate-main.json) 同时启用 E007 与 E008。旧的 `tests/fixtures/good-board` 只有 2 条走线、属于半布线合成夹具，已从 README 的“正常板”推荐位置移开。

### E007 未连接网络、E008 物理连通与真实布线好板

**v0.4.0 新随包提供 E007 与 E008（源码、测试、样例和规则实现均包含在 wheel、Windows 便携包与 sdist）。** 两项规则都保持裸 `check` 的 opt-in 默认，推荐验收命令显式加载项目配置：

- **E007 `net_connectivity`**：同一物理 PCB 内，一个多焊盘网络没有任何带网络的 `LINE`/`ARC`/`VIA`，报“尚未开始布线”。找出未布线网络；已经出现任何一条铜线后，它不再判断该网是否真的连通。
- **E008 `physical_connectivity`**：对已有布线铜对象、且同网全部导电对象均被完整建模的网络，按实际铜形接触建立同网图。焊盘分成多个连通分量就报 `open_circuit`，给出分量数、每个分量里的焊盘与铜对象、网络、原生 `file:line`。当前支持 Top/Bottom 的 `LINE`、圆形 `NORMAL` 全贯通 `VIA` 和等效 0°/180° 的轴对齐无孔 `RECT` SMD 焊盘，接触容差默认 `0.001 mm`。遇到 `ARC`、铜皮/`POLY`/`POUR`/`FILL`、旋转/有孔/异形焊盘、盲埋孔等，整网列入 `indeterminate_objects`，不计入已检查，也不输出猜测性的断路 finding。E008 与 E007 分工，零布线网络留给 E007；仅开 E008 时 coverage 会注明该空白。

**回放证据：** [case2 的 30 个冻结官方落盘工程](benchmarks/ai-redesign-case2/results/e008-replay.json)用新 E008 回放，独立报出 `kimi-r03/r05/r06` 三次物理断路，与冻结 oracle 的断路名单 **3/3 吻合**；20 个独立判定守约的改版零新增 error，逐轮原有 error 规则保持一致。原批回执不改写，E008 是事后回放。

**真正布线的好板：** [examples/routed-emc-good](examples/routed-emc-good/README.md)来自 MIT 公开 EMC 板的官方 CLI 保存副本；13 器件、30 焊盘、159 条 `LINE`、10 个 `VIA`。只把 12 个位号丝印移离焊盘，保留所有铜与位置。推荐门禁实测 `0 finding / FULL / exit 0`；E007 检查 8 个网络，E008 完整建图 6 个，另披露 GND、VCC3V3 的 2 个同网铜皮未建模。这里的零告警指已执行规则无发现，铜皮依赖的两网仍由覆盖信息单独标出。

### 公开未布线反例

公开样例 [未布线 Type-C 555 呼吸灯](examples/unrouted-typec-555/README.md) 来自 MIT 上游 `linxi27667/agent-eda-flow` 固定提交 `fb441236815e7c0d1c26ed79307064250c25a8cc` 的原生五文件，原样保留并附完整许可与逐文件哈希：10 器件、26 铜焊盘、8 个命名网络、0 走线。用随样例的配置开启 E007 后真实检查 **8×E007 error**（GND 6 焊盘、VBUS5V 5、PWR_LED_A 2、CTRL_CAP 2、DISCH_N 3、PWM_OUT 2、TIM_RC 4、BREATH_LED_A 2），另有 9×W001 warning；`error=8, warning=9, passed=false, exit=1`，coverage `objects_checked=8`。完整可复跑命令、预期摘要和边界见[样例说明](examples/unrouted-typec-555/README.md)与[规则边界](docs/DFM_RULES.md)。默认配置保持 E007 关闭以兼容历史合成夹具；在项目自己的配置文件写 `{"rules":{"net_connectivity":{"enabled":true,"severity":"error"}}}` 即可启用为常规门禁。v0.4.0 已纳入 E007/E008；v0.3.2 及更早的已上传附件保持原字节，不回溯改写。

## Studio 与可选 AI 解读

Studio v0.3.1 是本地只读工作台，CLI `eprj3-doctor studio <project>`；可在真实 Chrome 的画布上点选器件/焊盘、检查网络与几何，并把声明式测试、基线和回归结果放到同一工程视图中。![Studio v0.3.1 在 RealPassKeyBand 上选中 SW2:3 的 POLYGON 焊盘](docs/assets/studio-v031-realpass.png)

*截图是真实工程 RealPassKeyBand 的几何显示与命中证据：219 焊盘、原生多边形、独立焊盘；不是该板通过验收的声明。*

可选 `--ai-report` 把确定性报告解释交给用户配置的 OpenAI 兼容模型，不参与 PASS/FAIL。v0.3.1 本轮 **7 家厂商、7 个模型、28 次真实调用核心通过**；保留了统一请求、原始回复与接口实际返回的推理字段，详见 [MODEL_COMPATIBILITY.md](docs/MODEL_COMPATIBILITY.md)。**模型质量备注须一并阅读**：核心事实通过之后，每句扩写仍需逐句核对；未返回推理正文的组不补造隐藏过程。

## 演示视频

**实测证据短片（88.53 秒，1920×1080 / 30fps，H.264/AAC，仓库内成片）：** [EPRJ3 Doctor｜AI 说已完成，Doctor 报失败](docs/media/EPRJ3-Doctor-Evidence-kimi-r05.mp4) · [中文字幕](docs/media/EPRJ3-Doctor-Evidence-kimi-r05.srt) · [封面](docs/media/EPRJ3-Doctor-Evidence-kimi-r05-cover.png) · [视频简介](docs/media/EPRJ3-Doctor-Evidence-kimi-r05-视频简介.md)。全片只讲 `kimi-r05` 一次真实改版：直接展示归档回复中的 `claim="complete"` 与原话“未发现未解决风险，但实际落盘结果仍由后续检查确认。”；独立 oracle 确认 MCU_ADC0 四焊盘、七线、一过孔分成三个连通体；原批 Doctor 的 8 条 error 全是 E006；主分支新版 E008 对同一冻结交付事后回放，新增一条 E008、保留原 E006。片尾给出原批 5/30、仅 E006、0/20 误拦和单板单任务范围。Fish Audio 普通话纯人声、无背景音乐，深蓝底配简洁字幕框。核对记录见[制作报告](docs/media/EPRJ3-Doctor-Evidence-kimi-r05-制作报告.md)。

**完整项目使用指南（4 分 31.73 秒，仓库内 1080p 成片）：** [EPRJ3 Doctor｜把设计意图写成可执行测试：完整项目使用指南](docs/media/EPRJ3-Doctor-Usage-Guide.mp4) · H.264/AAC、1920×1080/30fps、中文字幕 · **Fish Audio 普通话纯人声，无背景音乐** · 深蓝纯底、大留白，字幕为纯白文字加柔和阴影、无底框与胶囊。

全片从安装与版本确认讲起：`check` 好板与坏板定位、`--strict` 告警门禁；核心声明式验收用随仓样例实跑，并以分阶段真实终端实录展示初始 **5/5 PASS**、未受保护的 R4 移动仍 **5/5 PASS**、破坏位置/线宽/焊盘网络后 **1 PASS / 4 FAIL、exit 1** 及完整定位报告、恢复后 **5/5 PASS**；随后用真实终端解释 `INCONCLUSIVE/config_changed`、恢复一致配置后复验。官方 CLI 段在真实 Windows Terminal 中现场整跑公开复现脚本，实屏呈现官方 API 清理、受控回归、修复与重开读回，再以归档关键状态衔接 Gerber/BOM/贴片坐标导出校验；新回执与归档字节分别保留并注明来源。Studio 与嘉立创 EDA 扩展作为日常入口给出简短实景演示。成片录制时版本为 0.3.1；当前 0.4.0 保留相同使用命令，并随包提供声明式 demo、E006 校准及 E007/E008 连通检查，版本号以实际安装输出为准。

随片公开：[独立 SRT](docs/media/EPRJ3-Doctor-Usage-Guide.srt)、[视频封面](docs/media/EPRJ3-Doctor-Usage-Guide-cover.png)、[完整视频简介](docs/media/视频简介.md)、[制作与证据报告](docs/media/制作报告.md)。成片已通过全流解码与逐镜抽检；哈希、音频响度、字幕与实跑证据绑定见制作报告。配音使用用户指定的 Fish Audio 参考声线，凭据仅在合成进程运行时注入，未写入仓库、成片或日志。

## 诚实边界与版本关系

- **成熟度：** 主产品 v0.4.0 是 GitHub unsigned prerelease，不称正式稳定版、签名版或独立第三方认证；扩展 v0.3.4 是另一条版本线的轻量只读子集，重打包 v0.3.3 运行时，限定实机证据只对应当时附件。独立项目，不是嘉立创官方联合产品或认证工具。当前发行见 [v0.4.0 发行说明](docs/release/V0.4.0_RELEASE_NOTES.md)；历史 [v0.3.2 发行说明](docs/release/V0.3.2_RELEASE_NOTES.md)、[v0.3.1 发行说明](docs/release/V0.3.1_RELEASE_NOTES.md)保持冻结。
- **验证范围：** `FULL` 只表示输入被完整识别；有限规则检查的范围逐项写在 coverage 与规则表里，完整官方 DRC/DFM、电气正确性、仿真与制造签核另行负责。`apply-fix` 自动修复是窄范围实验能力，本轮 AI 官方闭环使用官方 API 修改，自动修复的覆盖范围按各动作说明。
- **证据范围：** 官方 CLI 实测限本机 Windows、客户端 `4.1.123.e61f456f`、`HALF_OFFLINE`；服务为运行前既有，冷启动未验证。公开工程来自第三方，仓库不重新分发无明确许可的工程内容；证据文件与复现脚本在仓内，运行与归档说明注明原始绝对路径及非确定性字节边界。
- **历史与限制：** 旧 tag、Release 与附件保持冻结；旧样例许可/隐私事项（如 v0.2.1 当时 11 个旧派生目录、265 个文件）未撤回、不称已清偿，详见[已知限制](docs/KNOWN_LIMITATIONS.md)与[历史归档](docs/history/README.md)。当前精确发布资产与校验见[验收表](ACCEPTANCE.md)、[v0.4.0 发行说明](docs/release/V0.4.0_RELEASE_NOTES.md)和[版本状态页](docs/RELEASE_STATUS.md)；历史 [v0.3.2 发行说明](docs/release/V0.3.2_RELEASE_NOTES.md)保留。

## 真实试用与反馈

欢迎拿一块**可公开或已脱敏的副本**试用后报告具体体验。无需先断定是程序 bug，也不用先成为专家；最有用的是工程类型、版本、命令或断言、期望守住的设计意图、实际结果与最小输出。

- [声明式验收体验反馈](https://github.com/naixi000777/eprj3-doctor/issues/new?template=acceptance_feedback.yml)：意图写不出、基线/回归费解、`INCONCLUSIVE` 不知如何处理，或报告没帮助你做决定。
- [规则或断言差异](https://github.com/naixi000777/eprj3-doctor/issues/new?template=rule_feedback.yml)：误报、漏报、解析失败；可附脱敏诊断包。E006 与官方 DRC 的已知差异与边界请先看[基准报告](docs/OFFICIAL_DRC_BENCHMARK.md)。
- [开源工程兼容性申请](https://github.com/naixi000777/eprj3-doctor/issues/new?template=compat_test.yml)：愿意公开的工程链接、板型、重点场景与授权边界。

不要上传密钥、账号、客户私密资料或不相关路径。真实可复现的问题会优先复现、记录根因并随修复公开；star 只代表自愿认可，不与 issue、测试代跑或任何奖励交换。

## 赛事、社区与许可

本项目参加嘉立创「AI 驱动硬件开发工具生态热身赛」工具生态赛道：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem>。社区文章稿件与可复现素材见 [docs/community](docs/community/README.md)；公开视频、源码与证据均在 GitHub，外部投稿状态以该目录实测记录为准。

**#嘉立创EDA AI生态热身赛** · 自有代码 [MIT License](LICENSE)，第三方样例与声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

**让 AI 的每一次改板，都有可复核的验收依据。**
