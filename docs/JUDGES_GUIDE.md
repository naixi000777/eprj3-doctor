# EPRJ3 Doctor v1.2.0 — 评委快速阅读指南

> **当前正式版：`v1.2.0`**（MIT 开源正式版，零第三方运行时依赖，Python 3.10+，PyPI [eprj3-doctor 1.2.0](https://pypi.org/project/eprj3-doctor/)）｜配套扩展 **`v0.4.1`** 已正式上架嘉立创 EDA 扩展广场并随 `v1.2.0` Release 分发。

**核心命题：AI 说“已完成”，体检也没新增告警，连接器 J1 却已经偏了 `1.27 mm`。**  
EPRJ3 Doctor 聚焦“改版验收与基线回归”——把项目特有的设计意图写成可执行断言，以冻结语义基线逐条判定每次改版守住或破坏了什么，并结合 E007/E008 物理铜连通引擎与四态 Verified Fix 拦截“删器件/关规则/换配置”式假修复。

---

## 1. 一分钟免安装直达入口

- **PyPI 正式包（一键安装）**：https://pypi.org/project/eprj3-doctor/
- **在线交互展台（GitHub Pages，免安装，支持桌面与手机端）**：https://naixi000777.github.io/eprj3-doctor/
- **嘉立创 EDA 扩展广场（v0.4.1 一键安装）**：https://jlc-ext.com/item/naixi000777/eprj3-doctor
- **64 秒 v1.2.0 更新亮点视频（B站）**：https://www.bilibili.com/video/BV1xB2szjEbe/
- **82 秒 v1.0.0 评委速览视频（B站）**：https://www.bilibili.com/video/BV1xNUXz8E4h/
- **73 秒实机闭环视频（B站）**：https://www.bilibili.com/video/BV1A2UjzdE5v/
- **OSHWHub 参赛文章**：https://oshwhub.com/article/article_dkmsyjuh

---

## 2. 三分钟本地离线复现

```powershell
pip install eprj3-doctor
eprj3-doctor demo
```

`eprj3-doctor demo` 自动运行四阶段回归：初始 `5/5 PASS` → 无关改版（只移 R4）`5/5 PASS` → 破坏改版（挪偏 J1 `1.27 mm` / 削细 GND / 改焊盘网络）`1 PASS / 4 FAIL (exit 1)` → 恢复后 `5/5 PASS (exit 0)`。

在仓库根目录可直接实跑以下 5 个案例命令：

| 案例 | 命令 | 预期退出码与结果 |
|---|---|---|
| 1. 声明式改版回归 | `eprj3-doctor demo` | **exit 0**（含破坏阶段 `1 PASS / 4 FAIL exit 1`） |
| 2. 位号重复/多余坏板 | `eprj3-doctor check tests/fixtures/dup-refdes/project --no-color` | **exit 1**（3 error：`E002×2` + `E005×1`） |
| 3. 丝印压焊盘严格阻断 | `eprj3-doctor check tests/fixtures/typec-breath-led --strict --no-color` | **exit 1**（0 error / `9×W001`） |
| 4. 真实已布线 EMC 好板 | `eprj3-doctor check examples/routed-emc-good/project --config examples/routed-emc-good/gate-main.json --strict --no-color` | **exit 0**（0 finding，E007 查 8 网，E008 建模 6 网） |
| 5. 未布线多焊盘反例 | `eprj3-doctor check examples/unrouted-typec-555/project --config examples/unrouted-typec-555/net-connectivity.json --no-color` | **exit 1**（`8×E007 error` + `9×W001 warning`） |

一键全量离线门禁（参考值：1,263 发现 / 1,260 通过 / 0 失败 / 0 错误 / 3 跳过；跳过数随环境变化，如 Windows 无符号链接权限或未安装 playwright 等可选依赖时约 7 项，以 `failed=0 / errors=0` 且 `Offline verification: PASS` 为判据）：

```powershell
python -X utf8 scripts/verify.py --offline
```

---

## 3. `v1.2.0` 核心实测指标与证据索引

| 维度 | 实测指标 | 权威文档 |
|---|---|---|
| **离线规则引擎** | **13 项**（10 默认 `E001–E006, W001–W004` + 3 opt-in `W005, E007, E008`） | [DFM_RULES.md](DFM_RULES.md) |
| **声明式验收与基线** | **18 种**严格 Schema 断言 + 四态 Verified Fix | [DESIGN_TEST_SPEC.md](DESIGN_TEST_SPEC.md) · [VERIFIED_FIX.md](VERIFIED_FIX.md) |
| **MCP 服务端** | **13 个**只读 stdio 工具（零第三方依赖） | [MCP.md](MCP.md) |
| **多模型核心兼容** | **10/10** 全球主流模型厂商同任务卡通过 | [MODEL_CORE_COMPATIBILITY.md](MODEL_CORE_COMPATIBILITY.md) |
| **真实 AI 落盘压测** | 两块公开 MIT 板各 N=30（case2 拦住 5/5、误拦 0/20；case3 公开 v0.4.0 漏检并补齐 E008 回放 9/9） | [case2](../benchmarks/ai-redesign-case2/README.md) · [case3](../benchmarks/ai-redesign-case3/README.md) |
| **官方 CLI 闭环** | 本机 `JLCEDA Pro 4.1.123` 跑通改板 → 门禁 → 修复重开 → 导出 Gerber/BOM/PnP | [OFFICIAL_CLI_LOOP.md](OFFICIAL_CLI_LOOP.md) |
| **Agent Skill 工作流** | 标准 `SKILL.md` 封装离线冻结基线、回归与防假修复契约，可直插主流 AI 宿主 | [skills/eprj3-doctor/SKILL.md](../skills/eprj3-doctor/SKILL.md) |
| **野生开源大板压测** | 5 块真实公开 `.eprj3` 大板只读压测，解析误报 `34 → 0`（`USB-Hub-2.0` 20/20、`A1466` 56/56 零不可判定） | [WILD_BOARD_COMPATIBILITY.md](WILD_BOARD_COMPATIBILITY.md) |
| **原生 EDA 扩展** | 扩展广场 **`v0.4.1`** 已正式上架（Monochrome Precision 双主题面板，`v1.2.0` Release 同步提供离线包），支持 `eprj3-doctor bridge --demo` 本地直连与离线 JSON 画布定位 | [extensions/lceda/README.md](../extensions/lceda/README.md) |
| **立项目标总验收** | 9 条立项目标逐条对应可复现命令与证据 | [ACCEPTANCE.md](../ACCEPTANCE.md) |
| **正式版发行说明** | `v1.2.0` 六件发行资产与哈希核验 | [V1.2.0_RELEASE_NOTES.md](release/V1.2.0_RELEASE_NOTES.md) · [RELEASE_STATUS.md](RELEASE_STATUS.md) |

---

## 4. 适用边界与合规

- **工程边界**：离线确定性预检与设计约束回归，**不替代官方完整 DRC/DFM、仿真或制造签核**；Windows 便携包 EXE 为 `NotSigned`。详见 [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)。
- **开源溯源**：`python -X utf8 scripts/verify_provenance.py --all-tree` 实测 `unresolved=0 / violations=0 / PASS`；详见 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)。
- **历史文档**：`docs/RC2_*.md`、`docs/rc3/`、`docs/history/` 均为早期开发阶段归档，仅作过程追溯，不作为当前评审口径。
