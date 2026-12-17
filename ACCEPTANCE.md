# EPRJ3 Doctor Studio 目标验收表（CC1 当前）

> **当前版本：** CC1 = `competition-candidate-1`，产品提交 `6e9be39155794273e3c28d58944543b904e54903`，以 GitHub Pre-release 标签 **`competition-rc1`** 公开发行。以下第一屏均为 CC1 当前口径；RC2 历史验收表完整保留在文末附录，不作为当前评审依据。
> 完整逐项验收见 [CC1 目标验收表](docs/final/product/ACCEPTANCE_TABLE.md)；当前模型实测见 [CC1 多厂商矩阵](docs/cc1-matrix/README.md)；版本与标签对照见 [版本关系](docs/final/product/VERSION_RELATIONS.md)。

## CC1 当前口径速览

| 项目 | CC1 当前口径 |
|---|---|
| 测试验收 | **686 项：685 通过 / 1 平台跳过 / 0 失败 / 0 错误**（683 项离线 + 3 项官方格式集成；Windows、Python 3.11.9 独立完整验收） |
| 工程体检 | **11 条规则**（含有限范围 DFM 预检查；不替代官方完整 DRC） |
| 声明式设计测试 | **18 种断言**，五态判定 PASS / FAIL / INCONCLUSIVE / ERROR / SKIP |
| MCP | **13 个只读 MCP 工具**，另有 CLI、Studio 本地工作台与 CI 退出码接口 |
| 模型兼容性 | **7 家模型厂商参测；6 家四任务全部通过（4/4），MiniMax 3/4**；公开 **28 份**最终自然结束回答（27 份符合冻结事实判据，1 份事实失败） |
| 产品入口 | Windows x64 便携版、Python CLI/MCP、Studio、嘉立创 EDA 原生扩展 **v0.3.1**（TypeScript 轻量检查子集） |
| 公开预发行 | **`competition-rc1`**（Pre-release）→ 产品提交 `6e9be39155794273e3c28d58944543b904e54903`，发行 Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123` |
| 当前评审入口 | [评委三分钟指南](docs/final/judges/JUDGES_3MIN.md)、[快速开始](docs/final/quickstart/QUICKSTART.md)、[发行说明](docs/RELEASE_NOTES.md) |

> **模型口径边界：** CC1 矩阵测试的是给定体检报告的诊断与建议，不代表通用准确率、自动布板能力或上游厂商官方认证；请求经第三方中转，型号依据请求/响应中的 `model` 字段记录，输出上限因模型而异。历史 RC2 与 RC3 的数字不计入 CC1。

---

# 附录：RC2 历史版本目标验收表（历史资料，不作为当前口径）

> **历史标注（RC2）：** 以下为 **RC2 历史版本**验收资料，仅保留用于追溯。下文出现的 376、375、373、255 及当时的 MCP 工具数量均为 RC2 口径，不代表 CC1；当前评审请以上方 CC1 速览与 [CC1 目标验收表](docs/final/product/ACCEPTANCE_TABLE.md)为准。RC3 历史记录另见 [docs/rc3/ACCEPTANCE.md](docs/rc3/ACCEPTANCE.md)（537 项为 RC3 历史结果），同样不作为当前口径。
>
> **RC2 fixture 口径校正（对照 `rc2^{}` 即提交 `3d07c35912c9f22813c010273578ddb5836651fc` 的实际文件树）：** `tests/fixtures/` 下共 16 个目录，其中 **12 个**含可运行 `run.py`（9 个核心案例由 `FixtureSuiteTest.CASES` 覆盖，另 3 个 DFM fixture 由 DFM 专项测试运行）。本表第 12 项的“12 个 fixture”与 RC2 实际树一致；原第 13、22 项残留的“10 个”为早期阶段口径，已按最终 RC2 树校正为 12。

本项目（`eprj3-doctor`）RC2 的 27 项历史验收标准对照如下。RC2 本地与 GitHub Actions CI 均统一执行全量 **376 项**测试（375 通过 + 1 项 Windows 符号链接权限平台 skip；离线 373 + 官方格式集成 3）。RC2 相对 RC1（255）新增 121 项。

| 编号 | 类别 | 验收项 | 验收标准 / 可验证指标 | 状态 | 对应测试案例 / 验证命令 |
| --- | --- | --- | --- | --- | --- |
| 01 | 基础解析 | `.eprj3` 目录结构识别 | 识别 `.eprj3` 根目录，定位索引、`sch/*.esch2`、`pcb/*.epcb2`、`panel/*.epan2`、`*.ecfg`、`*.evar` | 已实现 | `tests.test_parser.ExampleProjectParserTest.test_parse_official_example_matches_client_counts`<br>命令：`eprj3-doctor parse tests/fixtures/good-board/project` |
| 02 | 基础解析 | V3 日志行解析 | 正确解析 `\|\|` 分隔的双 JSON 记录与行尾 `\|`，支持 UTF-8 BOM、CRLF/LF 与行号记录 | 已实现 | `tests.test_parser.LogParserConsistencyTest.test_eventual_consistency_and_deletion` |
| 03 | 基础解析 | 最终一致性状态还原 | 按 `DOCHEAD` 分段；同 `type + id` 取最大 `ticket`、同 `ticket` 取最小 `client`；内层 `""` 与 `DELETE_DOC` 视为删除 | 已实现 | `tests.test_parser.LogParserConsistencyTest.test_eventual_consistency_and_deletion` |
| 04 | 基础解析 | 单位与坐标换算 | 原理图使用 `10 mil`（`0.01 inch`）、PCB 使用 `mil`，统一换算 `mil / mm`；隔离原理图 `LINE` 与 PCB 走线 `LINE` | 已实现 | `tests.test_parser.UnitsTest.test_schematic_units_are_10mil`、`test_pcb_units_are_mil` |
| 05 | 体检规则 | 工程文件完整性检查 | 接入官方 `validate-source.js` 做结构、JSON、文档头、必填字段与跨原子引用校验；并检查封装断链 | 已实现 | `tests.test_parser.ValidateSourceIntegrationTest`（3 项）<br>命令：`eprj3-doctor validate tests/fixtures/good-board/project --lenient` |
| 06 | 体检规则 | 原理图基础体检 | 检出原理图悬空引脚（`E001`）、重复/缺失位号（`E002`）、封装缺失（`E003`）、BOM 汇总与 LCSC C 号缺失（`W002`） | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest`（`test_bad_01`、`test_bad_02`、`test_bad_06`）<br>命令：`python tests/fixtures/floating-net/run.py`、`python tests/fixtures/dup-refdes/run.py` |
| 07 | 体检规则 | PCB 基础体检 | 检出 PCB 未分配网络焊盘与单端网络（`E001`）、丝印压焊盘/出板框（`W001`）、走线宽度与电流不匹配（`E004`） | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest`（`test_bad_01`、`test_bad_03`、`test_bad_04`、`test_bad_05`）<br>命令：`python tests/fixtures/silk-over-pad/run.py` |
| 08 | 体检规则 | 规则分级与可配置 | 支持 `error` / `warning` / `info` 分级，支持 `--config <rules.json>` 自定义开关与阈值 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_custom_config_override_and_cli_reports_and_exit_codes` |
| 09 | CLI 与输出 | 统一 CLI 入口 | 提供 `pip install .` 安装后的 `eprj3-doctor` 命令，支持 `check` / `parse` / `validate` 与完整 `--help` | 已实现 | `eprj3-doctor --help`、`eprj3-doctor check --help` |
| 10 | CLI 与输出 | 多格式体检报告 | 支持终端彩色输出、`--format json`、`--format markdown`、`--json-out`、`--md-out`，每条结果含位号/网络/坐标/文件/行号 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_custom_config_override_and_cli_reports_and_exit_codes` |
| 11 | CI 集成 | CI 退出码规范 | 仅 `error > 0` 或显式传入 `--strict` 且 `warning > 0` 时返回 `1`，其余返回 `0`（`silk-over-pad` 因 `expected.json` 配了 `strict:true` 才返回 `1`，不加 `--strict` 返回 `0`） | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_custom_config_override_and_cli_reports_and_exit_codes`<br>`tests.test_fixtures_suite.FixtureSuiteTest` |
| 12 | CI 集成 | GitHub Actions 集成 | 固定上游校验器 commit + ubuntu py3.10/3.11/3.12 + windows py3.11 矩阵 + 浮动上游哨兵；每次 Push / PR 跑通全部 376 项测试与 12 个 fixture | 已实现 | `.github/workflows/ci.yml`（GitHub Actions 绿灯） |
| 13 | 测试与样本 | 离线单元测试与样本集 | 12 个可运行 fixture（9 个核心案例，含客户端原生工程；另 3 个 DFM 规则案例），全量测试全部通过 | 已实现 | `python -m unittest discover -s tests -v`<br>12 个含 `run.py` 的 fixture 目录 |
| 14 | 文档与开源 | 开源规范与使用文档 | 公开仓库包含中文 `README.md`（含 `#嘉立创EDA AI生态热身赛` 与社区试用入口）、MIT `LICENSE`、20 项 `ACCEPTANCE.md` 与 `docs/SUBMISSION_CHECKLIST.md` | 已实现 | `README.md`、`LICENSE`、`ACCEPTANCE.md`、`docs/SUBMISSION_CHECKLIST.md` |
| 15 | 体检规则 | 原理图↔PCB 位号一致性（`E005`） | 应转入 PCB 的原理图器件必须在 PCB 中有同位号元件，反之亦然；尊重 `Convert to PCB = no`；纯原理图工程跳过；缺失/未编号位号由 `E002` 负责 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_bad_07_sch_pcb_designator_mismatch`<br>命令：`python tests/fixtures/sch-pcb-mismatch/run.py` |
| 16 | 体检规则 | PCB 板框缺失（`W003`） | PCB 文档缺少 `BOARD_OUTLINE` 板框时按文档逐个告警，提示依赖板框的检查无法执行 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_bad_08_missing_board_outline`<br>命令：`python tests/fixtures/no-outline/run.py` |
| 17 | AI 生态接入 | MCP stdio 服务器 | `eprj3-doctor mcp` 提供 JSON-RPC 2.0 stdio 服务器，含 `check_project` / `parse_project` / `validate_project` / `list_rules` 4 个工具，可被 Claude Code、DSH 等宿主接入；零第三方依赖 | 已实现 | `tests.test_mcp`（会话式测试）<br>文档：`docs/MCP.md` |
| 18 | 跨平台健壮性 | Windows GBK 控制台与官方校验器布局兼容 | CLI 强制 stdout/stderr UTF-8，中文 Windows 默认 GBK 控制台不再崩溃；`validate-source.js` 定位兼容官方仓库根目录 / `skill_zh-cn` / `skill_en` 布局，环境变量可指向仓库目录 | 已实现 | `tests.test_cli_encoding`（2 项）<br>`tests.test_parser.ValidateSourceIntegrationTest`（3 项） |
| 19 | AI 生态接入 | 可选 AI 诊断层 | 标准库 `urllib.request` 走 OpenAI 兼容 `/chat/completions`，多厂商可换 base url（DeepSeek / 智谱 GLM / Moonshot Kimi / MiniMax 等；Google 经本机 agy CLI）；`--ai-log` 归档请求/响应供赛事复现（同一 fixture 同一 prompt 模板）；AI 失败降级不破坏静态体检结论与退出码；key 仅环境变量读取 | 已实现 | `tests.test_ai_report`（10 项，本地 mock 无外网）<br>真实厂商实测：`docs/ai-runs/`（6 家厂商 / 7 个模型 / 26 组运行 = 24 组共同基准 + 2 组额外模型补充；DeepSeek/Google/智谱 GLM/Moonshot Kimi/MiniMax/Qwen；第三方 OpenAI 兼容代理 uuapi.io 18 组 + 本机 agy CLI 4 组 + 本地反代 4 组，官方直连 0 组）<br>清单：`docs/compat-manifest.json`；矩阵：`docs/AI_COMPAT_MATRIX.md`<br>文档：`docs/AI_REPORT.md` |
| 20 | 真实客户端兼容 | 客户端原生工程可用与未标注器件漏报修复 | 嘉立创EDA 4.1.123 客户端 API 从零新建的原生工程 parse/check/validate 三命令实测可用；修复未标注器件（磁盘 Designator=null）被静默归为 other 的漏报，E002 正常检出；官方样例计数零回归 | 已实现 | `tests.test_parser.ClientNativeProjectTest`<br>`tests.test_rules.RulesGoodAndBadCasesTest.test_native_unannotated_device_reports_e002`<br>命令：`python tests/fixtures/client-native-minimal/run.py`<br>证据：`docs/EDA_CROSSCHECK.md` 第 11 节 |
| 21 | 体检规则 | 有限范围 DFM 预检查（E006/W004/W005） | E006 仅 LINE↔LINE 铜边间距（未知网络单列、同网放行、层集合求交）；W004 仅同心圆形孔子集；W005 info 级统计建议默认关闭；阈值±0.001/±0.010mm 五档边界；显式不覆盖声明；不替代投板前完整 DRC | 已实现 | `tests.test_dfm_rules`（52 项）<br>命令：`python tests/fixtures/dfm-clearance/run.py` 等 3 个<br>文档：`docs/DFM_RULES.md` |
| 22 | 测试与样本 | 对象级 fixture 断言 | expected.json 含 findings 数组（rule_id/位号/kind 多重集比对），找错器件/找错对象即失败；12 个 fixture 全带对象级或数量+规则断言；runner 退出码语义（0=断言通过）文档化 | 已实现 | `tests.test_fixtures_suite`<br>7 个核心 `expected.json` findings 字段<br>README 双退出码表 |
| 23 | CI 集成 | 固定上游 + 跨平台矩阵 + 统一核验入口 | 官方校验器固定 commit dd668f5b；ubuntu py3.10/3.11/3.12 + windows py3.11 矩阵；浮动上游哨兵 job（continue-on-error）；scripts/verify.py 三入口严格区分 PASS/ARCHIVED/SKIP/NOT RUN/FAIL；证据 sha256 清单 | 已实现 | `.github/workflows/ci.yml`<br>`scripts/verify.py`、`scripts/verify_evidence.py`<br>`evidence/checksums.sha256` |
| 24 | 覆盖率自证 | coverage 三态与有效配置查询 | 每份报告带 coverage：documents/records/unknown/skipped/warnings + 规则 executed/na/disabled 三态 + FULL/PARTIAL/MINIMAL；空工程 0 findings 仍 MINIMAL 不与好板同绿；--show-effective-config 输出来源链+sha256+disabled | 已实现 | `tests.test_coverage`（14 项）<br>文档：`docs/COVERAGE.md` |
| 25 | 隐私与社区 | 脱敏诊断包 | --diagnostic-bundle 默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标；findings 仅 rule_id+subtype+匿名 id+severity；写包后打印清单预览；隐私断言测试通过 | 已实现 | `tests.test_coverage`（诊断包断言）<br>文档：`docs/COVERAGE.md`、`docs/KNOWN_LIMITATIONS.md` |
| 26 | 修复验收 | 工程语义 Diff 与假修复拦截（Verified Fix） | 稳定 fid（不用行号/中文 message）；语义 Diff 覆盖对象增删/位号/封装/网络拓扑/走线/丝印/板框/文档；四态 verdict；删器件/关规则/换配置/改网络一律 FAIL；白名单+修复意图豁免；MCP 只读护栏（允许根/符号链接/64MB） | 已实现 | `tests.test_verified_fix`（7 负向/正向）<br>`tests.test_fix_contract`<br>文档：`docs/VERIFIED_FIX.md` |
| 27 | 闭环与独立验证 | 官方 API 写入后端 + 官方 DRC 对象级交叉验证 | apply-fix --backend lceda 经官方对象 API 只改 x/y（读回 onlyXYChanged 校验）；官方 pcb_Drc.checkDetailed 真实检查与离线 E006 pair_ids 对象级对照（TP/FP/FN + incomplete 不当通过）；空操作对照抖动基线扣除客户端规范化噪声 | 已实现 | `tests.test_apply_fix.test_lceda_backend_live_official_api`（无客户端 CI skip）<br>`scripts/eda_drc_crosscheck.py`<br>证据：`docs/EDA_CROSSCHECK.md` §12-15、`docs/drc-crosscheck/` |
