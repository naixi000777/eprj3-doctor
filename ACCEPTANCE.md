# eprj3-doctor 目标验收表（18 项）

本项目（`eprj3-doctor`）的 18 项验收标准对照如下。本地与 GitHub Actions CI 均统一执行全量 **29 项**单元测试与集成测试。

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
| 12 | CI 集成 | GitHub Actions 集成 | `.github/workflows/ci.yml` 配置 Python 3.11 + Node.js 20，每次 Push / PR 自动安装并跑通全部 29 项测试与 6 个 fixture | 已实现 | `.github/workflows/ci.yml`（GitHub Actions 绿灯） |
| 13 | 测试与样本 | 离线单元测试与样本集 | 提供 `good-board`、`floating-net`、`dup-refdes`、`silk-over-pad`、`sch-pcb-mismatch`、`no-outline` 6 个可运行 fixture，全量测试全部通过 | 已实现 | `python -m unittest discover -s tests -v`<br>6 个 `tests/fixtures/*/run.py` |
| 14 | 文档与开源 | 开源规范与使用文档 | 公开仓库包含中文 `README.md`（含 `#嘉立创EDA AI生态热身赛` 与社区试用入口）、MIT `LICENSE`、18 项 `ACCEPTANCE.md` 与 `docs/SUBMISSION_CHECKLIST.md` | 已实现 | `README.md`、`LICENSE`、`ACCEPTANCE.md`、`docs/SUBMISSION_CHECKLIST.md` |
| 15 | 体检规则 | 原理图↔PCB 位号一致性（`E005`） | 应转入 PCB 的原理图器件必须在 PCB 中有同位号元件，反之亦然；尊重 `Convert to PCB = no`；纯原理图工程跳过；缺失/未编号位号由 `E002` 负责 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_bad_07_sch_pcb_designator_mismatch`<br>命令：`python tests/fixtures/sch-pcb-mismatch/run.py` |
| 16 | 体检规则 | PCB 板框缺失（`W003`） | PCB 文档缺少 `BOARD_OUTLINE` 板框时按文档逐个告警，提示依赖板框的检查无法执行 | 已实现 | `tests.test_rules.RulesGoodAndBadCasesTest.test_bad_08_missing_board_outline`<br>命令：`python tests/fixtures/no-outline/run.py` |
| 17 | AI 生态接入 | MCP stdio 服务器 | `eprj3-doctor mcp` 提供 JSON-RPC 2.0 stdio 服务器，含 `check_project` / `parse_project` / `validate_project` / `list_rules` 4 个工具，可被 Claude Code、DSH 等宿主接入；零第三方依赖 | 已实现 | `tests.test_mcp`（会话式测试）<br>文档：`docs/MCP.md` |
| 18 | 跨平台健壮性 | Windows GBK 控制台与官方校验器布局兼容 | CLI 强制 stdout/stderr UTF-8，中文 Windows 默认 GBK 控制台不再崩溃；`validate-source.js` 定位兼容官方仓库根目录 / `skill_zh-cn` / `skill_en` 布局，环境变量可指向仓库目录 | 已实现 | `tests.test_cli_encoding`（2 项）<br>`tests.test_parser.ValidateSourceIntegrationTest`（3 项） |
