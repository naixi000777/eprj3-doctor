# eprj3-doctor 可运行性实证报告（RC1 历史时点快照）

> **现行口径指针：** 本页旧快照中的 255/686 项/CC1 预发行等仅是冻结历史记录，不是 v0.2.0 或 v0.2.1 的实际验证。**v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d446…`、Release id `486652121`；两 EXE 实测 `NotSigned`，签名非目标），见[发布与证据状态](RELEASE_STATUS.md)与 [v0.2.1 公开发行说明](RELEASE_NOTES.md)。其冻结提交干净树 `verify --all` 离线 discovered 1001 / passed 999 / skipped 2，12 fixtures PASS、证据 ARCHIVED PASS 244；wheel 隔离安装/语义实测与 Windows 洁净重建/内置 EXE API 8/8 通过；官方 validator 缺脚本 SKIP、live 未跑，真实 EDA 客户端 v0.3.2/干净 VM/模型/REAL 最终验收仍未完成。历史 **v0.2.0** 已作为 unsigned prerelease 发布（Release id486568183），其 867/865/2 skip 等仅属 v0.2.0，见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。本页旧正文只按 RC1 历史读。

> **历史版本记录（RC1 历史时点，2026-12-16 上午）｜不作为当前口径。** 本文件主体是该时点净室可运行性快照；文中的 255 项测试（254 过 + 1 平台 skip）、12 fixture、当时的 4 个工具口径、`rc1=0aef1b5` 与 `HEAD 6669b1f` 均保留原貌，仅用于历史追溯。当前 CC1 口径为 **686 项测试（685 通过 / 1 平台跳过 / 0 失败）、11 条规则、18 种断言、13 个只读 MCP 工具、扩展 v0.3.1、`competition-rc1` 预发行**；当前入口见 [根 README](../README.md)、[CC1 目标验收表](final/product/ACCEPTANCE_TABLE.md)与 [CC1 评委指南](final/judges/JUDGES_3MIN.md)。RC1 的净室轮 2 记录见 `docs/SUBMISSION_REHEARSAL.md`。

- **日期**：2026-12-16
- **目的**：证明本仓库「克隆即可安装、安装即可运行、MCP 可被真实第三方宿主调用」，全部结论来自真实执行输出，非仅单元测试自证。
- **被验版本**：`cb4c532`（GitHub main HEAD，v0.1.0）

---

## 1. 净室安装与全量测试（模拟真实用户首次安装）

在与开发环境完全隔离的目录执行，全程未使用开发机的可编辑安装：

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git <workspace>\verify-fresh\eprj3-doctor
python -m venv <workspace>\verify-fresh\venv
<workspace>\verify-fresh\venv\Scripts\python.exe -m pip install <workspace>\verify-fresh\eprj3-doctor
```

实测结果：

| 步骤 | 结果 |
| --- | --- |
| 克隆 GitHub main | `cb4c532`，与远端一致 |
| 独立 venv `pip install .`（非 editable） | 成功，`pip show` = eprj3-doctor 0.1.0 |
| `python -m unittest discover -s tests`（venv 内，Node.js 24 + 官方 format-skill） | **Ran 29 tests — OK**（本轮净室时点；后续新增 AI 诊断层与原生工程回归后为 41 项，见文末更新） |
| 6 个 fixture 逐一运行 | **6/6 PASS**（见下表；后续新增第 7 个 client-native-minimal） |

| fixture | 退出码 | error / warning | 命中规则 |
| --- | --- | --- | --- |
| good-board | 0 | 0 / 0 | （无） |
| floating-net | 1 | 2 / 0 | E001 |
| dup-refdes | 1 | 3 / 0 | E002, E005 |
| silk-over-pad | 1（strict） | 0 / 1 | W001 |
| sch-pcb-mismatch | 1 | 2 / 0 | E005 |
| no-outline | 0 | 0 / 1 | W003 |
| client-native-minimal（后续追加） | 1 | 5 / 1 | E001, E002, W003 |

## 2. 官方 MCP Inspector 实测（第三方真实宿主客户端）

使用 MCP 官方调试宿主 **@modelcontextprotocol/inspector 2.13.0**（npm 安装，Node v24.19.0）以 stdio 方式拉起净室安装的 `eprj3-doctor.exe mcp`，完成真实协议握手与工具调用：

```powershell
npx -y @modelcontextprotocol/inspector --cli eprj3-doctor mcp --method tools/list
npx -y @modelcontextprotocol/inspector --cli eprj3-doctor mcp --method tools/call --tool-name check_project --tool-arg project_path=<工程目录>
```

| 调用 | 实测结果 |
| --- | --- |
| `tools/list` | 返回全部 4 个工具（check_project / parse_project / validate_project / list_rules），inputSchema 完整 |
| `tools/call check_project`（good-board） | `isError: false`，`summary.passed: true`，error=0 / warning=0，BOM 3 组 |
| `tools/call check_project`（sch-pcb-mismatch） | `isError: true`，2 条 E005 error，精确到 `pcb/PCB1.epcb2:371`（C99 多余）与 `sch/Schematic1/P2.esch2:374`（C3 缺失） |

原始输出归档：[`docs/verify-evidence/`](verify-evidence/)（inspector-tools-list.json / inspector-check-good.json / inspector-check-bad.json / environment.txt）。

## 3. 嘉立创 EDA 真实客户端交叉验证

见 [`docs/EDA_CROSSCHECK.md`](EDA_CROSSCHECK.md)：

- 本机 `lceda-pro` **4.1.123.e61f456f** headless CLI 实开工程副本，**9 项核心解析指标与客户端 API 实测逐项一致**；
- 客户端**新建原生工程**的 parse / check / validate 实测见该报告第 11 节（追加）；
- 设计源文件零改动（SHA256 比对），关键证据归档于 `docs/eda-evidence/`。

## 4. 任何人可复现的最小命令序列

```bash
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
pip install .
python -m unittest discover -s tests -v        # 需 Node.js + ../easyeda-format-skill（3 项集成测试）
python tests/fixtures/good-board/run.py        # 6 个 fixture 同理
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project   # 应退出码 1，2 条 E005
npx -y @modelcontextprotocol/inspector --cli eprj3-doctor mcp --method tools/list
```

## 5. 结论

**净室安装、全量测试、fixture 对照、官方 MCP Inspector 协议级调用、真实 EDA 客户端交叉验证全部通过。** 本工具不是纸面设计：克隆 → 安装 → 运行 → 被 AI Agent 宿主调用的完整链路均有真实执行输出与归档证据支撑。

## 6. 后续更新（2026-12-16 同日追加）

- **可选 AI 诊断层**（`check --ai-report`）：10 项本地 mock 测试 + **真实 DeepSeek `deepseek-v4.1-flash-1214` 两样例运行**，完整请求/响应归档于 `docs/ai-runs/`（不含密钥），诊断报告精确引用报告定位且声明不虚构报告外信息。
- **客户端原生工程兼容修复**：未标注器件漏报已修复并固化为第 7 个 fixture；全量测试增至 **41 项**（纯 Python 子集 38 项），本地全绿。
- 净室复验命令不变；AI 层零密钥本地复现：`python -m unittest tests.test_ai_report -v`。
