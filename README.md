# EPRJ3 Doctor · 改版验收与基线回归

[![CI](https://github.com/naixi000777/eprj3-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/naixi000777/eprj3-doctor/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/eprj3-doctor)](https://pypi.org/project/eprj3-doctor/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Zero Runtime Deps](https://img.shields.io/badge/deps-stdlib%20only-22c55e)
![License MIT](https://img.shields.io/badge/License-MIT-blue)
![Track](https://img.shields.io/badge/赛道-工具生态赛道-orange)
[![在线交互展台](https://img.shields.io/badge/在线展台-GitHub%20Pages-0ea5e9)](https://naixi000777.github.io/eprj3-doctor/)
[![嘉立创EDA扩展广场](https://img.shields.io/badge/扩展广场-v0.4.1%20已上架-16a34a)](https://jlc-ext.com/item/naixi000777/eprj3-doctor)

> **唯一官方仓库与分发入口**：GitHub [naixi000777/eprj3-doctor](https://github.com/naixi000777/eprj3-doctor) · PyPI [eprj3-doctor](https://pypi.org/project/eprj3-doctor/) · 嘉立创 EDA 扩展广场 [EPRJ3 Doctor v0.4.1](https://jlc-ext.com/item/naixi000777/eprj3-doctor)（与其他同名项目无关）。

**AI 说“已完成”，体检也没新增告警，连接器却已经偏了 1.27 mm。** EPRJ3 Doctor 聚焦“改版验收与基线回归”：区别于通用规则打分的体检类工具，它将项目特有的设计意图写成可执行断言，以冻结语义基线逐条判断每次改版守住或破坏了什么。

**快捷入口：** [在线交互展台（免安装）](https://naixi000777.github.io/eprj3-doctor/) · [嘉立创EDA扩展广场 (v0.4.1)](https://jlc-ext.com/item/naixi000777/eprj3-doctor) · [野生大板实测报告](docs/WILD_BOARD_COMPATIBILITY.md) · [Agent Skill](skills/eprj3-doctor/SKILL.md) · [评委 3 分钟指南](docs/JUDGES_GUIDE.md) · [目标验收表 (`ACCEPTANCE.md`)](ACCEPTANCE.md) · [完整技术说明](docs/README_DETAILS.md) · [MCP 接入](docs/MCP.md) · [10 家模型核心兼容](docs/MODEL_CORE_COMPATIBILITY.md) · [已知限制](docs/KNOWN_LIMITATIONS.md) · [OSHWHub 参赛文章](https://oshwhub.com/article/article_dkmsyjuh)

```sh
pip install eprj3-doctor
eprj3-doctor demo
```

![EPRJ3 Doctor：改前 5/5 PASS，改坏 1 PASS/4 FAIL，修好后 5/5 PASS](docs/assets/readme-pass-fail-pass.png)

**视频：** [64 秒 v1.2.0 更新亮点（B站 · BV1xB2szjEbe）](https://www.bilibili.com/video/BV1xB2szjEbe/) · [82 秒 v1.0.0 评委速览（B站 · BV1xNUXz8E4h）](https://www.bilibili.com/video/BV1xNUXz8E4h/) · [73 秒 v0.4.2 实机闭环（B站 · BV1A2UjzdE5v）](https://www.bilibili.com/video/BV1A2UjzdE5v/) · [完整项目使用指南（B站 · BV1qMUvzeEma）](https://www.bilibili.com/video/BV1qMUvzeEma/) · [88 秒证据短片：AI 说已完成，Doctor 报失败（B站 · BV1BMUvzeEus）](https://www.bilibili.com/video/BV1BMUvzeEus/)

## 为什么不是通用 Linter 或纯 Diff？

| 工具类型 | 能回答什么 | 盲区 |
|---|---|---|
| 通用规则扫描（Linter） | 有没有明显违例（如丝印压焊盘、重复位号） | 不知道连接器 J1 是否被 AI 悄悄挪偏、关键网络线宽是否被削细 |
| 纯版本 Diff | 哪些文本/字段发生了变化 | 无法判断改动是“无关合法优化”还是“破坏设计意图” |
| 官方 DRC | 制造间距、开短路等几何违例 | 无项目级声明式意图断言，也不防“删器件/关规则”式假修复 |
| **EPRJ3 Doctor** | **逐条断言设计意图在改版前后是否被守住，并识别假修复与物理断路** | 不替代官方 DRC / 仿真 / 制造签核 |

## 核心能力与可核验实证

| 能力模块 | 关键实测指标 | 证据与入口 |
|---|---|---|
| **声明式硬件验收 + 语义基线** | 18 种严格 Schema 断言 + 四态 Verified Fix（拦截删器件/关规则/换配置假修复）；随包 demo **5/5 → 1/4 → 5/5** | [docs/DESIGN_TEST_SPEC.md](docs/DESIGN_TEST_SPEC.md) · [examples/declarative-acceptance](examples/declarative-acceptance/README.md) |
| **E007/E008 物理铜连通引擎** | E007 零布线检查；E008 在 `v1.2.0` 支持 **Top/Bottom/Inner1–32 铜层 LINE、DOT 圆弧 ARC、已覆铜 SOLID POUR/POURED（含热焊盘直线辐条）、全贯通 NORMAL/SUTURE VIA、电镀 ROUND/SLOT 通孔、任意角度旋转 RECT/ELLIPSE/OVAL 及闭合 POLYGON 焊盘**（ESP32 天气站真板 **29/29 全网建模 / 0 不可判定**；5 块野生开源大板压测解析误报 **34 → 0**） | [src/eprj3_doctor/physical_connectivity.py](src/eprj3_doctor/physical_connectivity.py) · [野生大板实测](docs/WILD_BOARD_COMPATIBILITY.md) · [在线展台场景 3](https://naixi000777.github.io/eprj3-doctor/) |
| **官方 CLI 闭环 & 制造导出** | 本机 `JLCEDA Pro 4.1.123` 跑通：改板 → 检出 → 受控回归 → 修复重开读回 → 导出 Gerber/BOM/PnP（CRC/OOXML 验真） | [docs/OFFICIAL_CLI_LOOP.md](docs/OFFICIAL_CLI_LOOP.md) |
| **60 次真实 AI 落盘改版压测** | 两块公开 MIT 板各 N=30：case2 悄悄改坏拦住 **5/5**、误拦 **0/20**；case3 如实公开 v0.4.0 两次 GLM 漏检，v0.4.1 修补 E008 后回放匹配 oracle **9/9** | [case2 报告](benchmarks/ai-redesign-case2/README.md) · [case3 报告](benchmarks/ai-redesign-case3/README.md) |
| **多模型核心路径兼容性** | DeepSeek / 智谱 GLM / Kimi / MiniMax / OpenAI / Google / Anthropic / 阿里通义 Qwen / 蚂蚁百灵 Ling / 字节豆包 Doubao **10/10 核心通过**（直接绑定 `spec validate / test / regression`，不调用可选 `--ai-report`） | [docs/MODEL_CORE_COMPATIBILITY.md](docs/MODEL_CORE_COMPATIBILITY.md) |
| **零安装展台 & EDA 原生扩展** | GitHub Pages 离线交互展台（复用 `canvas.js`，5 界面统一 Monochrome Precision UI）；`.eext` 已正式上架 **[嘉立创 EDA 扩展广场 `v0.4.1`](https://jlc-ext.com/item/naixi000777/eprj3-doctor)**（`v1.2.0` Release 同步提供离线包），内置本地只读直连桥（`eprj3-doctor bridge --demo`）与双主题新面板，支持**直连本地 13 规则/声明式回归或导入离线 JSON 并在 PCB 画布一键定位** | [在线展台](https://naixi000777.github.io/eprj3-doctor/) · [扩展广场 v0.4.1](https://jlc-ext.com/item/naixi000777/eprj3-doctor) · [extensions/lceda](extensions/lceda/README.md) · [v0.3.5 实机证据](extensions/lceda/docs/evidence-v0.3.5/README.md) |

## 可运行测试案例与预期结果

安装 `v1.2.0` wheel 或克隆仓库并执行 `python -m pip install .` 后，在仓库根目录运行（全部案例零第三方运行时依赖）：

| 测试案例 | 运行命令 | 预期退出码与结果 |
|---|---|---|
| 1. 声明式改版回归（随包 demo） | `eprj3-doctor demo` | 总 **exit 0**；内含初始 `5/5 PASS`、只移 R4 `5/5 PASS`、破坏改版 `1 PASS / 4 FAIL (exit 1)`、恢复后 `5/5 PASS` |
| 2. 位号重复/多余坏板 | `eprj3-doctor check tests/fixtures/dup-refdes/project --no-color` | **exit 1**；检出 3 个 error（`E002×2` 重复 R1、`E005×1` 多余 R2），覆盖率 `FULL` |
| 3. 丝印压焊盘严格阻断 | `eprj3-doctor check tests/fixtures/typec-breath-led --strict --no-color` | **exit 1**；0 error / **9×W001 warning**（严格模式阻断） |
| 4. 真实已布线 EMC 好板 | `eprj3-doctor check examples/routed-emc-good/project --config examples/routed-emc-good/gate-main.json --strict --no-color` | **exit 0**；0 finding、`FULL`，E007 查 8 网，E008 建模 6 网并标注 2 个未建模 `POUR`（`indeterminate`） |
| 5. 未布线多焊盘反例（E007） | `eprj3-doctor check examples/unrouted-typec-555/project --config examples/unrouted-typec-555/net-connectivity.json --no-color` | **exit 1**；检出 **8×E007 error** + 9×W001 warning |

完整 9 条立项目标与复现命令见 **[ACCEPTANCE.md](ACCEPTANCE.md)**；离线一键总门禁：`python -X utf8 scripts/verify.py --offline`。

## MCP 启动

`eprj3-doctor mcp` 启动供 AI 宿主调用的 stdio MCP 服务器（13 个只读工具，零第三方依赖）；宿主配置加入 `mcpServers`：

```json
{"mcpServers":{"eprj3-doctor":{"command":"eprj3-doctor","args":["mcp"]}}}
```

工具列表、其他宿主入口与排障见 [docs/MCP.md](docs/MCP.md)；开箱即用的 Agent 工作流说明见 [skills/eprj3-doctor/SKILL.md](skills/eprj3-doctor/SKILL.md)。

## 适用范围与开源合规

- **版本与规则边界**：主程序 `v1.2.0`（社区 MIT 开源正式版，已上线 PyPI `eprj3-doctor`，Windows 便携包 EXE 未代码签名 / `NotSigned`）与扩展 `v0.4.1`（已正式上架嘉立创 EDA 扩展广场，并随 `v1.2.0` Release 提供离线包）均为社区开源版本；核心引擎离线、只读、零第三方依赖，投板前需配合官方完整 DRC/DFM 与制造签核，详情见 [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md)。
- **当前树与新发行物来源门禁**：`scripts/verify_provenance.py --all-tree` 实测 `unresolved=0 / violations=0 / PASS`（12 个明确 MIT 样例根 + 5 个原创根；扩展包内嵌 Apache-2.0 全文）。
- **早期历史归档说明**：`v0.2.0`/`v0.2.1`/`rc3` 等早期历史标签、附件与 Git 历史保持原貌未重写或撤回，不视作历史已清偿；完整来源台账见 [docs/legal/THIRD_PARTY_PROVENANCE.md](docs/legal/THIRD_PARTY_PROVENANCE.md)、[docs/legal/THIRD_PARTY_LICENSES.md](docs/legal/THIRD_PARTY_LICENSES.md) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- **社区试用与反馈**：欢迎拿脱敏 `.eprj3` 副本实测并提交 [声明式验收反馈](https://github.com/naixi000777/eprj3-doctor/issues/new?template=acceptance_feedback.yml) · [规则/断言差异](https://github.com/naixi000777/eprj3-doctor/issues/new?template=rule_feedback.yml) · [开源工程兼容申请](https://github.com/naixi000777/eprj3-doctor/issues/new?template=compat_test.yml)。详细历史说明与制作报告见 [docs/README_DETAILS.md](docs/README_DETAILS.md)。

#嘉立创EDA AI生态热身赛
