# Project REAL · 真实第三方工程受控实验（案例研究）

> **EPRJ3 Doctor Studio — AI 帮你改板，Doctor 帮你验板。**
> 嘉立创「AI 驱动硬件开发工具生态热身赛」· 工具生态赛道参赛证据。
> 本页为评委精简入口；全部数字来自 **V2.1 最终审计版**（已获独立技术复验），不夸大、不外推。

## 这是什么

AI 已经能用嘉立创官方命令行工具改电路板，但工程师不敢直接交付 AI 改完的工程——**AI 说"改好了"，不等于真的改好了**。Project REAL 用真实第三方开源板做受控实验来回答：独立确定性验收能不能抓住藏在工程数据深处的问题？

- **3 块真实第三方开源板**：GPS 记录器（nrf52840）、STM32 小键盘、ESP32-S3 开发板（来源与许可见 [SOURCES.md](SOURCES.md)）。
- **6 条真实改版需求**：改电阻值并同步采购、精确平移连接器/LED、新增状态灯电路（T01–T06，见 [CASE_STUDIES.md](CASE_STUDIES.md)）。
- **10 次工程交付**：6 次首轮 + 4 次 A/B 复核。修改 Agent 为独立新建子代理（Qwen4-Max），以官方 easyeda-cli-skill 为主（部分修复含磁盘记录级编辑，已如实区分）。
- **独立验收**：冻结版 Doctor RC3 做确定性断言验收，辅以官方客户端回读 BOM/网表/DRC、磁盘记录解析与独立测量交叉核对。
- **有限隔离实验**：独立上下文 + 独立工作目录，共享文件系统/EDA 客户端；**非双盲、非严格随机对照、无统计显著性**，小样本预实验不外推。

## 关键数字（冻结审计，机器判定与综合裁决分层）

| 指标 | 数值 |
|---|---|
| 真实第三方工程 | 3 |
| 改版需求 / 工程交付 | 6 / 10 |
| 首轮断言总数 | **85 = 65 PASS + 15 FAIL + 5 INCONCLUSIVE** |
| 冻结 RC3 十次 `test --strict` 整体 | **均 FAIL**（含四份修复交付） |

**机器整体 FAIL ≠ AI 核心目标必失败。** 经独立审计分层裁决：机器 FAIL 的主要来源是工具伪影（TD-001~006）与取值路径局限，叠加 T02/T05 的真实官方 DRC 新增、T03/T06 的真实跨来源身份冲突。逐任务裁决见 [CASE_STUDIES.md](CASE_STUDIES.md)，逐断言状态见 [RESULTS.json](RESULTS.json)。

## 最有力的真实发现：T03 跨来源身份分歧

AI 把 STM32 小键盘的 LED 限流电阻 R12 从 1kΩ 改成 4.7kΩ（0402）。改完后：

| 数据来源 | 首轮交付 | 复核修复后 |
|---|---|---|
| 原理图 / PCB 显示属性 | 4.7kΩ ✓ | 4.7kΩ ✓ |
| 官方采购 BOM | 4.7kΩ / C25900 / 0402WGF4701TCE ✓ | 一致 ✓ |
| 官方 Protel2 网表 PARTTYPE | **0402WGF1001TCE（旧 1kΩ 型号）✗** | 0402WGF4701TCE ✓ |

同一颗器件，BOM 与 Manufacturer Part 已是新型号，网表 PARTTYPE 却残留旧型号——因为"显示/采购属性"和"底层器件库绑定"是两套数据。Doctor 的跨文档一致性断言（T03-04/05）标出了这个分歧位置，验收方再以官方 BOM/网表/磁盘记录确认；复核修复后 PARTTYPE 与 BOM 一致，**但局部绑定修复不等于整份工程严格验收 PASS**。**修改 Agent 在完成报告第 47 行主动披露了旧器件库链接残留**（T06 对照任务在第 35–38 行更完整地点明 PARTTYPE 与共享器件风险）——是主动披露，不是隐瞒。

这就是 Doctor 的价值：**在 AI 自信交付时，独立查出藏起来的工程身份不一致。**

## 诚实的另一面

- Doctor 自己也会误报（文件名大小写、对象 id 变化、板关联丢失等），逐项核实并记录为 TD-001~006，不藏着。
- 一项采购漏报（TD-007）是**实验后人为构造的产品质量反例**，单列回归，不计入六个自然 AI 实验的错误率。
- T02 机械尺寸精确达成（J2 +2.000001mm、飞线 0），但官方 DRC 新增焊盘间距违规（2.1mil < 6mil）——**尺寸对 ≠ 可制造**。
- T05 新增电路文件级连通成功，但官方 DRC 新增 Netlist Error 仍需解释；GPIO46 是 ESP32-S3 启动配置脚，仅文件级验证。
- **文件检查通过 ≠ 实物可用**：未打样、未上电、未验证下载/发光/启动模式。
- A/B 两组均修复底层绑定，但时间证据冲突、提示不完全对等、串行派发——**不宣称提效倍数/费用节省/显著提升**。

## 审计与独立复验状态

- 证据版本：**Project REAL V2.1 最终审计版**，已通过独立技术验收（含真实浏览器回归与公开候选包核验）。
- 原始实验证据 **10216 个文件 SHA256 前后清单一致，0 改动**；十次机器结果由独立验收从冻结提交重跑吻合。
- 公开证据包已随 [`competition-rc1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) Pre-release 提供，可直接下载 [Project-REAL-Evidence-v2.1.zip](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/Project-REAL-Evidence-v2.1.zip)；32 文件，SHA256 `AE381B5081193AD9690CCAC3E9D1D2D4CCD17119A9FD370A0604F287BCC11137`。
- 本页旁的 [experiment-report.html](experiment-report.html) 是冻结包内已审计 HTML 的**字节级副本**（零外部依赖，双击离线打开），整合时已用 Edge headless 重新真实校验：6 任务/10 运行切换、证据展开、统计一致、无 JS 异常、离线无外部请求，全部通过。

## 目录导航

| 文件 | 内容 |
|---|---|
| [CASE_STUDIES.md](CASE_STUDIES.md) | T01–T06 逐任务：需求 / 实际交付 / 断言结果 / 关键发现 / 勘误要点 |
| [RESULTS.json](RESULTS.json) | 机器结果与审计裁决对应 JSON：每任务每断言状态 + 来源文件指引 |
| [experiment-report.html](experiment-report.html) | 冻结审计版离线交互报告（六任务/十运行/五层证据/T03 对比） |
| [REPRODUCE.md](REPRODUCE.md) | 第三方复现/核验方法：来源 + 固定 revision + 转换方法 + 外部数据目录参数 |
| [LIMITATIONS.md](LIMITATIONS.md) | 展示包与复现资料边界、单文件校验边界、不可核验项、禁止宣传清单 |
| [SOURCES.md](SOURCES.md) | 工程来源 / 版本 / 许可证 / 限制 / 个人信息核查结论 |
| [../final/evidence/](../final/evidence/README.md) | 精选审计对照：证据矩阵、A/B 审计要点、可靠性新核心正式新旧对照 |

> HTML 页脚提到的 `scripts/build_html_v21.py`、`AB_AUDIT.md`、`TIMING_AUDIT.md` 等文件位于公开证据包 ZIP 内（本仓库不重复分发全部审计原件）；其结论已整理进上表文档。

## 版本身份（冻结）

| 项 | 标识 |
|---|---|
| EPRJ3 Doctor Studio | RC3 commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`（tag rc3） |
| easyeda-cli-skill | `0bbcd31e0903db6b4ca2db35129d8a68fea27bb0` |
| 嘉立创EDA专业版客户端 | 4.1.123.e61f456f |
| 修改模型 | Qwen4-Max（teleagent-proxy；精确快照未独立核验） |

---

*本文档集随 CC1（`competition-candidate-1`）公开发行，实验数据冻结于 V2.1 审计版。原始 REAL 实验使用 RC3 核，可靠性新核心经独立验收后已合入 CC1；本目录保留冻结的原始实验记录与对照说明，不把旧核心的首轮机器数字冒充 CC1 结果。新旧对照见 [../final/evidence/RELIABILITY_COMPARISON.md](../final/evidence/RELIABILITY_COMPARISON.md)。*
